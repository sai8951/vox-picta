"""Local, time-indexed brush commands. Geometry is in paper pixels, time in seconds."""

from dataclasses import dataclass, replace

import numpy as np

from sonivestigia.core import HOP_SECONDS
from sonivestigia.mono import (
    AcousticFeatures, Event, clean_pitch, detect_events, separate_motion, unpitched_frames,
)

from .style import DEFAULT, VOICE_LAYERS, Style


def smooth(x, radius):
    """Smooth brush geometry and paint controls with a Gaussian kernel."""
    kernel = np.arange(-radius, radius + 1, dtype=float)
    kernel = np.exp(-0.5 * (kernel / (radius * .48))**2)
    return np.convolve(np.pad(x, radius, mode="edge"), kernel / kernel.sum(), mode="valid")


@dataclass(slots=True)
class Stroke:
    id: int
    event: Event
    start: float
    end: float
    dot: float
    time: np.ndarray
    xy: np.ndarray
    width: np.ndarray
    pressure: np.ndarray
    pigment: np.ndarray
    density: np.ndarray
    breath: np.ndarray
    pitch: np.ndarray
    vibrato: np.ndarray
    displacement: np.ndarray
    splash: np.ndarray
    # Parent sample index, relative dx/dy, radius, edge roughness.
    drops: np.ndarray
    lift: bool = True
    brightness: float = 0.
    accent: float = 0.
    technique: np.ndarray | None = None  # 0 transparent film .. 1 opaque ridge

    white: np.ndarray | None = None  # unpitched command samples

    @property
    def contour(self):
        # Neutral layout contribution where there is no pitch. Resonance
        # motion is already in the local path and never enters the palette.
        return self.pitch if self.white is None else np.nan_to_num(self.pitch)

    @property
    def brush_angle(self):
        # Orientation of the loaded edge across the direction of travel, in radians.
        dx, dy = (np.gradient(smooth(axis, 11)) for axis in self.xy.T)
        return np.unwrap(np.arctan2(dx, -dy))

    @property
    def length(self):
        return float(np.hypot(*np.diff(self.xy, axis=0).T).sum())

    @property
    def area(self):
        return self.length*self.width.mean() + self.dot*np.pi*(self.width.max()/2)**2

    @property
    def nbytes(self):
        return sum(getattr(self, k).nbytes for k in self.__slots__ if isinstance(getattr(self, k), np.ndarray))


def unit(x):
    return np.clip(x, 0, 1)


def interpolate_rgb(pitch, stops, pigments):
    return np.column_stack([np.interp(pitch, stops, c) for c in zip(*pigments)])


def colors(pitch, harmonic, centroid, style):
    light = unit((np.log2(np.maximum(centroid, 180)) - 8) / 4)
    if style.palette == "iwa":
        base = interpolate_rgb(pitch, style.iwa_pitches, style.iwa)
        return np.clip(base * (.68 + .52*light[:, None] + .12*harmonic[:, None]), 0, 255)
    if style.palette == "mineral":
        base = interpolate_rgb(pitch, style.pitches, style.minerals)
        return np.clip(base * (.81 + .32 * light[:, None] + .09 * harmonic[:, None]), 0, 255)
    # Interpolate the unwrapped hue, then convert HSV to RGB continuously.
    hue = np.interp(pitch, style.pitches, style.hues) / 60
    k = (hue[:, None] + (5, 3, 1)) % 6
    saturation = .68 + .2 * harmonic
    value = .37 + .43 * light + .06 * harmonic
    return 255 * value[:, None] * (1 - saturation[:, None] * unit(np.minimum(k, 4 - k)))


def _drops(index, intensity, width, style):
    # Integrated rate keeps droplet births tied to the original performance clock.
    mass = np.cumsum(intensity * HOP_SECONDS * style.spray_rate)
    count = int(mass[-1])
    if not count:
        return np.empty((0, 5), 'f')
    sample = np.searchsorted(mass, np.arange(count) + .95)
    rng = np.random.default_rng([style.seed, index, 2])
    strength = intensity[sample]
    angle = rng.uniform(0, 2*np.pi, count)
    # A stronger blast fans out from the center rather than following a ring.
    angle += .55*(1-strength)*np.sin(2*angle)
    reach = .4 * width[sample] + style.spray_radius * rng.random(count)**1.6 * strength**.6
    size = .7 + (1 + strength * 7) * rng.random(count)**2
    return np.column_stack((sample, reach*np.cos(angle), reach*np.sin(angle), size, strength)).astype('f')


