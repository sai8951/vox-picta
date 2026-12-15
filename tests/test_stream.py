import numpy as np
import pytest

from synthesis import voice
from vox_picta.browser_features import Analyzer
from vox_picta.measurements import HOP_LENGTH, SAMPLE_RATE


@pytest.mark.parametrize("rate", [16000, SAMPLE_RATE, 44100, 48000])
def test_chunk_invariance(rate):
    pcm = voice(2.2, lambda t: 130 * 2**t, rate=rate)
    a, b = Analyzer(rate, True), Analyzer(rate, True)
    a.push(pcm)
    for block in np.array_split(pcm, 493):
        b.push(block)
        assert len(b.pending) < 36 * HOP_LENGTH
    assert len(b.blocks) > 2
    one, many = a.finish(), b.finish()
    for key, values in vars(one).items():
        np.testing.assert_array_equal(values, getattr(many, key))
    assert len(one.time_s) == (round(2.2*SAMPLE_RATE) + HOP_LENGTH-1)//HOP_LENGTH
    np.testing.assert_allclose(one.f0_hz[5:-5], 130*2**one.time_s[5:-5], rtol=.015)


def test_in_memory_mono_uses_identical_resampler():
    from vox_picta.audio import Audio, mono_samples
    from vox_picta.features import extract_features

    raw = voice(.9, rate=48000)
    audio = Audio(np.column_stack((raw, raw*.6)),48000)
    actual = extract_features(audio)
    mono = mono_samples(audio, SAMPLE_RATE)
    expected = extract_features(Audio(mono, SAMPLE_RATE))
    np.testing.assert_array_equal(actual.f0_hz, expected.f0_hz)
    np.testing.assert_array_equal(actual.rms, expected.rms)
