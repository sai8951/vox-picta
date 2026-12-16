"""Native-only source separation, without requiring a model for the test suite."""

import json
import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import MagicMock

import numpy as np
import pytest
import soundfile as sf

from synthesis import voice
from vox_picta import cli, separation
from vox_picta.audio import AudioError


@pytest.mark.parametrize("vocals", ["true", "false"])
@pytest.mark.parametrize("wash", ["true", "false"])
def test_split_yaml_options(tmp_path, vocals, wash):
    config = tmp_path / "cli.yaml"
    paths = "input: mix.wav\noutput: painting.png\n"
    config.write_text(paths + f"split:\n  vocal_split: {vocals}\n  underpaint: {wash}\n")
    args = cli._config_args(config)
    assert ("--split" in args) == (vocals == "true")
    assert ("--split-underpaint" in args) == (wash == "true")


@pytest.mark.parametrize("setting", ["vocal_split: 1", "underpaint: 'false'", "underpant: true"])
def test_invalid_split_settings(tmp_path, setting):
    config = tmp_path / "cli.yaml"
    config.write_text(f"input: mix.wav\noutput: painting.png\nsplit:\n  {setting}\n")
    with pytest.raises(ValueError, match=r"split\."):
        cli._config_args(config)


@pytest.mark.parametrize("length", [1, 31, 32, 33, 56, 57, 241])
def test_split_clock_and_overlap(monkeypatch, length):
    monkeypatch.setattr(separation, "WINDOW", 32)
    monkeypatch.setattr(separation, "OVERLAP", 8)
    pcm = np.random.default_rng(9).normal(size=(length, 2)).astype("f")

    def channel(window):
        return window[:, 1].copy()

    one = np.concatenate(list(separation._windows([pcm], channel)))
    many = np.concatenate(list(separation._windows(np.array_split(pcm, 11), channel)))
    np.testing.assert_array_equal(one, many)
    np.testing.assert_allclose(one, pcm[:, 1], atol=1e-6)


def test_split_resampling_and_mic_capture():
    pcm = voice(.5, rate=48000)[:, None]
    raw = np.concatenate(list(separation._stereo([(48000, pcm)])))
    blocks = ((48000, part) for part in np.array_split(pcm, 37))
    replayed = np.concatenate(list(separation._stereo(separation._capture(blocks))))
    assert raw.shape == (22050, 2)
    np.testing.assert_array_equal(raw, replayed)
    np.testing.assert_array_equal(raw[:, 0], raw[:, 1])


def unexpected(*args, **kwargs):
    pytest.fail("Unexpected Spleeter lookup or launch")


def test_worker_defaults(monkeypatch, tmp_path):
    monkeypatch.delenv("VOX_SPLEETER_PYTHON", raising=False)
    monkeypatch.delenv("VOX_SPLEETER_MODELS", raising=False)
    monkeypatch.setenv("CONDA_EXE", "custom-conda")
    prefix = tmp_path / "worker env"
    python = prefix / ("python.exe" if os.name == "nt" else "bin/python")
    python.parent.mkdir(parents=True)
    python.touch(mode=0o755)

    def probe(command, **kwargs):
        assert command[:4] == ["custom-conda", "run", "-n", "vox-spleeter"]
        assert kwargs["env"]["CONDA_OFFLINE"] == "true"
        assert kwargs["check"]
        return subprocess.CompletedProcess(command, 0, stdout=f"{prefix}\n")

    monkeypatch.setattr(subprocess, "run", probe)
    assert separation._worker_python() == str(python)
    monkeypatch.chdir(prefix)
    assert separation.DEFAULT_MODELS == Path(separation.__file__).resolve().parents[2] / "pretrained_models"
    models = tmp_path / "pretrained_models"
    monkeypatch.setattr(separation, "DEFAULT_MODELS", models)
    (models / "2stems").mkdir(parents=True)
    for name in ("checkpoint", "model.index", "model.data-00000-of-00001"):
        (models / "2stems" / name).touch()
    assert separation._worker_models() == models
    monkeypatch.setenv("VOX_SPLEETER_MODELS", "missing")
    with pytest.raises(AudioError, match="missing.*checkpoint"):
        separation._worker_models()


