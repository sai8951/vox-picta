import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

from vox_picta.cli import main


@pytest.fixture
def ffmpeg() -> str:
    executable = shutil.which("ffmpeg")
    if executable is None:
        pytest.skip("Video integration tests require FFmpeg on PATH")
    return executable


def test_video_frames_and_secondary_audio_do_not_change_the_png(tmp_path: Path, ffmpeg: str) -> None:
    rate = 32_000
    time_s = np.arange(rate // 2) / rate
    first_track = tmp_path / "first.wav"
    second_track = tmp_path / "second.wav"
    sf.write(first_track, 0.2 * np.sin(2 * np.pi * 220 * time_s), rate, subtype="PCM_16")
    sf.write(second_track, 0.2 * np.sin(2 * np.pi * 440 * time_s), rate, subtype="PCM_16")
    expected = tmp_path / "from-wav.png"
    assert main([str(first_track), str(expected)]) == 0

    cases = (("red", [], []), ("blue", ["-i", str(second_track)], ["-map", "2:a"]))
    for color, extra_input, extra_map in cases:
        video = tmp_path / f"{color} take.MOV"
        subprocess.run(
            [ffmpeg, "-v", "error", "-f", "lavfi", "-i", f"color={color}:s=32x32:r=8:d=0.5",
             "-i", str(first_track), *extra_input, "-map", "0:v", "-map", "1:a", *extra_map,
             "-c:v", "mpeg4", "-c:a", "pcm_s16le", "-f", "mov", str(video)],
            check=True,
        )

        result = tmp_path / f"from-{color}.png"
        assert main([str(video), str(result)]) == 0
        assert result.read_bytes() == expected.read_bytes()


def test_video_without_audio_returns_error_without_output(
    tmp_path: Path, ffmpeg: str, capsys: pytest.CaptureFixture[str],
) -> None:
    video = tmp_path / "silent.mp4"
    subprocess.run(
        [ffmpeg, "-v", "error", "-f", "lavfi", "-i", "color=black:s=32x32:r=8:d=0.5",
         "-c:v", "mpeg4", str(video)],
        check=True,
    )
    output = tmp_path / "silent.png"

    with pytest.raises(SystemExit, match="1"):
        main([str(video), str(output)])
    assert "No audio track" in capsys.readouterr().err
    assert not output.exists()


def test_video_without_ffmpeg_reports_the_missing_dependency(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
) -> None:
    video = tmp_path / "take.mp4"
    video.touch()
    output = tmp_path / "from-video.png"
    monkeypatch.setenv("PATH", str(tmp_path))

    with pytest.raises(SystemExit, match="1"):
        main([str(video), str(output)])
    assert "FFmpeg on PATH" in capsys.readouterr().err
    assert not output.exists()
