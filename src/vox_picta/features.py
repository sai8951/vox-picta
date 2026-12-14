"""Measure F0, RMS and spectral centroid on a shared frame grid."""

import librosa
import numpy as np

from .audio import Audio, mono_samples
from .measurements import (
    F0_MAX_HZ, F0_MIN_HZ, FRAME_LENGTH, HOP_LENGTH, SAMPLE_RATE, SILENCE_RMS, AcousticFeatures,
)


def extract_features(audio: Audio) -> AcousticFeatures:
    samples = mono_samples(audio, SAMPLE_RATE)
    # Center each window on its timestamp, including for clips shorter than one window.
    padded = np.pad(samples, FRAME_LENGTH // 2)
    frame_count = (samples.size - 1) // HOP_LENGTH + 1
    rms = librosa.feature.rms(
        y=padded, frame_length=FRAME_LENGTH, hop_length=HOP_LENGTH, center=False,
        dtype=np.float64,
    )[0, :frame_count]
    magnitude = np.abs(librosa.stft(
        padded, n_fft=FRAME_LENGTH, hop_length=HOP_LENGTH, center=False,
    ))[:, :frame_count]
    centroid = librosa.feature.spectral_centroid(S=magnitude, sr=SAMPLE_RATE)[0]
    centroid[~np.any(magnitude, axis=0)] = np.nan

    audible = rms >= SILENCE_RMS
    f0 = np.full(frame_count, np.nan)
    if audible.any():
        estimates, voiced, _ = librosa.pyin(
            padded, sr=SAMPLE_RATE, fmin=F0_MIN_HZ, fmax=F0_MAX_HZ,
            frame_length=FRAME_LENGTH, hop_length=HOP_LENGTH, center=False, fill_na=np.nan,
        )
        f0 = np.where(audible & voiced[:frame_count], estimates[:frame_count], np.nan)

    return AcousticFeatures(
        duration_s=samples.size / SAMPLE_RATE,
        time_s=np.arange(frame_count) * (HOP_LENGTH / SAMPLE_RATE),
        f0_hz=f0,
        rms=rms,
        spectral_centroid_hz=centroid,
    )
