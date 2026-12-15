"""Standalone 2-stem worker for the separate, Spleeter-compatible interpreter."""

import os
import sys


def main():
    # Keep stdout exclusively for PCM, including when a dependency prints a warning.
    output = os.fdopen(os.dup(sys.stdout.fileno()), "wb")
    os.dup2(sys.stderr.fileno(), sys.stdout.fileno())
    import numpy as np
    import tensorflow as tf
    from spleeter.audio import STFTBackend
    from spleeter.separator import Separator

    tf.get_logger().setLevel("ERROR")
    # In 2.3.2 the TensorFlow STFT backend can prefetch a stale window via
    # its generator. Librosa feeds each window synchronously into the model.
    engine = Separator("spleeter:2stems", stft_backend=STFTBackend.LIBROSA, multiprocess=False)
    size = int(sys.argv[1])
    while True:
        raw = sys.stdin.buffer.read(size * 8)
        if not raw:
            return
        stereo = np.frombuffer(raw, dtype="<f4").reshape(size, 2)
        vocals = engine.separate(stereo)["vocals"]
        if vocals.shape != stereo.shape or not np.isfinite(vocals).all():
            raise ValueError("Invalid vocal signal")
        output.write(vocals.mean(axis=1).astype("<f4").tobytes())
        output.flush()


if __name__ == "__main__":
    main()
