"""Cross-stage invariants including streaming, command provenance and PNG encoding."""

from io import BytesIO
import json

import numpy as np
import pytest

from synthesis import voice, vibrato, separated
from vox_picta.browser_features import extract_browser_features
from vox_picta.diagnostics import command, trace
from vox_picta.mapping import map_strokes
from vox_picta.pipeline import Performance
from vox_picta.render import render_image
from vox_picta.style import Style


def perform(pcm, chunks=1, debug=False, style=Style()):
    session = Performance(22050, debug, style)
    for block in np.array_split(pcm, chunks):
        session.push(block)
    return session.finish()


def png(strokes):
    out = BytesIO()
    render_image(strokes).save(out, 'PNG')
    return out.getvalue()


def test_streaming_commands_and_image_agree_with_offline():
    pcm = np.concatenate([separated(.15, seconds=.48), np.zeros(15000), voice(1, rough=.63, level=.4)])
    session = Performance(22050)
    session.push(pcm)
    assert session.gestures and len(session.gestures) < 4
    f, a = session.finish()
    g, b = perform(pcm, 587, True)
    np.testing.assert_array_equal(f.f0_hz, g.f0_hz)
    data = json.loads(trace(g,b,session.timings,session.style))
    assert len(a.strokes) == data['meta']['events'] == 4
    assert data['strokes'] == list(map(command,a.strokes)) == list(map(command,map_strokes(f)))
    for s in a.strokes:
        np.testing.assert_array_equal(f.time_s[s.event.region], s.time)
        assert s.start == s.time[0] and s.end > s.time[-1]
    assert png(a.strokes) == png(b.strokes)


def test_small_noise_and_selectivity():
    rng = np.random.default_rng(72)
    pcm = voice(2, vibrato(5,40), level=.13)
    noise = rng.normal(0, 1, len(pcm))
    for sample in [noise*.1, np.convolve(noise, np.ones(64)/512, 'same'), np.zeros_like(pcm)]:
        assert not perform(sample)[1].strokes
    a, = perform(pcm)[1].strokes
    b, = perform(pcm+noise*.000001)[1].strokes
    np.testing.assert_allclose(a.xy, b.xy, atol=.2)
    np.testing.assert_allclose(a.pigment,b.pigment,atol=.5)
    assert len(perform(pcm+noise*.025)[1].strokes) == 1
    assert len(perform(voice(level=.004))[1].strokes) == 1


def test_time_varying_vibrato_and_fall():
    def pitch(t):
        return 190 * 2**((.02+.016*t)*np.sin(2*np.pi*(4*t+.5*t*t)))
    s, = perform(voice(4,pitch,lambda t: .32-.055*t))[1].strokes
    early, late = s.displacement[30:116], s.displacement[-116:-30]
    assert early.std() < late.std()
    def crossings(a):
        return np.count_nonzero(np.diff(np.signbit(a)))
    assert crossings(early) < crossings(late)
    assert s.width[65] > s.width[-65]
    frequency = lambda t: 220 - 75*np.maximum(0, 1-5*np.minimum(t, 3-t))
    gesture, = perform(voice(3,frequency))[1].strokes
    assert gesture.xy[0, 1] > gesture.xy[50, 1]
    assert gesture.xy[-1, 1] > gesture.xy[-50, 1]


@pytest.mark.parametrize('palette', ['iwa','hue','mineral'])
def test_pitch_and_color_follow_real_time_in_both_directions(palette):
    style = Style(palette=palette, layout='current')
    out = []
    for direction in (1,-1):
        pcm = voice(3, lambda t: 220*2**((t-1.5)*direction*.55))
        s, = perform(pcm, style=style)[1].strokes
        assert direction * (s.xy[0,1]-s.xy[-1,1]) > 100
        assert np.linalg.norm(np.diff(s.pigment[10:-10],axis=0),axis=1).max() < 8
        out.append(s.pigment[::direction])
    np.testing.assert_allclose(out[0][15:-15],out[1][15:-15],atol=5)


