"""Optional offline vocal separation for native CLI inputs only."""

import os
import subprocess
from pathlib import Path
from tempfile import TemporaryFile

import numpy as np

from .audio import AudioError
from .resample import Resampler

RATE = 44100
# Keep the padded STFT inside one 512-frame inference, with shared context.
WINDOW = 480 * 1024
OVERLAP = 64 * 1024


def _stereo(blocks):
    """Convert on one continuous clock, preserving stereo until separation."""
    converters = None
    for rate, data in blocks:
        if converters is None:
            source_rate = rate
            converters = [Resampler(rate, RATE) for _ in range(2)]
        if rate != source_rate:
            raise AudioError("Input sample rate changed during separation")
        if data.shape[1] > 2:
            data = data.mean(axis=1, keepdims=True)
        yield np.column_stack([converters[0].push(data[:, 0]), converters[1].push(data[:, -1])])
    if converters:
        yield np.column_stack([c.push(np.empty(0, "f"), final=True) for c in converters])


def _capture(blocks):
    # Never stall the recording device on a model inference. Spool only when
    # explicitly requested for --record, and close the private file on exit.
    with TemporaryFile() as audio:
        for rate, data in blocks:
            audio.write(data.astype("f", copy=False).tobytes())
        audio.seek(0)
        while raw := audio.read(16384 * 4):
            yield rate, np.frombuffer(raw, dtype="f")[:, None]


def _windows(blocks, predict):
    """One output sample per input sample, independent of input chunking."""
    window = np.zeros((WINDOW, 2), dtype="<f4")
    fade = np.sin(np.linspace(0, np.pi/2, OVERLAP, dtype="f"))**2
    tail = None
    used = 0

    def separate():
        stems = predict(window)
        if tail is not None:
            weight = fade[:, None] if stems.ndim == 2 else fade
            stems[:OVERLAP] = tail * (1-weight) + stems[:OVERLAP] * weight
        return stems

    for block in blocks:
        while len(block):
            n = min(WINDOW-used, len(block))
            window[used:used+n] = block[:n]
            used += n
            block = block[n:]
            if used == WINDOW:
                stems = separate()
                yield stems[:-OVERLAP]
                tail = stems[-OVERLAP:].copy()
                window[:OVERLAP] = window[-OVERLAP:]
                used = OVERLAP
    if tail is not None and used == OVERLAP:
        yield tail
    elif used:
        window[used:] = 0
        yield separate()[:used]


def vocal_blocks(blocks, *, microphone=False, accompaniment=None):
    """Use local weights only. No shell, downloads, input paths or saved stems."""
    python = os.getenv("VOX_SPLEETER_PYTHON")
    if not python or not Path(python).is_absolute() or not Path(python).is_file():
        raise AudioError("Set VOX_SPLEETER_PYTHON to the absolute path of a Spleeter Python interpreter.")
    models = Path(os.getenv("VOX_SPLEETER_MODELS", "pretrained_models")).resolve()
    required = ("checkpoint", "model.index", "model.data-00000-of-00001")
    if not all((models / "2stems" / name).is_file() for name in required):
        raise AudioError("Set VOX_SPLEETER_MODELS to the directory containing the local 2stems model.")
    env = dict(os.environ, MODEL_PATH=str(models), TF_CPP_MIN_LOG_LEVEL="2",
               TF_NUM_INTRAOP_THREADS="4", TF_NUM_INTEROP_THREADS="1")
    command = [python, "-I", str(Path(__file__).with_name("_spleeter.py")), str(WINDOW)]
    channels = 1
    if accompaniment is not None:
        command.append("--accompaniment")
        channels = 2
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=env) as worker:
        def predict(stereo):
            worker.stdin.write(stereo.tobytes())
            worker.stdin.flush()
            size = WINDOW * channels * 4
            raw = worker.stdout.read(size)
            if len(raw) != size:
                raise AudioError("Spleeter did not return a complete window.")
            return np.frombuffer(raw, dtype="<f4").reshape(WINDOW, channels).copy()

        try:
            source = _capture(blocks) if microphone else blocks
            for stems in _windows(_stereo(source), predict):
                # Bound the downstream sinc resampler's interpolation workspace.
                for i in range(0, len(stems), 16384):
                    chunk = stems[i:i+16384]
                    if accompaniment is not None:
                        accompaniment(chunk[:, 1])
                    yield RATE, chunk[:, :1]
            worker.stdin.close()
            if worker.wait() != 0:
                raise AudioError("Spleeter exited unsuccessfully.")
        except BrokenPipeError as error:
            raise AudioError("Spleeter stopped. Check its environment and local weights.") from error
        finally:
            if worker.poll() is None:
                worker.terminate()
