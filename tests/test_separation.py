"""Native-only source separation, without requiring a model for the test suite."""

import json
import sys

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


def test_split_must_be_explicit_and_preinstalled(monkeypatch, tmp_path):
    def unexpected(*args, **kwargs):
        pytest.fail("A missing local model must not start the separator")

    monkeypatch.setattr(separation.subprocess, "Popen", unexpected)
    monkeypatch.delenv("VOX_SPLEETER_PYTHON", raising=False)
    with pytest.raises(AudioError, match="VOX_SPLEETER_PYTHON"):
        list(separation.vocal_blocks([]))
    monkeypatch.setenv("VOX_SPLEETER_PYTHON", sys.executable)
    monkeypatch.setenv("VOX_SPLEETER_MODELS", str(tmp_path))
    with pytest.raises(AudioError, match="VOX_SPLEETER_MODELS"):
        list(separation.vocal_blocks([]))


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
