"""Opt-in portable traces. No PCM, paths, wall clock or device identifiers."""

import json
from dataclasses import asdict

import numpy as np


def _values(array):
    rounded = np.round(array.astype(float), 5)
    if np.isfinite(rounded).all():
        return rounded.tolist()
    return np.where(np.isfinite(rounded), rounded, None).tolist()


def command(s):
    dx, dy = np.gradient(s.xy, axis=0).T
    direction = np.unwrap(np.arctan2(dy, dx))
    distance = np.hypot(dx, dy)
    return dict(id=s.id, **asdict(s.event), start=s.start, end=s.end, dot=s.dot, length=s.length,
                accent=s.accent, contact=not s.event.linked, lift=s.lift, brush_angle=_values(s.brush_angle),
                white=s.white.tolist() if s.white is not None else None,
                xy=_values(s.xy), width=_values(s.width), rgb=_values(s.pigment),
                technique=_values(s.technique) if s.technique is not None else None,
                pressure=_values(s.pressure), density=_values(s.density), breath=_values(s.breath),
                semitones=_values(s.pitch), vibrato=_values(s.vibrato),
                displacement=_values(s.displacement), splash=_values(s.splash), drops=_values(s.drops),
                direction=_values(direction), speed=_values(distance/np.gradient(s.time)),
                curvature=_values(np.gradient(direction)/np.maximum(.001, distance)))


def trace_parts(features, comp, timings, style, *, summary=False, separation=None, underpaint=False):
    # Build each event separately to avoid a nested Python object per value for the whole song.
    meta = dict(events=len(comp.strokes), voiced_s=comp.voiced_s, occupancy=comp.occupancy,
                coverage=comp.coverage, timings=timings, style=asdict(style),
                feature_bytes=features.nbytes, command_bytes=sum(s.nbytes for s in comp.strokes))
    if separation:
        meta["separation"] = separation
    if underpaint:
        meta["split_underpaint"] = True
    if summary:
        meta["summary_only"] = True
        yield json.dumps(dict(meta=meta))
        return
    yield '{"meta":' + json.dumps(meta, allow_nan=False) + ',"frames":{'
    first = True
    for key, values in vars(features).items():
        if isinstance(values, np.ndarray):
            yield ('' if first else ',') + json.dumps(key) + ':'
            yield json.dumps(_values(values), separators=(',', ':'), allow_nan=False)
            first = False
    yield '},"strokes":['
    for i, stroke in enumerate(comp.strokes):
        if i:
            yield ','
        yield json.dumps(command(stroke), separators=(',', ':'), allow_nan=False)
    yield ']}'


def trace(features, comp, timings, style):
    return ''.join(trace_parts(features, comp, timings, style))
