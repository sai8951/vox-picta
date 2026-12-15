from dataclasses import replace

import numpy as np
import pytest

from synthesis import separated, vibrato, voice
from vox_picta.browser_features import extract_browser_features as extract
from vox_picta.events import clean_pitch, detect_events, separate_motion


@pytest.mark.parametrize("pitch", [110, 440, vibrato(4, 110), vibrato(8, 125),
                                    lambda t: 120*2**(.4*t), lambda t: 500*2**(-.45*t),
                                    lambda t: 180 + 200*np.minimum(t*4, 1)])
def test_one_sound(pitch):
    assert len(detect_events(extract(voice(5, pitch)))) == 1


def test_reattack_and_legato():
    assert len(detect_events(extract(separated(seconds=.095)))) == 3
    assert len(detect_events(extract(voice(2, level=lambda t: .2 - .195*np.exp(-((t-1)/.04)**2))))) == 2
    notes = detect_events(extract(voice(2, lambda t: np.where(t < .7, 220, np.where(t < 1.4, 247, 330)))))
    assert [n.linked for n in notes] == [False, True, True]


def test_dropout_and_octave():
    f = extract(voice())
    f.f0_hz[15:18] *= 2
    f.f0_hz[35:39] = np.nan
    assert len(detect_events(replace(f, voiced=None))) == 1
    assert np.max(np.abs(clean_pitch(f)[10:-10])) < .1


@pytest.mark.parametrize("speed", [4, 5.5, 8])
def test_motion(speed):
    f = extract(voice(3, vibrato(speed, 65)))
    base, wiggle = separate_motion(clean_pitch(f))
    mid = slice(35, -35)
    assert np.std(base[mid]) < .18
    assert np.std(wiggle[mid]) > .29
    assert np.corrcoef(wiggle[mid], np.sin(f.time_s[mid]*2*np.pi*speed))[0, 1] > .97
