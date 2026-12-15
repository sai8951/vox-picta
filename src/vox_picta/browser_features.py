"""Extract features with NumPy and YIN on a shared streaming grid."""

from math import ceil, floor

import numpy as np
from numpy.typing import NDArray

from .measurements import (
    F0_MAX_HZ, F0_MIN_HZ, FRAME_LENGTH, HOP_LENGTH, SAMPLE_RATE, SILENCE_RMS, AcousticFeatures,
)

from .resample import Resampler

BATCH_SIZE = 32
YIN_THRESHOLD = 0.16
MIN_PERIOD = floor(SAMPLE_RATE / F0_MAX_HZ)
MAX_PERIOD = ceil(SAMPLE_RATE / F0_MIN_HZ)


def _breathy_pitch(power, normalized, f0, confidence):
    """Cross-check weak YIN valleys against two resolved spectral peaks.

    A vowel may concentrate energy in an upper partial. Test the first six
    divisors of the largest peak, preferring the shortest supported period.
    Never infer F0 from a resonance frequency by itself.
    """
    rows = np.flatnonzero(confidence < .91)
    bins = power[rows].argmax(axis=1)
    eligible = (bins >= 5) & (bins <= 150) & (power[rows, bins] > .045)
    rows, bins = rows[eligible, None], bins[eligible, None]
    if not rows.size:
        return rows.ravel()

    def peak(k):
        left, center, right = (np.log(power[rows, k+i] + 1e-15) for i in (-1, 0, 1))
        return k + .5*(left-right)/np.minimum(-1e-12, left+right-2*center)

    divisor = np.arange(1, 7)
    fundamental = peak(bins) / divisor
    # If the strongest peak is the fundamental, require its second harmonic.
    # Otherwise require a separate fundamental near the expected submultiple.
    target = np.where(divisor == 1, 2*fundamental, fundamental)
    nearest = np.maximum(2, np.rint(target).astype(int))
    # Allow the nearest bin to straddle a spectral peak.
    adjacent = nearest[:, :, None] + np.arange(-1, 2)
    nearest += power[rows[:, :, None], adjacent].argmax(axis=2) - 1
    match = ((power[rows, nearest] > .011)
             & (power[rows, nearest] > power[rows, nearest-1])
             & (power[rows, nearest] > power[rows, nearest+1])
             & (np.abs(peak(nearest)-target) < .50))
    lag = np.rint(FRAME_LENGTH / np.maximum(fundamental, 4)).astype(int)
    periodicity = 1-normalized[rows, lag]
    valid = (fundamental >= 4.5) & (fundamental < 42) & match & (periodicity > .115)
    score = np.where(valid, periodicity, -np.inf)
    best = score.max(axis=1, keepdims=True)
    choice = (score >= best-.045).argmax(axis=1, keepdims=True)
    hz = np.take_along_axis(fundamental, choice, axis=1) * SAMPLE_RATE / FRAME_LENGTH
    quality = np.take_along_axis(score, choice, axis=1)
    agree = np.abs(hz / f0[rows] - 1) < .05
    use = (quality > confidence[rows]-.14) & ((confidence[rows] < .84) | ~agree)
    f0[rows[use]] = hz[use]
    confidence[rows[use]] = quality[use]
    return rows[use]


def _yin(frames: NDArray[np.float64], power=None):
    # Symmetric overlap keeps the F0 estimate centered even for fast vibrato.
    spectrum = np.fft.rfft(frames, n=2 * FRAME_LENGTH)
    correlation = np.fft.irfft(spectrum * spectrum.conj())[:, :MAX_PERIOD + 2]
    energy = np.pad(np.cumsum(frames**2, axis=1), ((0, 0), (1, 0)))
    lags = np.arange(MAX_PERIOD + 2)
    difference = np.maximum(energy[:, FRAME_LENGTH - lags] + energy[:, [-1]]
                            - energy[:, lags] - 2 * correlation, 0)
    difference /= FRAME_LENGTH - lags
    cumulative = np.cumsum(difference[:, 1:], axis=1)
    normalized = np.ones_like(difference)
    np.divide(difference[:, 1:] * lags[1:], cumulative, out=normalized[:, 1:],
              where=cumulative > np.finfo(float).eps)

    middle = normalized[:, MIN_PERIOD:MAX_PERIOD + 1]
    candidates = ((middle < 0.52)
                  & (middle < normalized[:, MIN_PERIOD - 1:MAX_PERIOD])
                  & (middle <= normalized[:, MIN_PERIOD + 1:MAX_PERIOD + 2]))
    strong = candidates & (middle < YIN_THRESHOLD)
    candidates = np.where(strong.any(axis=1)[:, None], strong, candidates)
    indices = np.flatnonzero(candidates.any(axis=1))
    period = candidates[indices].argmax(axis=1) + MIN_PERIOD
    previous = normalized[indices, period - 1]
    minimum = normalized[indices, period]
    following = normalized[indices, period + 1]
    correction = 0.5 * (previous - following) / (previous + following - 2 * minimum)
    pitch = SAMPLE_RATE / (period + correction)
    f0 = np.full(len(frames), np.nan)
    valid = (pitch >= F0_MIN_HZ) & (pitch <= F0_MAX_HZ)
    confidence = np.zeros(len(frames))
    confidence[indices[valid]] = 1 - minimum[valid]
    f0[indices[valid]] = pitch[valid]
    verified = np.zeros(len(frames), bool)
    if power is not None:
        verified[_breathy_pitch(power, normalized, f0, confidence)] = True
    return f0, confidence, verified


