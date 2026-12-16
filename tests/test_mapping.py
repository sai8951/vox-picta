import numpy as np
import pytest

from synthesis import separated, vibrato, voice
from vox_picta.browser_features import extract_browser_features
from vox_picta.mapping import colors, make_gestures
from vox_picta.style import Style


def single(*args, **kwargs):
    stroke, = make_gestures(extract_browser_features(voice(*args, **kwargs)))
    return stroke


def test_absolute_level_duration_and_register():
    soft, loud = (single(level=a) for a in (.006, .35))
    assert np.median(loud.width) > 2 * np.median(soft.width)
    np.testing.assert_allclose(soft.pigment[25], loud.pigment[25], atol=.1)
    low, high = (single(5, hz=h) for h in (110, 440))
    assert np.linalg.norm(low.pigment[25]-high.pigment[25]) > 75
    assert low.length > loud.length > single(.16).length


@pytest.mark.parametrize("palette", ["iwa", "hue", "mineral"])
def test_distinct_semitones_in_the_singing_register(palette):
    pitch = np.arange(-9, 21)  # C3 through F5
    rgb = colors(pitch, np.full(len(pitch), .85), np.full(len(pitch), 900.), Style(palette=palette))
    # Guard against long, nearly flat stretches at a fixed timbre.
    assert np.linalg.norm(np.diff(rgb, axis=0), axis=1).min() > 12


@pytest.mark.parametrize("direction", [1, -1])
@pytest.mark.parametrize("gain", [1, -1])
def test_glide_and_dynamics(direction, gain):
    stroke = single(3, lambda t: 220*2**(direction*(1-np.exp(-2*t))),
                    lambda t: .055*2**(gain*(t-1.5)*1.5))
    early, mid, late = 20, 110, -70
    assert direction*(stroke.xy[early, 1] - stroke.xy[late, 1]) > 45
    assert gain*(stroke.width[late] - stroke.width[early]) > 15
    a, b, c = stroke.pigment[[early, mid, late]]
    assert np.linalg.norm(a-b) > 3*np.linalg.norm(b-c)


def test_late_vibrato():
    stroke = single(4, lambda t: 150*2**(.24*t + .07*np.sin(2*np.pi*6*t)*(t>2)),
                    lambda t: .03+.08*t)
    assert np.std(stroke.displacement[20:120]) < .2
    assert np.std(stroke.displacement[-115:-20]) > 5
    assert stroke.width[40] < stroke.width[-90]


def test_staccato_and_splash():
    dots = make_gestures(extract_browser_features(separated(seconds=.09)))
    assert len(dots) == 3 and min(d.dot for d in dots) > .85
    assert single(.13).dot > single(.18).dot > single(.25).dot
    assert not len(single(level=.6).drops)
    shout = single(2, level=.43, rough=lambda t: .53*(t>1))
    assert len(shout.drops) > 30
    assert shout.time[shout.drops[:, 0].astype(int)].min() > .95
    assert len(single(.16, level=.42, rough=.52).drops) > 0
