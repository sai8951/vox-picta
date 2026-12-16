import numpy as np

from synthesis import voice, separated
from vox_picta.browser_features import extract_browser_features
from vox_picta.composition import compose
from vox_picta.mapping import make_gestures


def arrange(pcm):
    return compose(make_gestures(extract_browser_features(pcm)))


def test_iwa_accent_follows_the_note_across_different_registers():
    def accented_middle(hz):
        neighbor = voice(.5, hz)
        gap = np.zeros(4400)
        pcm = np.concatenate([neighbor, gap, voice(.5, 220), gap, neighbor])
        notes = make_gestures(extract_browser_features(pcm))
        # Keep brightness contrast constant while moving the surrounding notes.
        notes[0].brightness = notes[2].brightness = notes[1].brightness - .7
        middle = compose(notes).strokes[1]
        assert middle.accent > .9
        return middle.pigment

    np.testing.assert_array_equal(accented_middle(110), accented_middle(440))


def test_occupancy_and_spacing():
    small = arrange(separated(seconds=.1))
    with_pause = arrange(np.pad(separated(seconds=.1), (0, 220500)))
    assert .18 < small.occupancy < .28
    assert abs(small.occupancy - with_pause.occupancy) < .001
    larger = arrange(np.tile(separated(seconds=.4), 8))
    assert small.occupancy < larger.occupancy < .94
    def spacing(gap):
        a,b,c = arrange(separated(seconds=.1, gap=gap)).strokes
        return np.linalg.norm(a.xy.mean(0)-b.xy.mean(0))
    assert spacing(.35) > spacing(.1)


def test_connected_and_direction_preserved():
    phrase = arrange(voice(3, lambda t: 220*2**(np.floor(t)*.25)))
    a,b,c = phrase.strokes
    np.testing.assert_allclose(a.xy[-1], b.xy[0])
    np.testing.assert_allclose(b.xy[-1], c.xy[0])
    up, = arrange(voice(5, lambda t: 120*2**(t/3))).strokes
    assert up.xy[0,1] > up.xy[-1,1]
    assert np.all((up.xy > 0) & (up.xy < (1600,900)))


def test_sweeps_cross_the_center_and_keep_each_note_on_paper():
    # Repeating the same phrase should revisit the middle without tracing
    # the exact same path. Only the tips are allowed to leave the frame.
    pcm = np.tile(np.r_[voice(.62), np.zeros(4000)], 65)
    comp = arrange(pcm)
    assert len(comp.strokes) == 65
    paths = np.concatenate([s.xy for s in comp.strokes])
    assert np.any((paths < 0) | (paths >= (1600, 900)))
    assert np.any(np.linalg.norm(paths - (800, 450), axis=1) < 110)
    for s in comp.strokes:
        x, y = s.xy[len(s.xy)//2]
        assert 0 < x < 1600 and 0 < y < 900
    centers = np.array([s.xy.mean(0) for s in comp.strokes])
    central = centers[np.abs(centers[:, 0] - 800) < 160]
    assert np.ptp(central[:, 1]) > 140


def test_long_linked_phrases_stay_visible_at_edges():
    phrase = voice(4, lambda t: 220*2**(np.floor(2*t)*.095))
    score = arrange(np.tile(np.r_[phrase, np.zeros(6600)], 8))
    assert len(score.strokes) > 40
    for i, s in enumerate(score.strokes):
        assert np.all((s.xy[len(s.xy)//2] > 0) & (s.xy[len(s.xy)//2] < (1600, 900)))
        if s.event.linked:
            np.testing.assert_array_equal(score.strokes[i-1].xy[-1], s.xy[0])


def test_seeded_scatter_preserves_events_and_time():
    from vox_picta.style import Style

    gestures = make_gestures(extract_browser_features(separated(seconds=.1)))
    a = compose(gestures, Style(layout="sweep"))
    b = compose(gestures, Style(layout="sweep", scatter=0))
    repeat = compose(gestures, Style(layout="sweep"))
    assert len(a.strokes) == len(b.strokes) == 3
    for first, plain, same in zip(a.strokes, b.strokes, repeat.strokes):
        np.testing.assert_array_equal(first.xy, same.xy)
        assert not np.array_equal(first.xy, plain.xy)
        np.testing.assert_array_equal(first.time, plain.time)
        np.testing.assert_array_equal(first.pigment, plain.pigment)
