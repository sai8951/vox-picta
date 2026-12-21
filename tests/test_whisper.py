"""Optional breath and unpitched-white studies, with negative controls."""

from dataclasses import replace
from io import BytesIO

import numpy as np
import pytest

from sonivestigia.mono import EventStream, analyze, detect_events
from synthesis import SAMPLE_RATE, aspirated_vowel, timbre, whisper
from vox_picta.diagnostics import command
from vox_picta.mapping import map_strokes
from vox_picta.pipeline import Performance
from vox_picta.render import _paper, render_image
from vox_picta.style import Style

AIR = Style(layers="timbre", whisper="pitch")
WHITE = Style(layers="timbre", whisper="cool")


def analyze_whisper(x):
    return analyze(x, whisper=True)


@pytest.mark.parametrize("hz", [150, 220, 330, 440])
@pytest.mark.parametrize("fraction", [.15, .42, .70])
def test_quiet_pitch(hz, fraction):
    f = analyze_whisper(timbre(fraction, hz=hz, rms=.003, seconds=2))
    assert len(detect_events(f)) == 1
    assert np.mean(abs(1200*np.log2(f.f0_hz[10:-10]/hz)) < 50) > .95


def test_vowel_bridges_only_continuous_breath():
    x = aspirated_vowel(breath=lambda t: np.where(abs(t-1)<.09, 1, .20))
    f = analyze_whisper(x)
    assert np.nanmedian(f.f1_hz) == pytest.approx(570, abs=35)
    assert np.nanmedian(f.f2_hz) == pytest.approx(1650, abs=45)
    assert len(detect_events(replace(f, f1_hz=None))) == 2
    assert len(detect_events(f)) == 1
    assert np.isnan(f.f0_hz[86])
    x[SAMPLE_RATE-1500:SAMPLE_RATE+1500] = 0
    assert len(detect_events(analyze_whisper(x))) == 2


def test_translucent_film_preserves_commands():
    f = analyze_whisper(timbre(.42, seconds=1.2, rms=.004))
    strokes = map_strokes(f, AIR)
    stroke, = strokes
    assert stroke.technique.max() < .1
    paper = np.asarray(_paper(np.random.default_rng(AIR.seed)), dtype=int)

    def contrast(style):
        return np.abs(np.asarray(render_image(strokes, style))-paper).sum()

    assert contrast(AIR) > contrast(replace(AIR, veil_gain=0))*1.1


def test_whisper_has_no_pitch_vibrato_or_accent():
    f = analyze_whisper(whisper())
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
    strokes = map_strokes(analyze_whisper(x), WHITE)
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
    expected = []
    mono = EventStream(expected.append, rate=SAMPLE_RATE, whisper=True)
    mono.push(x)
    mono.finish()
    assert [s.event for s in composition.strokes] == expected
    assert [s.event for s in composition.strokes] == [a.event, b.event]
    single = Performance(SAMPLE_RATE, style=WHITE, retain_features=False)
    single.push(x)
    features, live = single.finish()
    assert features is None and not single.recent and not single.pending
    assert list(map(command, composition.strokes)) == list(map(command, live.strokes))

    def png(seq, style):
        out = BytesIO()
        render_image(seq, style).save(out, format="PNG")
        return out.getvalue()

    assert png(strokes, WHITE) == png(composition.strokes, WHITE)
    assert png(live.strokes, WHITE) == png(composition.strokes, WHITE)
    assert png(strokes, WHITE) != png(strokes, replace(WHITE, whisper="pure"))


def test_broad_noise_and_stationary_resonances_do_not_paint():
    for signal in [np.zeros(SAMPLE_RATE), timbre(1), aspirated_vowel(4, breath=1),
                   np.random.default_rng(9).normal(0, .05, SAMPLE_RATE*3)]:
        assert not map_strokes(analyze_whisper(signal), WHITE)


def test_short_resonance_lock_is_not_a_staccato_attack():
    x = aspirated_vowel(4, seed=3, breath=1)
    assert not map_strokes(analyze_whisper(x*.08/x.std()), WHITE)
    sound = timbre(.32, seconds=.105, rms=.007, release=.022)
    gap = np.zeros(4400)
    gestures = map_strokes(analyze_whisper(np.tile(np.r_[gap, sound, gap], 3)), WHITE)
    assert len(gestures) == 3 and all(s.dot > .85 for s in gestures)


@pytest.mark.parametrize("mode", [None, "pitch", "cool", "pure"])
def test_all_modes_preserve_commands_and_png_across_chunks(mode):
    style = replace(WHITE, whisper=mode)
    pcm = np.r_[aspirated_vowel(1.6, breath=.085), np.zeros(9000), whisper()]

    def paint(chunks, debug):
        job = Performance(SAMPLE_RATE, debug=debug, style=style, retain_features=False)
        for block in np.array_split(pcm, chunks):
            job.push(block)
        features, composition = job.finish()
        assert not job.recent and not job.pending and not job.parts
        assert (features is not None) == debug
        if debug:
            assert (features.f1_hz is not None) == (mode is not None)
            assert features.minimum is not None and features.maximum is not None
        strokes = composition.strokes
        assert strokes
        assert any(s.white is not None and s.white.any() for s in strokes) == style.paint_white
        out = BytesIO()
        render_image(strokes, style).save(out, format="PNG")
        return [s.event for s in strokes], list(map(command, strokes)), out.getvalue()

    assert paint(1, False) == paint(297, True)
