"""Frame settings and acoustic measurements shared by both runtimes."""

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

SAMPLE_RATE = 22_050
FRAME_LENGTH = 1_024
HOP_LENGTH = 256
F0_MIN_HZ = 65.4064  # C2
F0_MAX_HZ = 2_093.005  # C7
SILENCE_RMS = 10 ** (-60 / 20)


@dataclass(frozen=True)
class AcousticFeatures:
    """Aligned, unnormalized values. Unavailable F0 and centroid values are NaN."""

    duration_s: float
    time_s: NDArray[np.float64]
    f0_hz: NDArray
    rms: NDArray
    spectral_centroid_hz: NDArray
    confidence: NDArray | None = None
    flux: NDArray | None = None
    harmonic: NDArray | None = None
    voice_band: NDArray | None = None
    flatness: NDArray | None = None
    minimum: NDArray | None = None
    maximum: NDArray | None = None
    voiced: NDArray | None = None

    # Broad spectral-envelope peaks, only available in the whisper study.
    f1_hz: NDArray | None = None
    f2_hz: NDArray | None = None

    @property
    def nbytes(self) -> int:
        return sum(x.nbytes for x in vars(self).values() if isinstance(x, np.ndarray))
