"""Acquire audio and prepare a mono signal for analysis."""

import subprocess
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

import librosa
import numpy as np
import soundfile as sf
from numpy.typing import NDArray

MEDIA_CONTAINERS = frozenset({".3gp", ".avi", ".m4a", ".m4v", ".mkv", ".mov", ".mp4", ".ogv", ".webm"})


class AudioError(ValueError):
    """The input cannot supply valid audio samples."""


@dataclass(frozen=True)
class Audio:
    samples: NDArray[np.float32]
    sample_rate: int


def load_audio(path: Path) -> Audio:
    """Load an audio file or decode the first audio track of a media container."""
    if path.suffix.lower() in MEDIA_CONTAINERS:
        return _load_container_audio(path)
    return _load_soundfile(path)


def _load_soundfile(path: Path) -> Audio:
    try:
        samples, sample_rate = sf.read(path, dtype="float32", always_2d=True)
    except (OSError, sf.LibsndfileError) as error:
        raise AudioError(f"Could not read audio from {path}: {error}") from error
    return Audio(samples, sample_rate)


def _load_container_audio(path: Path) -> Audio:
    if not path.is_file():
        raise AudioError(f"Media file not found: {path}")

    with TemporaryDirectory(prefix="vox-picta-") as directory:
        decoded = Path(directory) / "audio.wav"
        command = [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-xerror",
            "-protocol_whitelist", "file", "-i", str(path.absolute()),
            "-map", "0:a:0", "-vn", "-map_metadata", "-1", "-map_chapters", "-1",
            "-c:a", "pcm_f32le", "-rf64", "auto", str(decoded),
        ]
        try:
            subprocess.run(
                command, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                encoding="utf-8", errors="replace",
            )
        except FileNotFoundError as error:
            raise AudioError("This media format requires FFmpeg on PATH.") from error
        except subprocess.CalledProcessError as error:
            details = error.stderr.strip()
            if "matches no streams" in details:
                raise AudioError(f"No audio track found in {path}") from error
            raise AudioError(f"Could not extract audio from {path}: {details}") from error
        return _load_soundfile(decoded)


def record_audio(seconds: int) -> Audio:
    """Capture mono audio from the default input device at its native rate."""
    if seconds <= 0:
        raise AudioError("Recording duration must be a positive number of seconds.")
    try:
        import sounddevice as sd
    except (ImportError, OSError) as error:
        raise AudioError("Microphone recording requires python-sounddevice and PortAudio.") from error

    try:
        device = sd.query_devices(kind="input")
        sample_rate = round(device["default_samplerate"])
        samples = sd.rec(seconds * sample_rate, samplerate=sample_rate, channels=1, dtype="float32")
        status = sd.wait(ignore_errors=False)
    except (sd.PortAudioError, ValueError) as error:
        raise AudioError(f"Could not record from the default input: {error}") from error
    if status:
        raise AudioError(f"Recording had an audio buffer error: {status}")
    return Audio(samples, sample_rate)


def mono_samples(audio: Audio, sample_rate: int) -> NDArray[np.float32]:
    """Accept mono samples or an array shaped (frames, channels)."""
    samples = audio.samples
    if samples.size == 0:
        raise AudioError("The audio is empty.")
    if samples.ndim not in (1, 2) or audio.sample_rate <= 0:
        raise AudioError("Expected mono or frame-by-channel audio with a positive sample rate.")
    if not np.all(np.isfinite(samples)):
        raise AudioError("The audio contains non-finite samples.")

    if samples.ndim == 2:
        samples = samples.mean(axis=1, dtype=np.float64).astype(np.float32)
    if audio.sample_rate != sample_rate:
        samples = librosa.resample(
            samples, orig_sr=audio.sample_rate, target_sr=sample_rate, res_type="soxr_hq"
        )
    if not np.all(np.isfinite(samples)):
        raise AudioError("Resampling produced non-finite audio samples.")
    return samples