@pytest.mark.parametrize("failure", [FileNotFoundError(), subprocess.CalledProcessError(1, "conda")])
def test_missing_conda_or_environment(monkeypatch, failure):
    monkeypatch.delenv("VOX_SPLEETER_PYTHON", raising=False)

    def fail(*args, **kwargs):
        raise failure

    monkeypatch.setattr(subprocess, "run", fail)
    with pytest.raises(AudioError, match="activate voxpicta|conda create -n vox-spleeter"):
        list(separation.vocal_blocks([]))


def test_overrides_skip_conda_and_require_local_files(monkeypatch, tmp_path):
    monkeypatch.setattr(subprocess, "run", unexpected)
    monkeypatch.setattr(subprocess, "Popen", unexpected)
    monkeypatch.setenv("VOX_SPLEETER_PYTHON", "python")
    with pytest.raises(AudioError, match="VOX_SPLEETER_PYTHON"):
        list(separation.vocal_blocks([]))
    monkeypatch.setenv("VOX_SPLEETER_PYTHON", sys.executable)
    monkeypatch.setenv("VOX_SPLEETER_MODELS", str(tmp_path))
    with pytest.raises(AudioError, match="model.index.*Install the model once"):
        list(separation.vocal_blocks([]))


@pytest.mark.parametrize("launch_error", [True, False])
def test_worker_failure_precedes_recording(monkeypatch, tmp_path, capsys, launch_error):
    monkeypatch.setenv("VOX_SPLEETER_PYTHON", sys.executable)
    monkeypatch.setattr(separation, "_worker_models", lambda: tmp_path)
    monkeypatch.setattr(separation, "_capture", unexpected)
    process = MagicMock()
    if launch_error:
        process.side_effect = PermissionError("Permission denied")
    else:
        process.return_value.stdout.read.return_value = b""
    monkeypatch.setattr(subprocess, "Popen", process)
    with pytest.raises(SystemExit) as error:
        cli.main(["--split", "--record", "1", str(tmp_path / "test.png")])
    assert error.value.code == 1
    message = capsys.readouterr().err
    assert "Could not start Spleeter" in message
    assert ("permissions" if launch_error else "Set up the separation worker") in message


@pytest.mark.parametrize("yaml", [False, True])
@pytest.mark.parametrize("flag,key", [("", ""), ("--split", "vocal_split"), ("--split-underpaint", "underpaint")])
def test_cli_worker_lookup(monkeypatch, tmp_path, capsys, yaml, flag, key):
    source = tmp_path / "mix.wav"
    output = tmp_path / "painting.png"
    sf.write(source, voice(.5), 22050)
    args = [str(source), str(output)]
    if yaml:
        config = tmp_path / "cli.yaml"
        config.write_text(f"mode: file\ninput: {source}\noutput: {output}\nsplit:\n"
                          f"  vocal_split: {key == 'vocal_split'}\n  underpaint: {key == 'underpaint'}\n")
        args = ["--config", str(config)]
    elif flag:
        args.insert(0, flag)

    def unavailable():
        raise AudioError("worker unavailable")

    monkeypatch.setattr(separation, "_worker_models", unexpected)
    monkeypatch.setattr(separation, "_worker_python", unavailable if flag else unexpected)
    if flag:
        with pytest.raises(SystemExit) as error:
            cli.main(args)
        assert error.value.code == 1
        assert "worker unavailable" in capsys.readouterr().err
        assert not output.exists()
    else:
        assert cli.main(args) == 0
        assert output.exists()


def test_only_split_audio_reaches_analysis(monkeypatch, tmp_path):
    path = tmp_path / "a song.wav"
    sf.write(path, voice(.5), 22050)
    calls = []

    def silence(blocks, *, microphone):
        calls.append(microphone)
        for rate, chunk in blocks:
            yield rate, np.zeros_like(chunk)

    monkeypatch.setattr(separation, "vocal_blocks", silence)
    monkeypatch.setattr(cli, "microphone_blocks", lambda seconds: [(22050, voice(.5)[:, None])])
    for name, args in [("plain", [path]), ("file", ["--split", path]), ("mic", ["--split", "--record", "1"])]:
        trace = tmp_path / (name + ".json")
        assert cli.main([*map(str, args), str(tmp_path/(name+".png")), "--debug-json", str(trace)]) == 0
        meta = json.loads(trace.read_text())["meta"]
        assert meta["events"] == (1 if name == "plain" else 0)
        assert meta.get("separation") == (None if name == "plain" else "spleeter:2stems")
    assert calls == [False, True]
