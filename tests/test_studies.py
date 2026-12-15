"""Regression tests for the optional local pigment and acoustic layout studies."""

from dataclasses import replace
from io import BytesIO

import numpy as np
import pytest

from synthesis import voice
from vox_picta.browser_features import extract_browser_features
from vox_picta.composition import compose
from vox_picta.mapping import make_gestures
from vox_picta.render import _deposit, render_image
from vox_picta.style import Style


def example():
    return np.concatenate([
        np.r_[voice(.42, pitch, level), np.zeros(2400+i*750)]
        for i, (pitch, level) in enumerate(zip(
            (190, 270, 290, 200, 320, 290, 160, 180),
            (.12, .14, .32, .08, .12, .27, .16, .08)
        ))
    ])


@pytest.mark.parametrize("layout", ["phrase", "field"])
def test_acoustic_layout_preserves_local_commands_and_is_continuous(layout):
    style = Style(layout=layout)
    features = extract_browser_features(example())
    gestures = make_gestures(features, style)
    original = compose(make_gestures(features))
    result = compose(gestures, style)
    assert len(result.strokes) == len(original.strokes) == 8
    for s, base in zip(result.strokes, original.strokes):
        for key in ("time", "pitch", "pressure", "pigment", "width", "vibrato", "displacement"):
            np.testing.assert_array_equal(getattr(s, key), getattr(base, key))
        assert s.event == base.event
        assert s.accent == base.accent

    def points(notes):
        return np.concatenate([s.xy for s in compose(notes, style).strokes])

    xy = points(gestures)
    np.testing.assert_array_equal(xy, np.concatenate([s.xy for s in result.strokes]))
    slight = [replace(s, pitch=s.pitch+.001, pressure=s.pressure+.0001) for s in gestures]
    jitter = np.abs(points(slight)-xy)
    assert jitter.max() < 1
    loud = [replace(s, pressure=s.pressure+.22) for s in gestures]
    high = [replace(s, pitch=s.pitch+7) for s in gestures]
    dynamics = [replace(s, pressure=s.pressure+delta)
                for s, delta in zip(gestures, np.linspace(-.2, .2, len(gestures)))]
    # Uniform gain mostly changes width. Relative dynamics steer the field.
    for changed in (loud, high, dynamics):
        assert np.mean(np.abs(points(changed)-xy)) > 100*jitter.mean()
    if layout == "field":
        assert np.mean(np.abs(points(dynamics)-xy)) > np.mean(np.abs(points(loud)-xy))


@pytest.mark.parametrize("layout", ["phrase", "field"])
def test_legato_and_glissando_within_new_paths(layout):
    pcm = np.r_[voice(2, lambda t: 220*2**(np.floor(2*t)/5)), np.zeros(5400),
                voice(2, lambda t: 120*2**t), np.zeros(4800), voice(2, lambda t: 480*2**-t)]
    style = Style(layout=layout)
    comp = compose(make_gestures(extract_browser_features(pcm), style), style)
    assert len(comp.strokes) == 6
    for a,b in zip(comp.strokes[:3], comp.strokes[1:4]):
        np.testing.assert_array_equal(a.xy[-1], b.xy[0])
    up, down = comp.strokes[-2:]
    assert up.xy[0,1] > up.xy[-1,1]
    assert down.xy[0,1] < down.xy[-1,1]


def test_local_pigment_depth_separates_washes_and_loaded_marks():
    depth = np.array([0., .9, 15.])
    ridge = Style(layers="impasto")
    reserve = Style(layers="reserve")
    core, wash, load = _deposit(depth, .8, .1, .9, .5, ridge)
    assert core[0] < core[1] < core[2]
    assert wash[0] > wash[1] > wash[2]
    assert np.all(load > depth)
    clear, _, _ = _deposit(depth, .8, .1, .2, .5, reserve)
    bright, _, _ = _deposit(depth, .8, .1, 1., .5, reserve)
    assert clear[0] > clear[-1]
    assert bright[-1] > bright[1] and bright[-1] > 5*clear[-1]


@pytest.mark.parametrize("layers", ["impasto", "reserve"])
def test_pigment_batches_spray_and_order(monkeypatch, layers):
    import vox_picta.render as renderer
    style = Style(layers=layers, layout="field")
    pcm = np.r_[example(), voice(.6, level=.45, rough=.6)]
    comp = compose(make_gestures(extract_browser_features(pcm), style), style)
    assert len(comp.strokes[-1].drops)

    def encode(notes):
        buf = BytesIO()
        render_image(notes, style).save(buf, format="PNG")
        return buf.getvalue()

    expected = encode(comp.strokes)
    monkeypatch.setattr(renderer, "PIXELS_PER_BATCH", 1057)
    monkeypatch.setattr(renderer, "PAPER_ROWS", 69)
    assert expected == encode(comp.strokes[::-1])


@pytest.mark.parametrize("layout", ["phrase", "field"])
def test_quiet_background_does_not_rearrange_the_score(layout):
    pcm = example()
    noise = np.random.default_rng(86).normal(0., 1e-6, pcm.shape)
    style = Style(layout=layout)

    def paths(signal):
        features = extract_browser_features(signal)
        return compose(make_gestures(features, style), style).strokes

    for a, b in zip(paths(pcm), paths(pcm+noise), strict=True):
        np.testing.assert_allclose(a.xy, b.xy, atol=1.)