def _technique(confidence, harmonic, flatness, db, splash, linked, outgoing, style):
    """Time-varying brush loading. No absolute level or per-song percentiles."""
    # Combine YIN reliability, non-harmonic power and spectral flatness.
    # This is a brush control, not a calibrated harmonic-to-noise measurement.
    residue = unit(1-harmonic)
    noise = .42*unit(1-confidence) + .38*residue + .20*unit(24*flatness)
    noise = smooth(np.minimum(noise, .24), style.quality_radius)
    articulation = style.layers == "articulation"
    knee = style.articulation_knee if articulation else style.timbre_knee
    core = 1 / (1 + (noise/knee)**style.quality_contrast)

    # Envelope motion uses dB differences, independent of microphone gain.
    t = np.arange(len(db))*HOP_SECONDS
    if articulation:
        # Load the brush on a new rise and let the pigment drain on a fall.
        # Look about 90 ms back, without counting a clipped leading frame
        # as an accent at every legato boundary.
        contour = smooth(db, 4)
        change = contour - contour[np.maximum(0, np.arange(len(db))-8)]
        edge = np.tanh(change/4) * unit(t/.12)
        core = unit(core + .78*edge*unit((.13-noise)/.09))
        if not outgoing:
            tail = unit(1-(t[-1]-t)/style.release_s)
            fade = unit((db[-18:].max()-db)/9)
            core *= 1 - tail*(.8+.2*fade)
    if not linked:
        # How close to its early peak was the voice after two hops?
        deficit = db[:16].max() - db[min(2, len(db)-1)]
        prompt = unit(1-deficit/10)
        entry = unit(1-t/style.attack_s)
        if articulation:
            entry = entry**.55
        core *= 1 - (1-prompt)*entry
        core += (1-core)*prompt*entry*unit((.12-noise)/.08)
    # Keep attacks and a locally rough shout opaque even at low periodicity.
    burst = unit((splash-.08)/.22)
    return unit(smooth(core + (1-core)*burst, 3)).astype('f')


def make_gestures(f: AcousticFeatures, style: Style = DEFAULT, first_id=0, previous=None, next_start=None):
    unpitched = unpitched_frames(f) if style.paint_white else None
    if unpitched is not None and unpitched.any():
        f = replace(f, f0_hz=np.where(unpitched, np.nan, f.f0_hz), voiced=f.voiced & ~unpitched)
    pitch = clean_pitch(f)
    events = detect_events(f, pitch, unpitched)
    return _paint(f, style, first_id, previous, next_start, events, pitch, unpitched)


def paint_event(f, style, index, previous, following, event, trend, vibrato, unpitched):
    """Map a completed Mono event using its existing contour and absolute frame bounds."""
    local = Event(0, len(f.time_s), event.linked)
    stroke, = _paint(f, style, index, previous, following.first * HOP_SECONDS if following else None,
                     [local], None, unpitched, motion=(trend, vibrato),
                     next_linked=bool(following and following.linked))
    stroke.event = event
    return stroke


