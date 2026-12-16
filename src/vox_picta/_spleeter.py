"""Standalone 2-stem worker for the separate, Spleeter-compatible interpreter."""

import os
import sys


def main():
    # Reserve stdout for the ready byte and PCM, even if imports print warnings.
    output = os.fdopen(os.dup(sys.stdout.fileno()), "wb")
    os.dup2(sys.stderr.fileno(), sys.stdout.fileno())
    try:
        import numpy as np
        import tensorflow as tf
        from spleeter.audio import STFTBackend
        from spleeter.separator import Separator

        tf.get_logger().setLevel("ERROR")
        # In 2.3.2 the TensorFlow STFT backend can prefetch a stale window via
        # its generator. Librosa feeds each window synchronously into the model.
        engine = Separator("spleeter:2stems", stft_backend=STFTBackend.LIBROSA, multiprocess=False)
    except Exception as error:
        sys.exit(f"Spleeter initialization failed ({type(error).__name__}): {error}")
    size = int(sys.argv[1])
    stems = ("vocals", "accompaniment") if "--accompaniment" in sys.argv else ("vocals",)
    output.write(b"1")
    output.flush()
    while True:
        raw = sys.stdin.buffer.read(size * 8)
        if not raw:
            return
        stereo = np.frombuffer(raw, dtype="<f4").reshape(size, 2)
        prediction = engine.separate(stereo)
        channels = []
        for name in stems:
            signal = prediction[name]
            if signal.shape != stereo.shape or not np.isfinite(signal).all():
                raise ValueError("Invalid " + name + " signal")
            channels.append(signal.mean(axis=1))
        output.write(np.column_stack(channels).astype("<f4", copy=False).tobytes())
        output.flush()


if __name__ == "__main__":
    main()