WINDOW = np.hanning(FRAME_LENGTH + 1)[:-1]
FREQ = np.fft.rfftfreq(FRAME_LENGTH, 1 / SAMPLE_RATE)


def _resonances(power):
    """Two broad envelope peaks for testing short gaps, not a phoneme label."""
    # Smooth log power with three box filters (~100 Hz combined sigma).
    envelope = np.log(power[:, :180] + 1e-12)
    for _ in range(3):
        padded = np.pad(envelope, ((0, 0), (5, 5)), mode="edge")
        integral = np.cumsum(padded, axis=1)
        envelope = (integral[:, 9:] - integral[:, :-9]) / 9
    k = np.arange(8, envelope.shape[1]-8)
    peak = ((envelope[:, k] > envelope[:, k-1]) & (envelope[:, k] >= envelope[:, k+1])
            & (envelope[:, k] - np.maximum(envelope[:, k-8], envelope[:, k+8]) > .42))

    def strongest(allowed):
        level = np.where(peak & allowed, envelope[:, k], -np.inf)
        hz = FREQ[k[level.argmax(1)]]
        return np.where(np.isfinite(level.max(1)), hz, np.nan)

    first = strongest((FREQ[k] >= 200) & (FREQ[k] <= 1050))
    second = strongest((FREQ[k] > np.maximum(800, first[:, None]+330)) & (FREQ[k] <= 3200))
    return first, second


