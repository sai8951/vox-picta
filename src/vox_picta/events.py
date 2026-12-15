"""Voice continuity, re-attacks and supported pitch steps on the frame clock."""

from dataclasses import dataclass

import numpy as np

from .measurements import AcousticFeatures, HOP_LENGTH, SAMPLE_RATE

HOP = HOP_LENGTH / SAMPLE_RATE


@dataclass(frozen=True, slots=True)
class Event:
    first: int
    stop: int  # exclusive
    linked: bool = False  # no lift before this note

    @property
    def region(self):
        return slice(self.first, self.stop)


def smooth(x, radius):
    kernel = np.arange(-radius, radius + 1, dtype=float)
    kernel = np.exp(-0.5 * (kernel / (radius * .48))**2)
    return np.convolve(np.pad(x, radius, mode="edge"), kernel / kernel.sum(), mode="valid")


def clean_pitch(f):
    """Log pitch in semitones, filling holes for geometry only, never for voice evidence."""
    ok = np.flatnonzero(np.isfinite(f.f0_hz) & (f.f0_hz > 0))
    if not len(ok):
        return np.zeros_like(f.time_s)
    pitch = 12 * np.log2(f.f0_hz[ok].astype(float) / 220)
    # Short isolated octave excursions surrounded by the same register.
    for width in (1, 2, 3):
        jumps = np.diff(pitch)
        at = np.flatnonzero((np.abs(jumps[:-width]) > 8)
                            & (np.abs(jumps[:-width] + jumps[width:]) < 1.4))
        at = at[ok[at + width + 1] - ok[at] <= 7]
        for step in range(1, width + 1):
            pitch[at + step] = pitch[at] - (jumps[at] + jumps[at + width]) * step / (width + 1)
    return np.interp(np.arange(len(f.time_s)), ok, pitch)


def _cuts(pitch, level, flux):
    """Look for two settled plateaus and a concentrated change, or a renewed attack."""
    n = len(level)
    if n < 12:
        return []
    curves = np.lib.stride_tricks.sliding_window_view(np.pad(level, 6, mode="edge"), 13)
    valley = np.minimum(curves[:, :5].max(1), curves[:, -5:].max(1)) - level
    onset = curves[:, -5:].max(1) - level
    attack = (level == curves.min(1)) & (valley > 8) & (onset > 9) & ((flux > .07) | (valley > 14))

    centers = np.lib.stride_tricks.sliding_window_view(np.pad(pitch, 10, mode="edge"), 21)
    left, right = centers[:, :7], centers[:, -7:]
    change = np.abs(right.mean(1) - left.mean(1))
    spread = np.maximum(np.ptp(left, axis=1), np.ptp(right, axis=1))
    fast = np.abs(centers[:, 12] - centers[:, 8])
    # A ramp has comparable motion inside and between the shoulder windows.
    step = ((change > 1.45 - .65 * np.minimum(1, flux * 3))
            & (spread < np.minimum(.85, .35 * change))
            & (fast > change * .60))
    step[:10] = step[-10:] = False
    attack[:5] = attack[-5:] = False
    peaks = np.flatnonzero(step | attack)
    if not peaks.size:
        return []
    score = fast + flux + np.where(attack, valley, 0)
    selected = []
    for group in np.split(peaks, np.flatnonzero(np.diff(peaks) > 5) + 1):
        index = int(group[score[group].argmax()])
        if not selected or index - selected[-1][0] >= 7:
            selected.append((index, not attack[index]))
    return selected


WHISPER_GAP = 20  # hops between two voiced anchors, including the final hop


def _resonant_gap(f, left, right):
    """Bridge a brief breath inside a stable vowel, never start a new voice."""
    if abs(12*np.log2(f.f0_hz[right]/f.f0_hz[left])) > 1.5:
        return False
    region = slice(left, right+1)
    if f.rms[region].min() < .38 * min(f.rms[left], f.rms[right]):
        return False
    first, second = f.f1_hz[region], f.f2_hz[region]
    ok = np.isfinite(first) & np.isfinite(second)
    if not (ok[:3].any() and ok[-3:].any() and ok.mean() >= .65):
        return False
    return np.ptp(first[ok]) < 200 and np.ptp(second[ok]) < 320


def whisper_candidates(rms, band, flatness, f1, f2):
    return ((rms >= .001) & (band > .72) & (flatness < .21)
            & np.isfinite(f1) & np.isfinite(f2))


