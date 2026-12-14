"""Run the audio-to-PNG pipeline from the command line."""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from .audio import AudioError, load_audio, record_audio
from .features import extract_features
from .mapping import map_strokes
from .output import save_png
from .render import render_image


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render a vocal performance as a PNG.")
    parser.add_argument("input", type=Path, nargs="?", help="Audio or video file to analyze")
    parser.add_argument("output", type=Path, help="Path for the new PNG file")
    parser.add_argument("--record", type=int, metavar="SECONDS", help="Record the default microphone")
    args = parser.parse_args(argv)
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
            audio = load_audio(args.input)
        else:
            print(
                f"Opening the default microphone for {args.record} s of recording.",
                file=sys.stderr,
                flush=True,
            )
            audio = record_audio(args.record)
        features = extract_features(audio)
        strokes = map_strokes(features)
        save_png(render_image(strokes), args.output)
    except (AudioError, OSError) as error:
        parser.exit(1, f"vox-picta: {error}\n")
    except KeyboardInterrupt:
        parser.exit(130, "vox-picta: cancelled\n")

    if not strokes:
        print("No voiced frames detected. Saved a blank canvas.", file=sys.stderr)
    print(f"Saved {args.output}")
    return 0
