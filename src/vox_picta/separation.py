"""Optional offline vocal separation for native CLI inputs only."""

import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryFile

import numpy as np

from .audio import AudioError
from sonivestigia.core import Resampler

RATE = 44100
# Keep the padded STFT inside one 512-frame inference, with shared context.
WINDOW = 480 * 1024
OVERLAP = 64 * 1024

DEFAULT_MODELS = Path(__file__).resolve().parents[2] / "pretrained_models"
_SETUP = (
    "Create the worker environment with 'conda create -n vox-spleeter "
    "--override-channels -c conda-forge python=3.8.20 pip', then run the pip install "
    "command in TECHNICAL.md under 'Set up the separation worker'."
)


def _worker_python():
    python = os.getenv("VOX_SPLEETER_PYTHON")
    if python is None:
        # Query the activated prefix with our known interpreter. A bare
        # 'python' can still resolve to a different environment earlier on PATH.
        try:
            result = subprocess.run(
                [os.getenv("CONDA_EXE") or "conda", "run", "-n", "vox-spleeter",
                 sys.executable, "-I", "-S", "-c", "import os; print(os.environ['CONDA_PREFIX'])"],
                env=dict(os.environ, CONDA_OFFLINE="true"), capture_output=True,
                text=True, check=True, timeout=30,
            )
        except FileNotFoundError as error:
            raise AudioError("Conda not found. Run 'conda activate voxpicta' in a Conda terminal or set "
                             "VOX_SPLEETER_PYTHON to an absolute interpreter path.") from error
        except (OSError, subprocess.SubprocessError) as error:
            raise AudioError(
                "Cannot locate 'vox-spleeter' through Conda. Run 'conda env list' to check.\n"
                f"If 'vox-spleeter' is missing, follow these steps. {_SETUP}"
            ) from error
        prefix = Path(result.stdout.strip())
        python = prefix / ("python.exe" if os.name == "nt" else "bin/python")
        if not prefix.is_absolute() or not python.is_file() or not os.access(python, os.X_OK):
            raise AudioError(f"No executable Python in Conda environment 'vox-spleeter' at {prefix}. {_SETUP}")
        return str(python)
    path = Path(python)
    if not path.is_absolute() or not path.is_file() or not os.access(path, os.X_OK):
        raise AudioError(f"Invalid Spleeter interpreter {python!r}. Set VOX_SPLEETER_PYTHON "
                         "to an absolute executable path or unset it to use 'vox-spleeter'.")
    return str(path)


def _worker_models():
    override = os.getenv("VOX_SPLEETER_MODELS")
    if override == "":
        raise AudioError("Unset VOX_SPLEETER_MODELS or set it to the parent directory of 2stems.")
    models = DEFAULT_MODELS if override is None else Path(override).resolve()
    required = ("checkpoint", "model.index", "model.data-00000-of-00001")
    missing = [name for name in required if not (models / "2stems" / name).is_file()]
    if missing:
        raise AudioError(
            f"Missing Spleeter files in {models / '2stems'}: {', '.join(missing)}. "
            "Follow 'Install the model once' in TECHNICAL.md or set VOX_SPLEETER_MODELS "
            "to the parent directory of an existing 2stems model."
        )
    return models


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
    try:
        python = _worker_python()
        models = _worker_models()
    except AudioError as error:
        raise AudioError(f"Could not start Spleeter.\n{error}") from error
    env = dict(os.environ, MODEL_PATH=str(models), TF_CPP_MIN_LOG_LEVEL="2",
               TF_NUM_INTRAOP_THREADS="4", TF_NUM_INTEROP_THREADS="1")
    command = [python, "-I", str(Path(__file__).with_name("_spleeter.py")), str(WINDOW)]
    channels = 1
    if accompaniment is not None:
        command.append("--accompaniment")
        channels = 2
    try:
        worker = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=env)
    except OSError as error:
        raise AudioError(
            f"Could not start Spleeter with {python}. {error}\n"
            "Check the executable and its permissions. If VOX_SPLEETER_PYTHON is set, "
            "correct it or unset it to use 'vox-spleeter'."
        ) from error
    with worker:
        def predict(stereo):
            worker.stdin.write(stereo.tobytes())
            worker.stdin.flush()
            size = WINDOW * channels * 4
            raw = worker.stdout.read(size)
            if len(raw) != size:
                raise AudioError("Spleeter did not return a complete window.")
            return np.frombuffer(raw, dtype="<f4").reshape(WINDOW, channels).copy()

        try:
            # Confirm dependencies imported before consuming a live recording.
            if worker.stdout.read(1) != b"1":
                hint = (
                    "Run 'unset VOX_SPLEETER_PYTHON' to use the 'vox-spleeter' environment.\n"
                    if "VOX_SPLEETER_PYTHON" in os.environ else ""
                )
                raise AudioError(
                    f"Could not start Spleeter with {python}.\n"
                    f"{hint}Check the worker's Python and package versions.\n"
                    "Follow 'Set up the separation worker' in TECHNICAL.md to repair the "
                    "worker environment. Keep 'voxpicta' active when running the CLI."
                )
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