def unpitched_frames(f):
    """Require changing resonances and articulation, even with no periodic source."""
    mask = np.zeros(len(f.time_s), bool)
    if f.f1_hz is None or f.f2_hz is None:
        return mask
    possible = whisper_candidates(f.rms, f.voice_band, f.flatness, f.f1_hz, f.f2_hz)
    # Ignore isolated weak lag matches. A sustained pitch blocks the white path.
    periodic = (smooth(f.voiced.astype(float), 8) > .38) | (f.voiced & (f.confidence >= .84))
    indices = np.flatnonzero(possible & ~periodic)
    if len(indices) < 14:
        return mask
    quiet = np.cumsum((f.rms < .0006) | periodic)
    cuts = (np.diff(indices) > 18) | (np.diff(quiet[indices]) > 0)
    for run in np.split(indices, np.flatnonzero(cuts)+1):
        if len(run) < 14 or len(run) < .58*(run[-1]-run[0]+1):
            continue
        level = smooth(20*np.log10(f.rms[run]), 6)
        if np.ptp(level) < 4:
            continue
        first, second = (smooth(x[run], 7) for x in (f.f1_hz, f.f2_hz))
        # Stationary filtered air and erratically jumping peaks are insufficient.
        spans = np.ptp(np.percentile([first, second], [10, 90], axis=1), axis=0)
        motion = np.hypot(spans[0]/115, spans[1]/190)
        jump = np.hypot(np.diff(f.f1_hz[run])/130, np.diff(f.f2_hz[run])/210)
        if motion >= 1 and np.mean(jump < 1) > .85:
            start, stop = run[0], run[-1]+1
            # Carry a vowel into breath (or back) across a short loss of
            # pitch and spectral peaks only while the signal continues.
            for step, edge in ((-1, start), (1, stop-1)):
                for j in range(edge+step, edge+step*WHISPER_GAP, step):
                    if j < 0 or j >= len(mask) or f.rms[j] < .001:
                        break
                    if periodic[j]:
                        if step == -1:
                            start = j+1
                        else:
                            stop = j
                        break
            mask[start:stop] = True
    return mask


def detect_events(f: AcousticFeatures, pitch=None, unpitched=None) -> list[Event]:
    evidence = f.voiced if f.voiced is not None else np.isfinite(f.f0_hz)
    if unpitched is not None:
        evidence = evidence | unpitched
    voiced = np.flatnonzero(evidence)
    if not voiced.size:
        return []
    if pitch is None:
        pitch = clean_pitch(f)
    db = 20 * np.log10(np.maximum(f.rms, 1e-9))
    flux = f.flux if f.flux is not None else np.zeros_like(db)
    gap = np.diff(f.time_s[voiced])
    # A lost F0 with continuing energy need not mean that the brush lifted.
    quiet = np.cumsum(f.rms < .0006)
    interruption = (quiet[voiced[1:]] - quiet[voiced[:-1]]) > 0
    breaks = (gap > .092) | interruption
    if f.f1_hz is not None and f.f2_hz is not None:
        for i in np.flatnonzero(breaks & ~interruption & (np.diff(voiced) <= WHISPER_GAP)):
            if unpitched is not None and (unpitched[voiced[i]] or unpitched[voiced[i+1]]):
                continue
            if _resonant_gap(f, voiced[i], voiced[i+1]):
                breaks[i] = False
    events = []
    for run in np.split(voiced, np.flatnonzero(breaks) + 1):
        start, end = int(run[0]), int(run[-1]) + 1
        if len(run) < 2 or (len(run) < 4 and f.confidence is not None and f.confidence[run].max() < .84):
            continue
        # A strong resonance can briefly masquerade as a periodic source.
        # Keep isolated staccato attacks, but reject a short, weak lock
        # on a stationary envelope with the same resonance on both sides.
        if (f.f1_hz is not None and f.confidence is not None and end-start <= 8
                and start >= 5 and end+5 <= len(db) and f.confidence[run].max() < .84):
            context = slice(start-5, end+5)
            if np.ptp(db[context]) < 5 and np.ptp(f.f1_hz[context]) < 130:
                continue
        linked = False
        first = start
        for cut, legato in _cuts(pitch[start:end], db[start:end], flux[start:end]):
            events.append(Event(first, start + cut, linked))
            first, linked = start + cut, legato
        events.append(Event(first, end, linked))
    return events


def separate_motion(pitch):
    """Return trend and actual oscillation. Require alternating, recurring excursions."""
    pitch = smooth(pitch, 2)
    if len(pitch) < 24:
        return pitch, np.zeros_like(pitch)
    residual = pitch - smooth(pitch, 13)
    # Local autocorrelation across ~3.3–9.6 Hz. A single edge has no recurring half cycles.
    strength = np.zeros_like(pitch)
    energy = smooth(residual**2, 17)
    for lag in range(9, 27, 2):
        prev = np.pad(residual, (lag, 0))[:-lag]
        half = round(lag / 2)
        opposite = np.pad(residual[:-half], (half, 0))
        correlation = smooth(residual * (prev - opposite), 17)
        scale = energy + .5 * smooth(prev**2 + opposite**2, 17) + .0006
        strength = np.maximum(strength, correlation / scale)
    weight = smooth(np.clip((strength - .26) / .44, 0, 1), 4)
    oscillation = residual * weight
    return pitch - oscillation, oscillation
