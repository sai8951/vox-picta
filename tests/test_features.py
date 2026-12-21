from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

from vox_picta.audio import Audio, AudioError, load_audio
from sonivestigia.core import HOP_LENGTH, SAMPLE_RATE
from vox_picta.features import extract_features


def test_stereo_wav_has_aligned_features_and_missing_f0_in_pause(tmp_path: Path) -> None:
    source_rate = 44_100
    tone_time = np.arange(source_rate // 2) / source_rate
    tone = np.sin(2 * np.pi * 220 * tone_time)
    samples = np.concatenate((0.1 * tone, np.zeros_like(tone), 0.3 * tone))
    path = tmp_path / "phrase.wav"
    sf.write(path, np.column_stack((samples, samples)), source_rate)

    features = extract_features(load_audio(path))
    quiet_note = (features.time_s > 0.1) & (features.time_s < 0.4)
    pause = (features.time_s > 0.6) & (features.time_s < 0.9)
    loud_note = (features.time_s > 1.1) & (features.time_s < 1.4)

    assert features.duration_s == pytest.approx(1.5)
    assert features.time_s.shape == features.f0_hz.shape == features.rms.shape
    assert features.time_s.shape == features.spectral_centroid_hz.shape
    assert features.time_s[0] == 0
    assert features.time_s[-1] < features.duration_s
    np.testing.assert_allclose(np.diff(features.time_s), HOP_LENGTH / SAMPLE_RATE)
    np.testing.assert_allclose(features.f0_hz[quiet_note], 220, atol=3)
    np.testing.assert_allclose(features.spectral_centroid_hz[quiet_note], 220, atol=7)
    assert np.mean(features.rms[quiet_note]) == pytest.approx(0.1 / np.sqrt(2), rel=0.04)
    assert np.mean(features.rms[loud_note]) == pytest.approx(0.3 / np.sqrt(2), rel=0.04)
    assert np.all(np.isnan(features.f0_hz[pause]))
    assert np.all(features.rms[pause] == 0)


def test_audible_unvoiced_noise_has_no_f0() -> None:
    rng = np.random.default_rng(21)
    noise = rng.normal(0, 0.05, SAMPLE_RATE).astype(np.float32)
    features = extract_features(Audio(noise, SAMPLE_RATE))
    assert np.all(features.rms > 0.01)
    assert np.all(np.isnan(features.f0_hz))
    assert np.all(np.isfinite(features.spectral_centroid_hz))


@pytest.mark.parametrize("samples", [[], [0.25, np.nan]])
def test_invalid_audio_samples_are_rejected(samples: list[float]) -> None:
    with pytest.raises(AudioError):
        extract_features(Audio(np.array(samples, dtype=np.float32), SAMPLE_RATE))


def test_single_sample_silence_has_one_frame() -> None:
    features = extract_features(Audio(np.zeros(1, dtype=np.float32), SAMPLE_RATE))
    np.testing.assert_array_equal(features.time_s, [0])
    np.testing.assert_array_equal(features.rms, [0])
    assert np.isnan(features.f0_hz[0])
    assert np.isnan(features.spectral_centroid_hz[0])
