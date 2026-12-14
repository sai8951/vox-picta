"""Extract features with NumPy and YIN in the browser's Python runtime."""

from math import ceil, floor

import numpy as np
from numpy.typing import NDArray

from .measurements import (
    F0_MAX_HZ, F0_MIN_HZ, FRAME_LENGTH, HOP_LENGTH, SAMPLE_RATE, SILENCE_RMS, AcousticFeatures,
)

BATCH_SIZE = 96
YIN_THRESHOLD = 0.16
MIN_PERIOD = floor(SAMPLE_RATE / F0_MAX_HZ)
MAX_PERIOD = ceil(SAMPLE_RATE / F0_MIN_HZ)


def _yin(frames: NDArray[np.float64]) -> NDArray[np.float64]:
    # Use a fixed reference window and compute all lag correlations with an FFT.
    reference_length = FRAME_LENGTH - MAX_PERIOD - 1
    reference = np.fft.rfft(frames[:, :reference_length], n=FRAME_LENGTH)
    correlation = np.fft.irfft(np.fft.rfft(frames) * reference.conj())[:, :MAX_PERIOD + 2]
    energy = np.pad(np.cumsum(frames**2, axis=1), ((0, 0), (1, 0)))
    lags = np.arange(MAX_PERIOD + 2)
    shifted_energy = energy[:, reference_length + lags] - energy[:, lags]
    difference = np.maximum(energy[:, [reference_length]] + shifted_energy - 2 * correlation, 0)
    cumulative = np.cumsum(difference[:, 1:], axis=1)
    normalized = np.ones_like(difference)
    np.divide(difference[:, 1:] * lags[1:], cumulative, out=normalized[:, 1:],
              where=cumulative > np.finfo(float).eps)

    middle = normalized[:, MIN_PERIOD:MAX_PERIOD + 1]
    candidates = ((middle < YIN_THRESHOLD)
                  & (middle < normalized[:, MIN_PERIOD - 1:MAX_PERIOD])
                  & (middle <= normalized[:, MIN_PERIOD + 1:MAX_PERIOD + 2]))
    indices = np.flatnonzero(candidates.any(axis=1))
    period = candidates[indices].argmax(axis=1) + MIN_PERIOD
    previous = normalized[indices, period - 1]
    minimum = normalized[indices, period]
    following = normalized[indices, period + 1]
    correction = 0.5 * (previous - following) / (previous + following - 2 * minimum)
    pitch = SAMPLE_RATE / (period + correction)
    f0 = np.full(len(frames), np.nan)
    f0[indices] = np.where((pitch >= F0_MIN_HZ) & (pitch <= F0_MAX_HZ), pitch, np.nan)
    return f0


def extract_browser_features(samples: NDArray[np.float32]) -> AcousticFeatures:
    """Analyze a mono buffer already sampled at SAMPLE_RATE."""
    if samples.ndim != 1 or not samples.size or not np.isfinite(samples).all():
        raise ValueError("Expected a nonempty mono audio buffer with finite samples.")

    padded = np.pad(samples, FRAME_LENGTH // 2)
    frame_count = (samples.size - 1) // HOP_LENGTH + 1
    window = np.hanning(FRAME_LENGTH + 1)[:-1]
    frequencies = np.fft.rfftfreq(FRAME_LENGTH, 1 / SAMPLE_RATE)
    rms = np.empty(frame_count)
    centroid = np.full(frame_count, np.nan)
    f0 = np.full(frame_count, np.nan)

    for start in range(0, frame_count, BATCH_SIZE):
        stop = min(start + BATCH_SIZE, frame_count)
        batch = slice(start, stop)
        # Even a view of every sample-advanced window can exceed Wasm32's array size limit.
        chunk = padded[start * HOP_LENGTH:(stop - 1) * HOP_LENGTH + FRAME_LENGTH]
        windows = np.lib.stride_tricks.sliding_window_view(chunk, FRAME_LENGTH)
        block = windows[::HOP_LENGTH].astype(np.float64)
        rms[batch] = np.sqrt(np.mean(block**2, axis=1))
        spectrum = np.abs(np.fft.rfft(block * window))
        total = spectrum.sum(axis=1)
        np.divide((spectrum * frequencies).sum(axis=1), total, out=centroid[batch], where=total > 0)
        audible = rms[batch] >= SILENCE_RMS
        if audible.any():
            f0[start + np.flatnonzero(audible)] = _yin(block[audible])

    return AcousticFeatures(samples.size / SAMPLE_RATE, np.arange(frame_count) * HOP_LENGTH / SAMPLE_RATE,
                            f0, rms, centroid)
