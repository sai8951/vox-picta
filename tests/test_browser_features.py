import numpy as np
import pytest

from vox_picta.browser_features import extract_browser_features
from vox_picta.measurements import HOP_LENGTH, SAMPLE_RATE


def test_browser_features_measure_tone_and_keep_pause_and_noise_unvoiced() -> None:
    t = np.arange(SAMPLE_RATE // 2) / SAMPLE_RATE
    tone = 0.2 * np.sin(2 * np.pi * 247 * t)
    noise = np.random.default_rng(73).normal(0, 0.05, t.size)
    audio = np.concatenate((tone, np.zeros_like(tone), noise)).astype(np.float32)
    features = extract_browser_features(audio)
    note = (features.time_s > 0.10) & (features.time_s < 0.40)
    pause = (features.time_s > 0.60) & (features.time_s < 0.90)
    unvoiced = features.time_s > 1.10

    np.testing.assert_allclose(features.f0_hz[note], 247, atol=1)
    np.testing.assert_allclose(features.rms[note], 0.2 / np.sqrt(2), rtol=0.02)
    np.testing.assert_allclose(features.spectral_centroid_hz[note], 247, atol=2)
    assert np.all(np.isnan(features.f0_hz[pause | unvoiced]))
    assert np.all(features.rms[pause] == 0)


def test_window_views_of_a_long_recording_fit_wasm32(monkeypatch: pytest.MonkeyPatch) -> None:
    sliding_windows = np.lib.stride_tricks.sliding_window_view

    def check_view(samples: np.ndarray, frame_length: int) -> np.ndarray:
        view = sliding_windows(samples, frame_length)
        assert view.nbytes <= np.iinfo(np.int32).max
        return view

    monkeypatch.setattr(np.lib.stride_tricks, "sliding_window_view", check_view)
    audio = np.zeros(30 * SAMPLE_RATE, dtype=np.float32)
    features = extract_browser_features(audio)

    assert len(features.time_s) == (len(audio) - 1) // HOP_LENGTH + 1
    assert np.all(np.isnan(features.f0_hz))
