"""Position related gestures without rotating away pitch direction."""

from dataclasses import dataclass, replace
from math import cos, exp, pi, sin

import numpy as np

from .events import smooth
from .mapping import Stroke, interpolate_rgb
from .style import DEFAULT

CANVAS_SIZE = (1600, 900)


@dataclass(slots=True)
class Composition:
    strokes: tuple[Stroke, ...]
    occupancy: float
    voiced_s: float
    coverage: float  # integrated brush area in paper equivalents, counting overlaps


def _place(group, center, heading):
    lengths = [s.xy[-1, 0] for s in group]
    reach = sum(lengths)
    # Fold extended legato phrases back through the paper without lifting.
    span = min(1210, reach)
    sign = 1 if cos(heading) >= 0 else -1
    tilt = .53 * sin(heading) if len(group) == 1 else 0.
    offset = 0
    paths = []
    for s, length in zip(group, lengths):
        x, y = s.xy.T
        # Do not let the layout invert a small, sustained rise or fall.
        motion = s.contour[-1]-s.contour[0]
        slope = tilt / (1 + (np.ptp(s.contour)/1.25)**2)
        if slope*motion > 0:
            slope *= exp(-(motion/.18)**2)
        along = offset + x
        paper_x = sign * (span/2 - np.abs(along % (2*span) - span))
        paper_y = y + slope * (x-length/2)
        if paths:
            # Meet in the middle of the pitch step instead of inserting a connector.
            join = (paths[-1][-1, 1] + paper_y[0]) / 2
            for side in (paths[-1][::-1, 1], paper_y):
                n = min(len(side), 5)
                side[:n] += (join - side[0]) * np.linspace(1, 0, n)**2
        paths.append(np.column_stack((paper_x, paper_y)))
        offset += length

    yield from _position(group, paths, center, 0.)


