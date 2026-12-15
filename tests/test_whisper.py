"""Optional breath and unpitched-white studies, with negative controls."""

from dataclasses import replace
from io import BytesIO

import numpy as np
import pytest

from synthesis import SAMPLE_RATE, aspirated_vowel, timbre, whisper
from vox_picta.browser_features import extract_browser_features
from vox_picta.diagnostics import command
from vox_picta.events import detect_events
from vox_picta.mapping import map_strokes
from vox_picta.pipeline import Performance
from vox_picta.render import _paper, render_image
from vox_picta.style import Style

AIR = Style(layers="timbre", whisper="pitch")
WHITE = Style(layers="timbre", whisper="cool")


def analyze(x):
    return extract_browser_features(x, whisper=True)


@pytest.mark.parametrize("hz", [150, 220, 330, 440])
@pytest.mark.parametrize("fraction", [.15, .42, .70])
def test_quiet_pitch(hz, fraction):
    f = analyze(timbre(fraction, hz=hz, rms=.003, seconds=2))
    assert len(detect_events(f)) == 1
    assert np.mean(abs(1200*np.log2(f.f0_hz[10:-10]/hz)) < 50) > .95


def test_vowel_bridges_only_continuous_breath():
    x = aspirated_vowel(breath=lambda t: np.where(abs(t-1)<.09, 1, .20))
    f = analyze(x)
    assert np.nanmedian(f.f1_hz) == pytest.approx(570, abs=35)
    assert np.nanmedian(f.f2_hz) == pytest.approx(1650, abs=45)
    assert len(detect_events(replace(f, f1_hz=None))) == 2
    assert len(detect_events(f)) == 1
    assert np.isnan(f.f0_hz[86])
    x[SAMPLE_RATE-1500:SAMPLE_RATE+1500] = 0
    assert len(detect_events(analyze(x))) == 2


def test_translucent_film_preserves_commands():
    f = analyze(timbre(.42, seconds=1.2, rms=.004))
    strokes = map_strokes(f, AIR)
    stroke, = strokes
    assert stroke.technique.max() < .1
    paper = np.asarray(_paper(np.random.default_rng(AIR.seed)), dtype=int)

    def contrast(style):
        return np.abs(np.asarray(render_image(strokes, style))-paper).sum()

    assert contrast(AIR) > contrast(replace(AIR, veil_gain=0))*1.1


def test_whisper_has_no_pitch_vibrato_or_accent():
    f = analyze(whisper())
    assert not f.voiced.any()
    assert not map_strokes(f, AIR)
    s, = map_strokes(f, WHITE)
    assert s.end-s.start > 1.1
    assert all(x is None for x in command(s)["semitones"])
    assert s.white.all() and (s.pigment == 255).all()
    assert not (s.vibrato.any() or s.displacement.any() or s.accent or len(s.drops))
    assert not s.technique.any()


def test_white_transition_and_streaming_png():
    vowel = aspirated_vowel(1.6, breath=.085)
    m = np.clip((np.arange(len(vowel))/SAMPLE_RATE-.48)/.32, 0, 1)
    x = np.r_[vowel*(1-m)+whisper(1.6)*m, np.zeros(4200), whisper()]
    strokes = map_strokes(analyze(x), WHITE)
    a, b = strokes
    assert not a.white[0] and a.white[-1] and b.white.all()
    assert np.isnan(a.pitch[a.white]).all()
    assert np.max(np.abs(np.diff(a.pigment, axis=0))) < 60
    job = Performance(SAMPLE_RATE, True, WHITE)
    for block in np.array_split(x, 297):
        job.push(block)
    f, composition = job.finish()
    assert len(f.minimum) == len(f.f1_hz) == len(f.f2_hz)
    assert list(map(command, composition.strokes)) == list(map(command, strokes))

    def png(seq, style):
        out = BytesIO()
        render_image(seq, style).save(out, format="PNG")
        return out.getvalue()

    assert png(strokes, WHITE) == png(composition.strokes, WHITE)
    assert png(strokes, WHITE) != png(strokes, replace(WHITE, whisper="pure"))


def test_broad_noise_and_stationary_resonances_do_not_paint():
    for signal in [np.zeros(SAMPLE_RATE), timbre(1), aspirated_vowel(4, breath=1),
                   np.random.default_rng(9).normal(0, .05, SAMPLE_RATE*3)]:
        assert not map_strokes(analyze(signal), WHITE)


def test_short_resonance_lock_is_not_a_staccato_attack():
    x = aspirated_vowel(4, seed=3, breath=1)
    assert not map_strokes(analyze(x*.08/x.std()), WHITE)
    sound = timbre(.32, seconds=.105, rms=.007, release=.022)
    gap = np.zeros(4400)
    gestures = map_strokes(analyze(np.tile(np.r_[gap, sound, gap], 3)), WHITE)
    assert len(gestures) == 3 and all(s.dot > .85 for s in gestures)
