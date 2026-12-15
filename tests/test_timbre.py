"""Field controls and the two brush responses use the same local commands."""

from io import BytesIO

import numpy as np
import pytest

from synthesis import timbre, voice
from vox_picta.browser_features import extract_browser_features
from vox_picta.diagnostics import command
from vox_picta.mapping import map_strokes
from vox_picta.pipeline import Performance
from vox_picta.render import render_image
from vox_picta.style import DEFAULT, VOICE_LAYERS, Style


def load(pcm, layers):
    stroke, = map_strokes(extract_browser_features(pcm), Style(layers=layers))
    return stroke


def fade(t):
    return .12*np.clip((t-1)/.9, 0, 1)


@pytest.mark.parametrize("layers", VOICE_LAYERS)
def test_voice_quality_works_at_equal_rms_and_under_gain(layers):
    assert DEFAULT.layout == "field"
    solid, air = timbre(), timbre(.12)
    assert np.std(air) == pytest.approx(np.std(solid), rel=.01)
    a, b = load(solid, layers), load(air, layers)
    assert a.technique[25:-25].min() > .9
    assert b.technique[25:-25].max() < .1
    assert np.median(a.width) == pytest.approx(np.median(b.width), rel=.01)
    softer = load(air*.5, layers)
    assert np.median(softer.width) < np.median(b.width)
    np.testing.assert_allclose(softer.technique[25:-25], b.technique[25:-25], atol=.005)


@pytest.mark.parametrize("layers", VOICE_LAYERS)
def test_within_note_reversal_attack_and_shout(layers):
    for breath, direction in [(fade, 1), (lambda t: .12-fade(t), -1)]:
        s = load(timbre(breath), layers)
        control = s.technique[::direction]
        assert control[30:72].mean() > .9
        assert control[-72:-30].mean() < .1
        assert np.abs(np.diff(control[40:-40])).max() < .15
        assert np.count_nonzero((control > .25) & (control < .75)) >= 3
    hard = load(timbre(.013), layers)
    soft = load(timbre(.013, attack=.48), layers)
    assert hard.technique[:7].mean() > soft.technique[:7].mean() + .35
    shout = load(voice(2, level=.43, rough=lambda t: .60*(t>.92)), layers)
    assert len(shout.drops) > 50 and shout.technique[98:-10].min() > .9


def test_articulation_releases_sooner_and_does_not_erase_clear_sustains():
    sample = timbre(release=.37)
    a, b = [load(sample, name) for name in VOICE_LAYERS]
    assert a.technique[-15:-5].mean() > b.technique[-15:-5].mean() + .25
    assert b.technique[40:-40].mean() > .9


@pytest.mark.parametrize("layers", VOICE_LAYERS)
def test_commands_and_pixels_in_both_streaming_modes(layers, monkeypatch):
    pcm = np.r_[timbre(fade), np.zeros(5300), voice(.8, level=.42, rough=.59)]
    features = extract_browser_features(pcm)
    reference = map_strokes(features, Style(layers="impasto"))
    style = Style(layers=layers)

    def paint(strokes):
        output = BytesIO()
        render_image(strokes, style).save(output, format="PNG")
        return output.getvalue()

    offline = map_strokes(features, style)
    for a, b in zip(reference, offline, strict=True):
        local = command(b)
        assert len(local["technique"]) == len(b.time)
        local["technique"] = None
        assert command(a) == local
    expected = paint(offline)
    job = Performance(22050, style=style, retain_features=False)
    for block in np.array_split(pcm, 371):
        job.push(block)
    f, result = job.finish()
    assert f is None
    assert list(map(command, offline)) == list(map(command, result.strokes))
    monkeypatch.setattr("vox_picta.render.PIXELS_PER_BATCH", 1861)
    assert paint(result.strokes[::-1]) == expected