def _paint(f, style, first_id, previous, next_start, events, pitch, unpitched,
           motion=None, next_linked=False):
    gestures = []
    for i, event in enumerate(events):
        region = event.region
        time = f.time_s[region]
        start = float(time[0])
        end = float(f.time_s[event.stop]) if event.stop < len(f.time_s) else f.duration_s
        duration = end - start
        u = (time - start) / (time[-1] - start)
        if i:
            previous = gestures[-1].end
        following = f.time_s[events[i+1].first] if i+1 < len(events) else next_start
        before = start - previous if previous is not None else .25
        after = following - end if following is not None else .25
        outgoing = events[i+1].linked if i+1 < len(events) else next_linked
        isolation = unit((before + after) / .23)
        dot = float((.30 + .70 * isolation) / (1 + (duration/style.dot_seconds)**4))
        if event.linked or outgoing:
            dot = 0.
        db = 20 * np.log10(np.maximum(f.rms[region].astype(float), 1e-8))
        level = unit((smooth(db, 7) - style.db_floor) / (style.db_ceiling - style.db_floor))
        pressure = level**1.55
        narrow, broad = style.width_range
        width = narrow + (broad - narrow) * pressure
        attack = unit((db[min(4, len(db)-1)] - db[0]) / 16)
        release = unit((db[max(0, len(db)-5)] - db[-1]) / 16)
        enter = 1 if event.linked else unit(u / min(.25 - .11*attack, .28/duration))**.64
        leave = 1 if outgoing else unit((1-u) / min(.43 - .15*release, .72/duration))**.76
        # A loaded belly and a long, fine exit. Preserve pressure at legato joins.
        belly = np.sin(np.pi*u)**.48
        if event.linked or outgoing:
            belly = .76 + .24*belly
        profile = (enter*leave)**.27 * belly * (1.21 - .38*u)
        width *= dot + (1-dot) * (.016 + .984*profile)

        def read(array, default):
            if array is None:
                return np.full(len(u), default)
            return smooth(np.nan_to_num(array[region], nan=default), 2)

        confidence = read(f.confidence, 1.)
        harmonic = read(f.harmonic, .85)
        centroid = read(f.spectral_centroid_hz, 900.)
        breath = unit((1 - confidence)*1.65 + .5*(1-harmonic))
        density = unit(style.pigment_load * (.41 + .47*level) * (1 - .25*breath))
        rough = unit((1 - confidence - .075) / .32)
        brightness = unit((centroid - 950) / 2600)
        onset = unit(np.diff(db, prepend=db[0]) / 9)
        splash = unit((level-.58)/.34) * rough * (.28+.72*brightness) * (1+.65*onset)
        # Lost F0 at a pitch step alone must not create droplets.
        noisy = read(f.flatness, 0.)
        splash = unit(splash * unit(noisy/.08 + (1-harmonic)*.45))
        white = None
        if unpitched is not None and unpitched[region].any():
            white = unpitched[region]
            splash[white] = 0
        technique = None
        if style.layers in VOICE_LAYERS:
            technique = _technique(confidence, harmonic, noisy, db, splash, event.linked, outgoing, style)
        if motion is not None:
            base, wiggle = motion
        else:
            track = pitch[region].copy()
            # A short exact octave at either edge is a common subharmonic lock.
            if len(track) > 16:
                for edge in (track, track[::-1]):
                    jumps = np.diff(edge[:8])
                    octave = np.flatnonzero(np.abs(np.abs(jumps)-12) < .65)
                    if len(octave):
                        j = octave[0]
                        edge[:j+1] += np.sign(jumps[j])*12
            base, wiggle = separate_motion(track)
        displacement = style.vibrato_px * np.tanh(wiggle) * unit((confidence - .48)/.36)
        if white is None:
            rgb = colors(base, harmonic, centroid, style)
        else:
            rgb = np.empty((len(u), 3))
            rgb[~white] = colors(base[~white], harmonic[~white], centroid[~white], style)
            rgb[white] = style.shell_white
            displacement[white] = wiggle[white] = 0
            if technique is not None:
                technique[white] = 0
            # Keep white translucent and let the grain catch reflected light.
            density[white] = .68 + .24*level[white]
        travel = style.reach * (1 - np.exp(-duration/style.duration_scale))
        x = u * (travel + 12) * (1-dot)
        y = -style.pitch_rise * np.tanh(base/19)
        if white is not None:
            # Formants move the brush without becoming a note or a hue.
            first, second = read(f.f1_hz, 600), read(f.f2_hz, 1600)
            resonance = smooth(.5*first/300 + .5*second/700, 10)
            y[white] = np.interp(time[white], time[~white], y[~white]) if (~white).any() else 0
            y[white] -= style.resonance_bend * (resonance[white]-np.mean(resonance[white]))
            y = smooth(y, 5)
            base[white] = np.nan
        # Limit ornamental curvature during strong glides.
        if style.layout in ("sweep", "phrase", "field"):
            # Ease very brief pitch locks in the brush motion only.
            trend = smooth(y, 12)
            y = trend + 7*np.tanh((y-trend)/12)
        else:
            bend = style.bend * x[-1] / (1 + (np.ptp(np.nan_to_num(base))/1.45)**2)
            y = y - bend * np.sin(u*np.pi)
        gestures.append(Stroke(first_id+i, event, start, end, dot, time, np.column_stack((x, y)),
                               width, pressure, rgb, density, breath, base, wiggle, displacement,
                               splash, _drops(first_id+i, splash, width, style), lift=not outgoing, technique=technique, white=white,
                               brightness=float(np.median(np.log2(np.maximum(centroid, 180))))))
    return gestures


def map_strokes(features, style=DEFAULT):
    from .composition import compose
    return compose(make_gestures(features, style), style).strokes
