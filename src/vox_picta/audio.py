"""Native file and microphone sources. Yield bounded (rate, frames) blocks."""

import subprocess
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import soundfile as sf
from numpy.typing import NDArray

from sonivestigia.core import Resampler

MEDIA_CONTAINERS = frozenset({".3gp", ".avi", ".m4a", ".m4v", ".mkv", ".mov", ".mp4", ".ogv", ".webm"})


class AudioError(ValueError):
    """The input cannot supply valid audio samples."""


@dataclass(frozen=True)
class Audio:
    samples: NDArray[np.float32]
    sample_rate: int


def load_audio(path: Path) -> Audio:
    """Convenience adapter for callers requesting materialized short clips."""
    blocks = list(file_blocks(path))
    if not blocks:
        raise AudioError("Empty audio stream")
    return Audio(np.concatenate([samples for _, samples in blocks]), blocks[0][0])


def file_blocks(path: Path):
    if path.suffix.lower() not in MEDIA_CONTAINERS:
        yield from _read(path)
        return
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
            subprocess.run(command, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                           encoding="utf-8", errors="replace")
        except FileNotFoundError as error:
            raise AudioError("This media format requires FFmpeg on PATH.") from error
        except subprocess.CalledProcessError as error:
            details = error.stderr.strip()
            if "matches no streams" in details:
                raise AudioError(f"No audio track found in {path}") from error
            raise AudioError(f"Could not extract audio from {path}: {details}") from error
        yield from _read(decoded)


def _read(path):
    try:
        with sf.SoundFile(path) as source:
            for block in source.blocks(blocksize=16384, dtype="float32", always_2d=True):
                yield source.samplerate, block
    except (OSError, sf.LibsndfileError) as error:
        raise AudioError(f"Could not read audio from {path}: {error}") from error


def microphone_blocks(seconds: int | None):
    if seconds is not None and seconds <= 0:
        raise AudioError("Recording duration must be a positive number of seconds.")
    try:
        import sounddevice as sd
    except (ImportError, OSError) as error:
        raise AudioError("Microphone recording requires python-sounddevice and PortAudio.") from error
    try:
        rate = round(sd.query_devices(kind="input")["default_samplerate"])
        remaining = None if seconds is None else seconds*rate
        with sd.InputStream(samplerate=rate, channels=1, dtype="float32", latency="high") as mic:
            while remaining is None or remaining > 0:
                count = 4096 if remaining is None else min(4096, remaining)
                block, overflow = mic.read(count)
                if overflow:
                    raise AudioError("Recording had an audio buffer overflow.")
                yield rate, block
                if remaining is not None:
                    remaining -= count
    except (sd.PortAudioError, ValueError) as error:
        raise AudioError(f"Could not record from the default input: {error}") from error


def record_audio(seconds: int) -> Audio:
    """Compatibility for clients explicitly requesting a materialized clip."""
    blocks = list(microphone_blocks(seconds))
    return Audio(np.concatenate([block for _, block in blocks]), blocks[0][0])


def mono_samples(audio: Audio, sample_rate: int) -> NDArray[np.float32]:
    """Prepare an in-memory clip using the same clock as the streaming adapters."""
    data = audio.samples
    if not data.size or data.ndim not in (1, 2) or not np.isfinite(data).all():
        raise AudioError("Expected nonempty finite mono or frame-by-channel samples.")
    if data.ndim == 2:
        data = data.mean(axis=1, dtype=np.float64)
    if min(audio.sample_rate, sample_rate) <= 0:
        raise AudioError("Invalid sample rate")
    converter = Resampler(audio.sample_rate, sample_rate)
    blocks = [converter.push(data[i:i+8192].astype(np.float32)) for i in range(0, len(data), 8192)]
    blocks.append(converter.push(np.empty(0, np.float32), final=True))
    return np.concatenate(blocks)