class Analyzer:
    """Only overlap, a batch and the previous spectrum survive each PCM block."""

    def __init__(self, rate=SAMPLE_RATE, debug=False, on_frames=None, *, retain_features=True, whisper=False):
        self.whisper = whisper
        self.history = np.full(5, np.nan) if whisper else None
        self.on_frames = on_frames
        self.resampler = Resampler(rate)
        self.debug = debug
        self.pending = np.zeros(FRAME_LENGTH // 2, np.float32)
        self.previous = np.zeros_like(FREQ)
        self.blocks = [] if retain_features else None
        self.count = 0
        self.closed = False
        self.silent = True

    def push(self, samples):
        samples = np.asarray(samples, dtype=np.float32)
        if self.closed or samples.ndim != 1 or not np.isfinite(samples).all():
            raise ValueError("Expected finite mono samples on an open stream")
        if np.any(samples):
            self.silent = False
        for offset in range(0, len(samples), 8192):
            self._feed(self.resampler.push(samples[offset:offset + 8192]))

    def _feed(self, samples, final=False):
        self.count += len(samples)
        data = np.concatenate((self.pending, samples))
        if final:
            data = np.pad(data, (0, FRAME_LENGTH // 2 - 1))
        available = (len(data) - FRAME_LENGTH) // HOP_LENGTH + 1
        while available > 0 and (final or available >= BATCH_SIZE):
            n = min(available, BATCH_SIZE)
            size = (n - 1) * HOP_LENGTH + FRAME_LENGTH
            windows = np.lib.stride_tricks.sliding_window_view(data[:size], FRAME_LENGTH)
            self._measure(windows[::HOP_LENGTH].astype(np.float64))
            available -= n
            data = data[n * HOP_LENGTH:]
        self.pending = data.copy()

    def _measure(self, frames):
        mid = FRAME_LENGTH // 2
        core = frames[:, mid - HOP_LENGTH:mid + HOP_LENGTH]
        rms = np.sqrt(np.mean(core**2, axis=1))
        spectrum = np.abs(np.fft.rfft(frames * WINDOW))
        total = spectrum.sum(axis=1)
        spectrum /= np.maximum(total[:, None], 1e-15)
        centroid = (spectrum * FREQ).sum(axis=1)
        centroid[total == 0] = np.nan
        flux = np.maximum(np.diff(spectrum, axis=0, prepend=self.previous[None]), 0).sum(axis=1)
        self.previous = spectrum[-1].copy()
        power = spectrum**2
        power /= np.maximum(power.sum(axis=1, keepdims=True), 1e-15)
        band = power[:, (FREQ > 120) & (FREQ < 4200)].sum(axis=1)
        flatness = np.exp(np.log(power + 1e-15).mean(axis=1)) * len(FREQ)

        pitch = np.full(len(frames), np.nan)
        confidence = np.zeros(len(frames))
        verified = np.zeros(len(frames), bool)
        audible = rms >= SILENCE_RMS
        if audible.any():
            pitch[audible], confidence[audible], verified[audible] = _yin(
                frames[audible], power[audible] if self.whisper else None)
        hz = np.nan_to_num(pitch, nan=1)[:, None]
        distance = np.abs(FREQ - np.maximum(1, np.rint(FREQ / hz)) * hz)
        harmonic = (power * (distance < 35)).sum(axis=1)
        harmonic[~np.isfinite(pitch)] = 0
        # A weak YIN valley alone is insufficient evidence of a voiced sound.
        reliable = confidence >= 1 - YIN_THRESHOLD
        rough = ((confidence > 0.51) & (band > 0.63) & (flatness < 0.22)
                 & (harmonic > 0.46) & (rms > 0.012))
        # Preserve periodic anchors in a loud, partly aperiodic shout. Broad noise
        # lacks the narrow harmonic peaks and stable lag needed by this path.
        strained = ((confidence > .49) & (band > .62) & (flatness < .32)
                    & (harmonic > .55) & (rms > .085))
        voiced = reliable | rough | strained
        if self.whisper:
            supported = verified & (band > .70) & (flatness < .18) & (harmonic > .26)
            voiced &= reliable | (confidence > .77) | (harmonic > .66) | strained
            # A few consistent lags reject accidental peak pairs in resonant
            # noise. Keep unfiltered candidates across the FFT batch boundary.
            history = np.r_[self.history, np.where(supported | voiced, pitch, np.nan)]
            self.history = history[-5:].copy()
            previous = np.lib.stride_tricks.sliding_window_view(history, 6)[:, :5]
            consistent = np.sum(np.abs(previous / pitch[:, None] - 1) < .045, axis=1) >= 2
            voiced = reliable | ((voiced | supported) & consistent)
        pitch[~voiced] = np.nan
        columns = [pitch, rms, centroid, confidence, flux, harmonic, band, flatness, voiced]
        if self.whisper:
            columns.extend(_resonances(power))
        if self.debug:
            hop = frames[:, mid:mid + HOP_LENGTH]
            columns.extend([hop.min(axis=1), hop.max(axis=1)])
        block = np.asarray(columns, dtype=np.float32)
        if self.blocks is not None:
            self.blocks.append(block)
        if self.on_frames is not None:
            self.on_frames(block)

    def finish(self) -> AcousticFeatures | None:
        if self.closed:
            raise ValueError("Stream already finalized")
        self.closed = True
        self._feed(self.resampler.push(np.empty(0, np.float32), final=True), final=True)
        if not self.count:
            raise ValueError("Empty audio stream")
        if self.blocks is None:
            return None
        data = np.concatenate(self.blocks, axis=1)
        self.blocks.clear()
        return measurements(data, 0, self.count / SAMPLE_RATE, whisper=self.whisper)


def measurements(data, offset, duration, *, whisper=False):
    time = np.arange(offset, offset+data.shape[1]) * HOP_LENGTH / SAMPLE_RATE
    return AcousticFeatures(duration, time, *data[:8], *data[11 if whisper else 9:], voiced=data[8].astype(bool),
                            f1_hz=data[9] if whisper else None,
                            f2_hz=data[10] if whisper else None)


def extract_browser_features(samples, *, whisper=False) -> AcousticFeatures:
    analyzer = Analyzer(whisper=whisper)
    analyzer.push(samples)
    return analyzer.finish()
