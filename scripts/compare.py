"""Produce local side-by-side studies and event statistics for the artist."""

import argparse
import json
from dataclasses import replace
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from vox_picta.audio import file_blocks
from vox_picta.composition import compose
from vox_picta.features import analyze_blocks
from vox_picta.mapping import make_gestures
from vox_picta.render import render_image
from vox_picta.style import DEFAULT, VOICE_LAYERS


def sheet(pairs, path):
    canvas = Image.new("RGB", (1240, 382*len(pairs)), "#fffdf8")
    draw = ImageDraw.Draw(canvas)
    for row, pair in enumerate(pairs):
        for column, (label, source) in enumerate(pair):
            x, y = column*620, row*382
            draw.text((x+12,y+8), label, fill="#34342f", font_size=16)
            with Image.open(source) as im:
                canvas.paste(im.resize((618,348),Image.Resampling.LANCZOS), (x, y+30))
    canvas.save(path)


def analyze(path):
    if path.suffix == ".npy":
        return analyze_blocks([(22050, np.load(path))])
    return analyze_blocks(file_blocks(path))


def gallery(folder, tracks):
    template = Path(__file__).with_name("study.html").read_text(encoding="utf-8")
    data = json.dumps(tracks, ensure_ascii=False).replace("<", r"\u003c")
    (folder / "index.html").write_text(template.replace("/*TRACKS*/", data), encoding="utf-8")


def study(features, folder, key, title):
    """Render a factorial comparison, keeping one analysis and one palette."""
    gestures = make_gestures(features)
    images = folder / "images"
    images.mkdir(exist_ok=True)
    for layout in ("sweep", "phrase", "field"):
        composition = compose(gestures, replace(DEFAULT, layout=layout))
        for layer in ("glaze", "impasto", "reserve"):
            style = replace(DEFAULT, layout=layout, layers=layer)
            render_image(composition.strokes, style).save(images / f"{key}-{layout}-{layer}.png")
    return dict(key=key, title=title, seconds=round(features.duration_s), count=len(gestures))


def techniques(features, folder, key, title):
    """Render both controls and voice-driven layers on identical field geometry."""
    images = folder / "images"
    images.mkdir(exist_ok=True)
    traces = {}
    for layer in ("impasto", "reserve", *VOICE_LAYERS):
        style = replace(DEFAULT, layout="field", layers=layer)
        comp = compose(make_gestures(features, style), style)
        render_image(comp.strokes, style).save(images / f"{key}-field-{layer}.png")
        if layer in VOICE_LAYERS:
            # Keep silent intervals aligned. Downsample only the gallery chart.
            loading = np.full(len(features.time_s), np.nan)
            for s in comp.strokes:
                loading[s.event.region] = s.technique
            blocks = np.array_split(loading, min(1024, len(loading)))
            traces[layer] = [round(float(np.nanmean(b))*100) if np.isfinite(b).any() else None
                             for b in blocks]
    return dict(key=key, title=title, seconds=round(features.duration_s),
                count=len(comp.strokes), traces=traces)


def compare(path, folder):
    features = analyze(path)
    items = {}
    for name, style in (("field", DEFAULT), ("sweep", replace(DEFAULT, layout="sweep")),
                        ("spiral", replace(DEFAULT, layout="spiral")),
                        ("current", replace(DEFAULT, layout="current")),
                        ("hue", replace(DEFAULT, palette="hue")),
                        ("mineral", replace(DEFAULT, palette="mineral")),
                        ("balanced", replace(DEFAULT, layers="balanced")),
                        ("recent", replace(DEFAULT, layers="recent"))):
        comp = compose(make_gestures(features, style), style)
        if name == "recent" and comp.coverage <= style.layer_budget:
            continue
        dest = folder / f"{path.stem}-{name}.png"
        render_image(comp.strokes, style).save(dest)
        items[name] = (f"{path.stem}  /  {name}", dest)
        if name == "field":
            print(path.stem, len(comp.strokes), "events,", sum(s.dot > .55 for s in comp.strokes),
                  "dot > .55,", sum(len(s.drops) for s in comp.strokes), "droplets", flush=True)
    pairs = [(items["field"], items["sweep"]), (items["field"], items["spiral"]), (items["field"], items["current"]),
             (("Iwa", items["field"][1]), items["hue"]), (("Iwa", items["field"][1]), items["mineral"]),
             (("Glaze", items["field"][1]), items["balanced"])]
    old = folder / "before" / (path.stem+".png")
    if old.exists():
        pairs.insert(0, (("Before", old), ("After", items["field"][1])))
    if "recent" in items:
        pairs.append((items["balanced"], items["recent"]))
    sheet(pairs, folder / f"{path.stem}-comparison.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("inputs", nargs="+", type=Path)
    parser.add_argument("--output", type=Path, default=Path("studio"))
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--techniques", action="store_true", help="Compare voice quality with both controls")
    modes.add_argument("--study", action="store_true", help="Compare three layouts and three layering methods offline")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    if args.study or args.techniques:
        render_study = techniques if args.techniques else study
        tracks = [render_study(analyze(path), args.output, f"track{i}", path.stem)
                  for i, path in enumerate(args.inputs)]
        gallery(args.output, tracks)
    else:
        for source in args.inputs:
            compare(source, args.output)
