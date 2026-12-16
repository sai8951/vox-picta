import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import soundfile as sf
from PIL import Image

from vox_picta.cli import main
from vox_picta.config import load_config
from vox_picta.features import SAMPLE_RATE
from vox_picta.render import CANVAS_SIZE, PAPER_COLOR


def test_config_direct_script_matches_flags(tmp_path, monkeypatch):
    script = Path(__file__).resolve().parents[1] / "src/vox_picta/cli.py"
    monkeypatch.chdir(tmp_path)
    t = np.arange(SAMPLE_RATE // 2) / SAMPLE_RATE
    sf.write("歌.wav", .2*np.sin(2*np.pi*330*t), SAMPLE_RATE)
    config = Path("config/cli_config.yaml")
    config.parent.mkdir()
    config.write_text(
        "mode: file\nrecord: 10\ninput: 歌.wav\noutput: result.png\ndebug_json: logs/trace.json\n"
        "palette: mineral\nlayout: current\nlayers: impasto\nwhisper: pure\n",
        encoding="utf-8",
    )
    subprocess.run([sys.executable, str(script), "--config", str(config)], check=True)
    assert Path("logs/trace.json").is_file()
    assert main(["歌.wav", "flags.png", "--palette", "mineral", "--layout", "current",
                 "--layers", "impasto", "--whisper-mode", "pure"]) == 0
    assert Path("result.png").read_bytes() == Path("flags.png").read_bytes()


@pytest.mark.parametrize("setting", [
    "palette: unknown", "palete: iwa", "record: true", "record: 2",
    "split: 'false'", "split: false", "split: true", "split_underpaint: true",
    "layers: [", "output: false", "mode: invalid",
])
def test_invalid_config_is_a_usage_error(tmp_path, setting):
    config = tmp_path / "bad.yaml"
    config.write_text(f"input: song.wav\noutput: {tmp_path / 'out.png'}\n{setting}\n")
    with pytest.raises(SystemExit, match="2"):
        main(["--config", str(config)])


def test_nested_config(tmp_path):
    config = tmp_path / "nested.yaml"
    config.write_text("style:\n  palette: iwa\n")
    cfg = load_config(config)
    assert cfg.style.palette == "iwa"
    with pytest.raises(AttributeError):
        _ = cfg.style.missing


def test_png_and_trace_skip_collisions_together(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    sf.write("song.wav", np.zeros(SAMPLE_RATE), SAMPLE_RATE)
    config = Path("run.yaml")
    config.write_text("mode: file\ninput: song.wav\noutput: aaa.png\ndebug_json: true\n")
    Path("aaa.json").write_text("keep")
    Path("aaa_001.png").write_bytes(b"keep")
    for index in ("002", "003"):
        assert main(["--config", str(config)]) == 0
        assert Path(f"aaa_{index}.png").is_file()
        assert Path(f"aaa_{index}.json").stat().st_size > 0
    assert Path("aaa.json").read_text() == "keep"
    assert Path("aaa_001.png").read_bytes() == b"keep"
    assert not Path("aaa.png").exists()
    assert not Path("aaa_001.json").exists()
    assert main(["song.wav", "aaa.png", "--debug-json", "logs/trace.json"]) == 0
    assert main(["song.wav", "aaa.png", "--debug-json", "logs/trace.json"]) == 0
    assert Path("logs/trace_004.json").is_file()
    assert Path("aaa_004.png").is_file()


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

    assert main([str(high), str(first)]) == 0
    assert first.with_name("first_001.png").read_bytes() == different.read_bytes()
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
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys,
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
    assert "REC" not in capsys.readouterr().out
    assert main(["--record", "1", str(from_mic)]) == 0
    assert from_file.read_bytes() == from_mic.read_bytes()
    config = tmp_path / "mic.yaml"
    output = tmp_path / "new" / "takes" / "mic.png"
    config.write_text(f"mode: mic\ninput: unused.wav\nrecord: 1\ndebug_json: false\noutput: {output}\n")
    capsys.readouterr()
    for name in ("mic.png", "mic_001.png", "mic_002.png", "mic_003.png"):
        assert main(["--config", str(config)]) == 0
        assert capsys.readouterr().out.splitlines() == [
            "🔴 REC",
            "⏹️  REC STOP",
            "🎨 Rendering...",
            f"🎊 Successfully Saved {output.with_name(name)} 🥳🎉",
        ]
        assert output.with_name(name).read_bytes() == from_mic.read_bytes()


@pytest.mark.parametrize("duration", ["null", "30"])
def test_enter_finishes_recording_and_saves(tmp_path, monkeypatch, duration, capsys):
    import os
    pty = pytest.importorskip("pty")
    master, slave = pty.openpty()
    output = tmp_path / "live.png"
    config = tmp_path / "mic.yaml"
    config.write_text(f"mode: mic\nrecord: {duration}\noutput: {output}\n")

    def capture(seconds):
        assert seconds == (None if duration == "null" else 30)
        yield SAMPLE_RATE, np.zeros((4096, 1))
        os.write(master, b"\n")
        yield SAMPLE_RATE, np.zeros((4096, 1))
        pytest.fail("recording continued after Enter")

    with os.fdopen(master, "wb") as terminal, os.fdopen(slave) as stdin:
        monkeypatch.setattr(sys, "stdin", stdin)
        monkeypatch.setattr("vox_picta.cli.microphone_blocks", capture)
        assert main(["--config", str(config)]) == 0
        assert capsys.readouterr().out.splitlines() == [
            "🔴 REC", "⏹️  REC STOP", "🎨 Rendering...", f"🎊 Successfully Saved {output} 🥳🎉",
        ]
        assert output.is_file()


def test_recording_without_optional_dependency_fails_cleanly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setitem(sys.modules, "sounddevice", None)
    destination = tmp_path / "recorded.png"

    with pytest.raises(SystemExit, match="1"):
        main(["--record", "1", str(destination)])
    messages = capsys.readouterr()
    assert "requires python-sounddevice" in messages.err
    assert "REC" not in messages.out
    assert not destination.exists()


@pytest.mark.parametrize("operation, message", [
    ("render_image", "Rendering failed"),
    ("save_painting", "PNG save failed"),
])
def test_painting_failure(tmp_path, monkeypatch, capsys, operation, message):
    def fail(*args, **kwargs):
        raise RuntimeError("test error")

    source = tmp_path / "source.wav"
    sf.write(source, np.zeros(4096), SAMPLE_RATE)
    monkeypatch.setattr(f"vox_picta.cli.{operation}", fail)
    with pytest.raises(SystemExit) as exc:
        main([str(source), str(tmp_path / "test.png")])
    assert exc.value.code == 1
    messages = capsys.readouterr()
    assert messages.out.strip() == "🎨 Rendering..."
    assert messages.err.strip() == f"❌ {message} 😭: test error"


def test_trace_failure_keeps_saved_png(tmp_path, monkeypatch, capsys):
    def fail(*args, **kwargs):
        raise OSError("disk full")

    source = tmp_path / "source.wav"
    output = tmp_path / "painting.png"
    sf.write(source, np.zeros(4096), SAMPLE_RATE)
    monkeypatch.setattr("vox_picta.cli.trace_parts", fail)
    with pytest.raises(SystemExit) as exc:
        main([str(source), str(output), "--debug-json", str(tmp_path / "trace.json")])
    assert exc.value.code == 1
    messages = capsys.readouterr()
    assert messages.out.splitlines() == [
        "🎨 Rendering...", f"🎊 Successfully Saved {output} 🥳🎉",
    ]
    assert messages.err.strip() == "❌ JSON save failed 😭: disk full"
    with Image.open(output) as image:
        image.verify()
