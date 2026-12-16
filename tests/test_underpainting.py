"""The accompaniment shares a clock with the voice, never its brush commands."""

import json
from types import SimpleNamespace

import numpy as np
import pytest

from synthesis import voice
from vox_picta import cli, separation
from vox_picta.render import _paper
from vox_picta.underpainting import GRID, PIGMENTS, RATE, WINDOW, Underpainting, _similar_hues


def test_pair_survives_window_boundaries(monkeypatch):
    monkeypatch.setattr(separation, "WINDOW", 32)
    monkeypatch.setattr(separation, "OVERLAP", 8)
    pcm = np.random.default_rng(2).normal(size=(91, 2)).astype("f")
    result = np.concatenate(list(separation._windows(np.array_split(pcm, 13), np.copy)))
    np.testing.assert_allclose(result, pcm, atol=1e-6)


def test_wash_follows_vocal_time_and_ignores_silence():
    stroke = SimpleNamespace(time=np.array([.2, 1.7]), xy=np.array([[300, 450], [1300, 450]]),
                             pigment=np.full((2, 3), 255.))
    base = np.asarray(_paper(np.random.default_rng(7)), dtype=float)
    silent = np.zeros(WINDOW, dtype="f")
    ground = Underpainting()
    ground.push(silent)
    assert ground.paper([stroke], 7) is None
    tone = voice(1.5, hz=550, sine=True, rate=RATE)
    for i, samples in enumerate((np.r_[tone, silent], np.r_[silent, tone])):
        ground = Underpainting()
        ground.push(samples)
        diff = base - np.asarray(ground.paper([stroke], 7))
        left, right = np.split(diff, 2, axis=1)
        assert (left.mean() > right.mean()) == (i == 0)
        assert diff.mean() > 0


def test_reserve_is_local_and_only_for_similar_hues():
    indigo, _, ochre = PIGMENTS
    ground = np.broadcast_to(indigo, (*GRID[::-1], 3))
    stroke = SimpleNamespace(xy=np.array([[400, 450], [800, 450], [1200, 450]]),
                             pigment=np.array([indigo, ochre, [255, 255, 255]]))
    mask = _similar_hues(ground, [stroke])
    assert mask[56, 50] > .4
    assert mask[56, 100] == mask[56, 150] == 0
    np.testing.assert_array_equal(mask, _similar_hues(ground, [stroke, stroke]))


def test_band_color_and_partial_window_are_chunk_independent():
    def paint(hz, n):
        ground = Underpainting()
        for chunk in np.array_split(voice(2, hz=hz, sine=True, rate=RATE), n):
            ground.push(chunk)
        return np.asarray(ground.paper([], 5))

    low = paint(100, 1)
    np.testing.assert_array_equal(low, paint(100, 31))
    high = paint(3200, 31)
    assert low[:, :, 0].mean() < high[:, :, 0].mean()
    assert low[:, :, 2].mean() > high[:, :, 2].mean()


@pytest.mark.parametrize("voiced", [True, False])
def test_cli_ground_keeps_vocal_trace(monkeypatch, tmp_path, voiced):
    def separate(blocks, *, microphone, accompaniment=None):
        assert not microphone
        if accompaniment is not None:
            accompaniment(voice(1, hz=130, rate=RATE))
        vocal = voice(1, rate=RATE) * voiced
        yield RATE, vocal[:, None]

    monkeypatch.setattr(separation, "vocal_blocks", separate)
    monkeypatch.chdir(tmp_path)
    assert cli.main(["--split", "mix.wav", "dry.png", "--debug-json", "dry.json"]) == 0
    config = tmp_path / "test.yaml"
    config.write_text("mode: file\ninput: mix.wav\noutput: wet.png\ndebug_json: true\n"
                      "split:\n  vocal_split: false\n  underpaint: true\n")
    assert cli.main(["--config", str(config)]) == 0
    dry, wet = [json.loads((tmp_path / f"{key}.json").read_text()) for key in ("dry", "wet")]
    assert wet["meta"]["split_underpaint"]
    assert wet["frames"] == dry["frames"]
    assert wet["strokes"] == dry["strokes"]
    assert bool(wet["strokes"]) == voiced
    assert (tmp_path / "wet.png").read_bytes() != (tmp_path / "dry.png").read_bytes()
