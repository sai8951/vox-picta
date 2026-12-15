"""Run the audio-to-PNG pipeline from the command line."""

import argparse
import sys
from time import perf_counter
from collections.abc import Sequence
from pathlib import Path

from .audio import AudioError, file_blocks, microphone_blocks
from .diagnostics import trace_parts
from .pipeline import Performance
from .style import VOICE_LAYERS, Style
from .output import save_png
from .render import render_image


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render a vocal performance as a PNG.")
    parser.add_argument("input", type=Path, nargs="?", help="Audio or video file to analyze")
    parser.add_argument("output", type=Path, help="Path for the new PNG file")
    parser.add_argument("--record", type=int, metavar="SECONDS", help="Record the default microphone")
    parser.add_argument("--split", action="store_true",
                        help="Separate vocals with local Spleeter 2stems before analysis (experimental)")
    parser.add_argument("--debug-json", type=Path)
    parser.add_argument("--layout", choices=("sweep", "phrase", "field", "spiral", "current"), default=Style.layout)
    parser.add_argument("--palette", choices=("iwa", "hue", "mineral"), default=Style.palette)
    parser.add_argument("--layers", choices=("glaze", "impasto", "reserve", *VOICE_LAYERS, "balanced", "recent"))
    study = parser.add_mutually_exclusive_group()
    study.add_argument("--whisper", action="store_const", const="cool", dest="whisper",
                       help="Breathy singing and unpitched white with a cool wash (defaults to timbre)")
    study.add_argument("--whisper-mode", choices=("cool", "pure", "pitch"), dest="whisper",
                       help="Compare cool wash, pure white, and pitched singing only")
    args = parser.parse_args(argv)
    layers = args.layers or ("timbre" if args.whisper else Style.layers)
    style = Style(layout=args.layout, palette=args.palette, layers=layers,
                  whisper=args.whisper)
    if args.debug_json and (args.debug_json.exists() or args.debug_json.suffix.lower() != ".json"):
        parser.error("--debug-json requires a new .json file")
    if (args.input is None) == (args.record is None):
        parser.error("provide an audio or video file, or use --record SECONDS")
    if args.record is not None and args.record <= 0:
        parser.error("--record requires a positive number of seconds")
    if args.output.suffix.lower() != ".png":
        parser.error("the output path must end in .png")
    if args.output.exists() or args.output.is_symlink():
        parser.exit(1, f"vox-picta: output already exists: {args.output}\n")

    try:
        if args.record is None:
            blocks = file_blocks(args.input)
        else:
            print(
                f"Opening the default microphone for {args.record} s of recording.",
                file=sys.stderr,
                flush=True,
            )
            blocks = microphone_blocks(args.record)
        if args.split:
            from .separation import vocal_blocks
            blocks = vocal_blocks(blocks, microphone=args.record is not None)
        session = None
        for rate, block in blocks:
            if session is None:
                session = Performance(rate, bool(args.debug_json), style, retain_features=False)
            session.push(block.mean(axis=1, dtype="float64"))
        if session is None:
            raise AudioError("The audio is empty.")
        features, composition = session.finish()
        strokes = composition.strokes
        start = perf_counter()
        save_png(render_image(strokes, style), args.output)
        session.timings["render_png"] = perf_counter()-start
        if args.debug_json:
            with args.debug_json.open("x") as output:
                output.writelines(trace_parts(features, composition, session.timings, style,
                                              separation="spleeter:2stems" if args.split else None))
    except (ValueError, OSError) as error:
        parser.exit(1, f"vox-picta: {error}\n")
    except KeyboardInterrupt:
        parser.exit(130, "vox-picta: cancelled\n")

    if not strokes:
        print("No voiced frames detected. Saved a blank canvas.", file=sys.stderr)
    print(f"Saved {args.output}")
    return 0
