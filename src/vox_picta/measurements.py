"""Frame settings and acoustic measurements shared by both runtimes."""

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

SAMPLE_RATE = 22_050
FRAME_LENGTH = 2_048
HOP_LENGTH = 256
F0_MIN_HZ = 65.4064  # C2
F0_MAX_HZ = 2_093.005  # C7
SILENCE_RMS = 10 ** (-60 / 20)


@dataclass(frozen=True)
class AcousticFeatures:
    """Aligned, unnormalized values. Unavailable F0 and centroid values are NaN."""

    duration_s: float
    time_s: NDArray[np.float64]
    f0_hz: NDArray[np.float64]
    rms: NDArray[np.float64]
    spectral_centroid_hz: NDArray[np.float64]