def _position(group, paths, center, bleed, easing=0):
    points = np.concatenate(paths)
    if easing and len(paths) > 1:
        # Ease direction changes across note joins and folds before applying
        # the measured vibrato. Keep independent times, widths and pigments.
        points = np.column_stack([smooth(axis, easing) for axis in points.T])
    dx, dy = np.gradient(points, axis=0).T
    normal = np.column_stack((-dy, dx)) / np.maximum(.001, np.hypot(dx, dy))[:, None]
    points += normal * np.concatenate([s.displacement for s in group])[:, None]
    sizes = np.array([len(path) for path in paths])
    ends = np.cumsum(sizes)
    for join in ends[:-1]:
        points[join-1:join+1] = points[join-1:join+1].mean(0)
    lo, hi = points.min(0), points.max(0)
    pad = max(float(s.width.max()) for s in group)*.56 + 22
    room = np.array(CANVAS_SIZE) - 2*pad
    # Only pathological excursions need compression. Keep brush pressure intact.
    scale = np.minimum(1, room / np.maximum(1, hi-lo))
    points = (points - (hi+lo)/2) * scale
    margin = pad + (hi-lo)*scale/2
    lower, upper = margin, CANVAS_SIZE-margin
    if bleed:
        # A tip may leave the sheet. Keep the middle of every note visible,
        # including the shortest notes at the ends of a long legato chain.
        middle = points[ends - (sizes+1)//2]
        inset = 2 * bleed * margin
        lower = np.maximum(margin-inset, 12-middle.min(0))
        upper = np.minimum(CANVAS_SIZE-margin+inset, CANVAS_SIZE-middle.max(0)-12)
    points += np.clip(center, lower, upper)
    offset = 0
    for s in group:
        xy = points[offset:offset+len(s.time)]
        offset += len(s.time)
        drops = s.drops.copy()
        yield replace(s, xy=xy, drops=drops)


def _sweep(groups, voiced, extent, style):
    """Carry phrasing across the sheet. Progress may retrace x, never a fixed orbit."""
    centers = np.array([np.mean(g[0].contour) for g in groups])
    levels = np.array([np.mean(g[0].pressure) for g in groups])
    lengths = np.array([g[-1].end-g[0].start for g in groups])
    rests = np.maximum(0, [0] + [b[0].start-a[-1].end for a, b in zip(groups, groups[1:])])
    gaps = 1-np.exp(-rests/.4)
    median = np.median(centers)
    pitch = np.tanh((centers-median)/7)
    register = np.tanh(median/8)
    energy = np.tanh((levels-.4)*4)
    # The brush travels farther after a breath. Normalise short phrases around
    # their centre of mass, leaving room for the loaded ends.
    stride = style.sweep_stride*(.26 + .68*np.minimum(lengths, 1.55) + .72*gaps)
    clock = np.cumsum(stride) - .5*stride
    phase = clock + .28*register
    x = 1 - np.abs(phase%4-2)
    direction = np.where(phase%4 < 2, 1, -1)
    tilt = -.72*np.tanh(2*register - 1.2*energy.mean())
    turn = 1.7 + .7*pitch.std()
    shape = 1.8*register + 2.5*energy.mean()
    arc = np.sin(turn*x + shape)
    y = (tilt*x + .58*arc + .29*np.sin(phase*1.35 + shape)
         - .36*pitch + .18*energy)
    # Successive passes slip out of register, filling between earlier marks.
    y += .39*np.sin(phase*1.93 + 1.2*register)
    y -= .66*y.mean()
    heading = np.arctan(.48*(tilt + .58*turn*np.cos(turn*x+shape))
                        + .18*np.cos(phase*1.35+shape)*direction)
    heading += .29*pitch + .2*energy
    spread = 1-exp(-voiced/style.sweep_growth_s)
    span = .33*extent+.67*spread
    anchors = np.array(CANVAS_SIZE)/2 + span*np.column_stack((x, y))*style.sweep_span
    staccato = np.array([g[0].dot for g in groups])
    bursts = np.array([g[0].splash.max() for g in groups])
    scatter = np.maximum(staccato, bursts)
    jitter = np.random.default_rng([style.seed, 4]).uniform(-1, 1, anchors.shape)
    anchors += (max(span, .35)*style.scatter*scatter[:, None])*jitter*(800, 450)
    if len(groups) == 1:
        anchors[0] = (800, 450)
        heading[0] = -.18
    elif len(groups) <= 5:
        step = 87 + 135*gaps + 112*np.minimum(1, lengths)
        walk = np.cumsum(step)
        anchors[:, 0] = 800 + walk-walk.mean()
    bend = .76*np.sin(phase*1.28 + shape + .5) + .46*np.sin(turn*x + shape) + .22*pitch
    return zip(anchors, heading, direction, bend)


def _context(values, distances, decay):
    """One-sided exponentially weighted sum, excluding the current group."""
    out = np.zeros_like(values)
    falloff = np.exp(-distances / decay)
    for i in range(1, len(values)):
        out[i] = falloff[i-1] * (values[i-1] + out[i-1])
    return out


def _phrasing(groups, voiced, extent, style):
    # Aggregate every note in a legato chain. Position is shared by the group,
    # while its original motion and pressure remain on the frame clock.
    duration = np.array([g[-1].end-g[0].start for g in groups])
    rests = np.maximum(0., [b[0].start-a[-1].end for a, b in zip(groups, groups[1:])])
    pitch = np.array([sum(s.contour.sum() for s in g) / sum(len(s.time) for s in g) for g in groups])
    pressure = np.array([sum(s.pressure.sum() for s in g) / sum(len(s.time) for s in g) for g in groups])
    before = _context(duration, rests, style.breath_s)
    after = _context(duration[::-1], rests[::-1], style.breath_s)[::-1]
    progress = (before-after) / (before+duration+after+.3)
    length = np.tanh((before+duration+after-3)/4)
    gaps = -np.expm1(-np.r_[0., rests]/style.breath_s)
    # Absolute elapsed time for ordinary rests keeps small segmentation errors
    # local. Very long silences never move the brush indefinitely.
    clock = np.cumsum(duration+np.minimum(1.6, np.r_[0., rests])) - .5*duration
    steps = np.diff(clock)
    weights = np.minimum(duration, 2.)

    def neighborhood(v):
        samples = v*weights
        past = _context(samples, steps, style.context_s)
        future = _context(samples[::-1], steps[::-1], style.context_s)[::-1]
        return past + samples + future

    norm = neighborhood(np.ones_like(duration))
    register = np.tanh(np.median(pitch)/9)
    energy = np.tanh(4*(np.median(pressure)-.38))
    p = np.tanh((pitch-np.median(pitch))/6)
    v = np.tanh((pressure-np.median(pressure))*5)
    melody = neighborhood(p)/norm
    volume = neighborhood(v)/norm
    duty = duration / (duration + np.r_[0., rests])
    density = neighborhood(duty-gaps)/norm
    inflection = np.tanh(np.gradient(melody)*5)
    momentum = np.tanh(np.gradient(volume)*5)
    spread = np.tanh(p.std() + v.std())
    # A bounded phase correction steers each pass without accumulating
    # errors from every earlier F0 estimate, onset or breath.
    phase = clock/style.pass_s + .72*progress + .48*volume + .34*density
    if style.layout == "phrase":
        x = .89*np.sin(phase-1.3) + .29*progress + .17*volume
        slope = .82*np.tanh(1.6*energy-register+.68*length)
        turn = (1.7+spread)*x + 1.8*energy - 1.6*register
        curve = .79*np.sin(turn)
        y = (slope*x - .48*melody - .24*p + .26*volume + .52*curve
             + .41*np.sin(.66*phase+1.8*register) + .32*progress)
        angle = (.53*slope + .56*np.cos(turn)
                 - .47*inflection + .31*progress - .21*p + .26*momentum)
        bend = .87*length - .84*progress + .56*melody + .8*curve
    else:
        # Bring related registers and intensities together across different
        # phrases, while allowing temporal neighbours to overlap.
        x = 1.21*volume + .44*v + .58*density + .56*np.sin(phase) + .26*progress
        tilt = .58*np.tanh(energy + register + length)
        y = (-.71*melody - .43*p + .4*length + .43*np.cos(phase*.83)
             + .46*progress - tilt*x + .34*np.sin(x*2.5+register))
        angle = (.47*(volume-melody) + .58*progress + .15*energy
                 - .36*inflection - tilt + .5*np.cos(x*2.5+register))
        bend = .95*density + .56*p - .47*v + .48*register - .77*momentum

    coords = np.column_stack((x, y))
    coords -= coords.mean(0)
    coords /= np.sqrt(np.mean(coords**2, axis=0) + (.16, .22))
    span = .33*extent + .67*(1-exp(-voiced/style.sweep_growth_s))
    anchors = np.array(CANVAS_SIZE)/2 + span * np.tanh(coords*.96) * style.sweep_span
    if len(groups) <= 5:
        walk = np.cumsum(87 + 135*gaps + 112*np.minimum(1, duration))
        anchors[:, 0] = 800 + walk-walk.mean()
    return zip(anchors, np.tanh(angle), np.ones_like(duration), np.tanh(bend))


def _sweep_path(group, anchor, angle, sign, bend, style, extent):
    # Keep ascent and descent in paper coordinates. Rotate only the guide curve.
    lengths = [s.xy[-1, 0] for s in group]
    total = sum(lengths)
    span = min(total, style.reach)
    paths = []
    cursor = 0
    # On legato passages share one tilt, flattening it for large slides.
    if len(group) > 1:
        excursion = max(abs(s.contour[-1]-s.contour[0]) for s in group)
        angle /= 1 + (excursion/5)**2
    for s, length in zip(group, lengths):
        x, y = s.xy.T
        u = x/length
        along = x+cursor
        sweep = sign * (span/2-np.abs(along%(2*span)-span))
        bow = style.bend*length/(1+(np.ptp(s.contour)/3)**2)
        arc = bow * bend * 4*u*(1-u)*(.8+.4*u)
        tilt = angle
        if len(group) == 1:
            motion = s.contour[-1]-s.contour[0]
            if angle*sign*motion > 0:
                tilt *= exp(-(motion/.35)**2)
            tilt /= 1+(np.ptp(s.contour)/6)**2
        px = sweep*cos(tilt) - arc*sin(tilt)
        py = sweep*sin(tilt) + arc*cos(tilt) + y
        paths.append(np.column_stack((px, py)))
        cursor += length
    bleed = style.edge_bleed * np.clip((extent-.28)/.32, 0, 1)
    yield from _position(group, paths, anchor, bleed, style.legato_easing)


def _accents(strokes, style):
    # A second mineral on the brightest notes. Leave the main pitch
    # gradient intact on slides and when there is no timbre contrast.
    strokes = [s for s in strokes if s.white is None or not s.white.all()]
    if not strokes:
        return
    brightness = np.array([s.brightness for s in strokes])
    center = np.median(brightness)
    spread = max(.16, np.median(np.abs(brightness-center))*1.48)
    weights = np.clip(((brightness-center)/spread-.58)*2.1, 0, 1)
    for s, w in zip(strokes, weights):
        if w > 0:
            # Timbre controls the amount. Both pigments follow absolute pitch.
            voiced = slice(None) if s.white is None else ~s.white
            pitch = s.pitch[voiced]
            accent = interpolate_rgb(pitch, style.iwa_pitches, style.accents)
            mix = style.accent_load*w*w*(3-2*w)/(1+(np.ptp(pitch)/8)**4)
            s.accent = float(mix)
            s.pigment = s.pigment.copy()
            s.pigment[voiced] = s.pigment[voiced]*(1-mix) + accent*mix


def compose(gestures, style=DEFAULT):
    if not gestures:
        return Composition((), 0, 0, 0)
    voiced = sum(s.end-s.start for s in gestures)
    count = len(gestures)
    low, high = style.occupancy_range
    extent = low + (high-low)*(1-exp(-(voiced + count*.16)/style.expansion_s))
    groups = []
    for s in gestures:
        if not s.event.linked:
            groups.append([])
        groups[-1].append(s)
    placed = []
    if style.layout in ("sweep", "phrase", "field"):
        trajectory = _sweep if style.layout == "sweep" or len(groups) == 1 else _phrasing
        for group, guide in zip(groups, trajectory(groups, voiced, extent, style), strict=True):
            placed.extend(_sweep_path(group, *guide, style, extent))
    else:
        # Bound the contribution of rests. An extended silence does not expand the layout.
        first = groups[0][0].start
        clock = 0
        for i, group in enumerate(groups):
            s = group[0]
            rest = max(0., s.start-first)
            clock += .56 * (1-exp(-rest/.36))
            duration = group[-1].end-s.start
            phase = (clock+duration/2)*.41
            register = np.tanh(s.contour.mean()/12)
            angle = phase - 2.28
            if style.layout == "spiral":
                radius = .79 + .16*sin(phase*.37) + .07*cos(phase*.83)
                x, y = radius*cos(angle), radius*sin(angle)
                heading = angle + pi/2
            else:
                x, y = sin(phase*.73-1.15), .75*sin(phase*1.15+.62)
                heading = .85*cos(phase*1.15) + pi*(cos(phase*.73-1.15) < 0)
            if len(groups) == 1:
                x = y = 0
                heading = -.18
            center = (800 + extent*710*x, 450 + extent*385*(.86*y - .47*register))
            if 1 < len(groups) <= 5:
                # Space short detached events across a balanced, open arc.
                gap = .56*(1-exp(-rest/.36))
                if i == 0:
                    cursor = 0.
                else:
                    cursor += 80 + 134*gap + 74*min(1, duration)
                center = (505 + cursor, 450 + extent*340*(y-.4*register))
            placed.extend(_place(group, center, heading))
            clock += duration + .12 + .95*exp(-voiced/4) + .46*s.dot
            first = group[-1].end
    # Balance a small constellation as a whole, keeping relative pauses intact.
    if len(groups) <= 8:
        centers = np.array([s.xy.mean(0) for s in placed])
        shift = (np.array([782, 455])-centers.mean(0)) * min(1, (9-len(groups))/5)
        bounds = np.concatenate([s.xy for s in placed])
        shift = np.clip(shift, np.minimum(0, 81-bounds.min(0)),
                        np.maximum(0, np.array(CANVAS_SIZE)-81-bounds.max(0)))
        for s in placed:
            s.xy[:] += shift
    for s in placed:
        if len(s.drops):
            origin = s.xy[s.drops[:, 0].astype(int)]
            pad = s.drops[:, 3:4]*1.5
            s.drops[:, 1:3] = np.clip(origin+s.drops[:, 1:3], pad, CANVAS_SIZE-pad) - origin
    if style.palette == "iwa":
        _accents(placed, style)
    # Pigment left on the brush eases the transition into and out of
    # unpitched white. Blend colors only, never fill the missing F0.
    if style.paint_white:
        for s in placed:
            if s.white is None or s.white.all():
                continue
            mix = smooth(s.white.astype(float), style.white_blend_radius)
            colored = np.flatnonzero(~s.white)
            for channel, white in zip(s.pigment.T, style.shell_white):
                residual = np.interp(np.arange(len(mix)), colored, channel[colored])
                channel[:] = residual*(1-mix) + white*mix
    area = sum(s.area for s in placed)
    return Composition(tuple(placed), extent, voiced, float(area/np.prod(CANVAS_SIZE)))