def test_no_pitch_step_spray_and_rough_shout():
    fast, = perform(voice(.18,lambda t:120+240*t/.18))[1].strokes
    assert not len(fast.drops)
    f, c = perform(voice(2, level=.43, rough=.68))
    shout, = c.strokes
    assert np.median(f.confidence) < .7 and len(shout.drops)>100
    xy = shout.xy[shout.drops[:,0].astype(int)]+shout.drops[:,1:3]
    assert ((xy>0)&(xy<(1600,900))).all()


def test_single_very_long_gesture_and_24_frame_edge():
    f = extract_browser_features(voice(.27))
    assert len(f.time_s)==24
    assert len(map_strokes(f)) == 1
    s, = perform(voice(65, 247), 123)[1].strokes
    assert len(s.xy) > 4096 and np.all((s.xy>0)&(s.xy<(1600,900)))
    assert png((s,)).startswith(b'\x89PNG')


@pytest.mark.parametrize("hz", [110, 220, 440])
def test_brief_clear_voice_at_displayed_duration(hz):
    _, comp = perform(voice(.1, hz), 7)
    assert len(comp.strokes) == 1
    assert comp.strokes[0].dot > .8


def test_render_only_releases_completed_features_without_changing_png():
    pcm = np.concatenate((separated(.3, seconds=.1), np.zeros(9000),
                          voice(1.2, vibrato(6, 75)), np.zeros(9000), voice(.38, rough=.5, level=.4)))
    job = Performance(22050, retain_features=False)
    for block in np.array_split(pcm, 117):
        job.push(block)
    assert job.analyzer.blocks is None
    assert job.offset > 0
    frames, result = job.finish()
    assert frames is None and not job.pending
    trace_job = Performance(22050, debug=True, retain_features=False)
    trace_job.push(pcm)
    frames, traced = trace_job.finish()
    assert frames.minimum is not None and frames.maximum is not None
    assert list(map(command, result.strokes)) == list(map(command, traced.strokes))
    assert png(result.strokes) == png(traced.strokes)


def test_brush_batch_and_paper_band_sizes_do_not_change_pixels(monkeypatch):
    import vox_picta.render as renderer
    pcm = np.concatenate((voice(1.2, vibrato(5, 50)), np.zeros(6000), voice(.3, rough=.62, level=.4)))
    _, comp = perform(pcm)
    expected = png(comp.strokes)
    monkeypatch.setattr(renderer, "PIXELS_PER_BATCH", 1733)
    monkeypatch.setattr(renderer, "PAPER_ROWS", 71)
    assert png(comp.strokes) == expected


def test_glazes_keep_a_dense_core_while_single_layers_get_lighter():
    # A lower layer budget simulates a longer score at the same resolution.
    from dataclasses import replace

    stroke, = perform(voice(.5, level=.36))[1].strokes
    x, y = stroke.xy[len(stroke.xy)//2].round().astype(int)

    def red(strokes, budget):
        image = render_image(strokes, Style(layer_budget=budget))
        return np.asarray(image)[y-5:y+6, x-5:x+6, 0].mean()

    # Blue pigment absorbs red. A thick short mark and many overlapping
    # translucent marks should both absorb more than a single thin layer.
    unit = stroke.area / (1600*900)
    single = red([stroke], unit)
    thin = red([stroke], unit/12)
    stacked = red([replace(stroke, id=i) for i in range(12)], unit)
    assert single < 110 and stacked < 110
    assert thin > max(single, stacked) + 50


def test_brightness_accents_leave_a_uniform_timbre_alone():
    from vox_picta.mapping import make_gestures
    from vox_picta.composition import compose

    notes = make_gestures(extract_browser_features(separated(seconds=.5)))
    notes[0].brightness = notes[1].brightness = notes[2].brightness
    for original, placed in zip(notes, compose(notes).strokes):
        np.testing.assert_array_equal(original.pigment, placed.pigment)
    notes[1].brightness += .7
    accented = compose(notes).strokes
    assert np.linalg.norm(accented[1].pigment[20]-notes[1].pigment[20]) > 100
    for i in (0, 2):
        np.testing.assert_array_equal(accented[i].pigment, notes[i].pigment)
