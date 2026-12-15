import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import soundfile as sf
from PIL import Image

from vox_picta.cli import main
from vox_picta.features import SAMPLE_RATE
from vox_picta.render import CANVAS_SIZE, PAPER_COLOR


def test_runs_to_png_deterministically_and_varies_with_input(tmp_path: Path) -> None:
    time_s = np.arange(SAMPLE_RATE // 2) / SAMPLE_RATE
    low = tmp_path / "low.wav"
    high = tmp_path / "high.flac"
    sf.write(low, 0.2 * np.sin(2 * np.pi * 220 * time_s), SAMPLE_RATE)
    sf.write(high, 0.2 * np.sin(2 * np.pi * 440 * time_s), SAMPLE_RATE)
    first = tmp_path / "out" / "first.png"
    repeat = tmp_path / "out" / "repeat.png"
    different = tmp_path / "out" / "different.png"

    assert main([str(low), str(first)]) == 0
    assert main([str(low), str(repeat)]) == 0
    assert main([str(high), str(different)]) == 0
    assert first.read_bytes() == repeat.read_bytes()
    with Image.open(first) as low_image, Image.open(different) as high_image:
        assert low_image.format == "PNG"
        assert low_image.size == CANVAS_SIZE
        assert low_image.tobytes() != high_image.tobytes()

    with pytest.raises(SystemExit, match="1"):
        main([str(high), str(first)])
    assert first.read_bytes() == repeat.read_bytes()


def test_silence_saves_blank_canvas(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    source = tmp_path / "silence.wav"
    destination = tmp_path / "blank.png"
    sf.write(source, np.zeros(SAMPLE_RATE), SAMPLE_RATE)

    assert main([str(source), str(destination)]) == 0
    assert "No voiced frames" in capsys.readouterr().err
    with Image.open(destination) as image:
        assert image.getpixel((0, 0)) == PAPER_COLOR
        assert image.getextrema() == tuple((channel, channel) for channel in PAPER_COLOR)


@pytest.mark.parametrize("exists", [False, True])
def test_bad_audio_returns_error_without_output(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], exists: bool,
) -> None:
    bad_audio = tmp_path / "bad.wav"
    destination = tmp_path / "out.png"
    if exists:
        bad_audio.write_text("this is not audio")

    with pytest.raises(SystemExit, match="1"):
        main([str(bad_audio), str(destination)])
    assert "Could not read audio" in capsys.readouterr().err
    assert not destination.exists()


def test_microphone_samples_use_the_same_pipeline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    device_rate = 16_000
    time_s = np.arange(device_rate) / device_rate
    samples = (0.2 * np.sin(2 * np.pi * 220 * time_s)).astype(np.float32)

    class InputStream:
        def __init__(self, *, samplerate, channels, dtype, latency):
            assert (samplerate, channels, dtype) == (device_rate, 1, "float32")
            self.cursor = 0

        def __enter__(self):
            return self

        def __exit__(self, *args):
            assert self.cursor == device_rate

        def read(self, frames):
            assert frames < device_rate
            self.cursor += frames
            return samples[self.cursor-frames:self.cursor, None], False

    fake_device = SimpleNamespace(
        query_devices=lambda *, kind: {"default_samplerate": device_rate},
        InputStream=InputStream,
        PortAudioError=RuntimeError,
    )
    monkeypatch.setitem(sys.modules, "sounddevice", fake_device)
    source = tmp_path / "same-audio.wav"
    sf.write(source, samples, device_rate, subtype="FLOAT")
    from_file = tmp_path / "from-file.png"
    from_mic = tmp_path / "from-mic.png"

    assert main([str(source), str(from_file)]) == 0
    assert main(["--record", "1", str(from_mic)]) == 0
    assert from_file.read_bytes() == from_mic.read_bytes()


def test_recording_without_optional_dependency_fails_cleanly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setitem(sys.modules, "sounddevice", None)
    destination = tmp_path / "recorded.png"

    with pytest.raises(SystemExit, match="1"):
        main(["--record", "1", str(destination)])
    assert "requires python-sounddevice" in capsys.readouterr().err
    assert not destination.exists()
