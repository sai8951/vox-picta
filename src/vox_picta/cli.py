"""Run the audio-to-PNG pipeline from the command line."""

import argparse
import select
import sys
from time import perf_counter
from collections.abc import Sequence
from pathlib import Path

import yaml

if __name__ == "__main__" and not __package__:
    # Direct execution from a checkout, including before an editable install.
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    __package__ = "vox_picta"

from .audio import AudioError, file_blocks, microphone_blocks
from .config import load_config
from .diagnostics import trace_parts
from .pipeline import Performance
from .style import VOICE_LAYERS, Style
from .output import save_painting
from .render import render_image


def _config_args(path: Path) -> list[str]:
    """Use the same argparse choices and defaults for YAML and command-line runs."""
    cfg = load_config(path)
    split = cfg.pop("split", {})
    if not isinstance(split, dict):
        raise ValueError("split must be a mapping with vocal_split and underpaint settings")
    for key, value in split.items():
        if key not in ("vocal_split", "underpaint"):
            raise ValueError(f"unknown setting split.{key}")
        if not isinstance(value, bool):
            raise ValueError(f"split.{key} must be true or false")
    auto_trace = cfg.get("debug_json") is True
    if isinstance(cfg.get("debug_json"), bool):
        del cfg["debug_json"]
    options = ("layout", "palette", "layers", "debug_json", "whisper_mode")
    for key, value in cfg.items():
        if key in (*options, "input", "output"):
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise ValueError(f"{key} must be a non-empty string")
        elif key == "mode":
            if value not in ("mic", "file"):
                raise ValueError("mode must be mic or file")
        elif key == "record":
            if value is not None and type(value) is not int:
                raise ValueError("record must be an integer number of seconds")
        elif key == "whisper":
            if value is not None and not isinstance(value, (bool, str)):
                raise ValueError("whisper must be true, false or a whisper mode")
        else:
            raise ValueError(f"unknown setting {key!r}")

    if not cfg.get("output"):
        raise ValueError("output is required")
    if auto_trace:
        cfg["debug_json"] = str(Path(cfg.output).with_suffix(".json"))
    args = [f"--{key.replace('_', '-')}={cfg[key]}" for key in options if cfg.get(key) is not None]
    mode = cfg.get("mode")
    if mode == "mic":
        args.append("--until-enter" if cfg.get("record") is None else f"--record={cfg.record}")
    elif mode is None and cfg.get("record") is not None:
        args.append(f"--record={cfg.record}")
    if split.get("vocal_split"):
        args.append("--split")
    if split.get("underpaint"):
        args.append("--split-underpaint")
    if cfg.get("whisper") is True:
        args.append("--whisper")
    elif isinstance(cfg.get("whisper"), str):
        args.append(f"--whisper-mode={cfg.whisper}")
    args.append("--")
    if mode != "mic" and cfg.get("input"):
        args.append(cfg.input)
    args.append(cfg.output)
    return args


def _record(seconds: int | None):
    interactive = sys.stdin is not None and sys.stdin.isatty()
    if seconds is None and not interactive:
        raise AudioError("Recording without a time limit requires a terminal. Set record to a duration in seconds.")
    started = False
    for block in microphone_blocks(seconds):
        if not started:
            started = True
            if interactive:
                limit = f" (up to {seconds} s)" if seconds is not None else ""
                print(f"Press Enter to finish and save{limit}.", file=sys.stderr, flush=True)
            print("🔴 REC", flush=True)
        yield block
        # A terminal in line mode becomes readable when Enter is pressed.
        if interactive and select.select([sys.stdin], [], [], 0)[0]:
            sys.stdin.readline()
            break
    if started:
        print("⏹️  REC STOP", flush=True)


def main(argv: Sequence[str] | None = None) -> int:
    config = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    config.add_argument("--config", type=Path, help="Read all arguments from a YAML file")
    parser = argparse.ArgumentParser(description="Render a vocal performance as a PNG.",
                                     parents=[config], allow_abbrev=False)
    parser.add_argument("input", type=Path, nargs="?", help="Audio or video file to analyze")
    parser.add_argument("output", type=Path, help="Path for the new PNG file")
    mic = parser.add_mutually_exclusive_group()
    mic.add_argument("--record", type=int, metavar="SECONDS", help="Record the default microphone")
    mic.add_argument("--until-enter", action="store_true", help="Record until Enter is pressed")
    parser.add_argument("--split", action="store_true",
                        help="Separate vocals with local Spleeter 2stems before analysis (experimental)")
    parser.add_argument("--split-underpaint", action="store_true",
                        help="Separate vocals and paint the accompaniment underneath (experimental)")
    parser.add_argument("--debug-json", type=Path)
    parser.add_argument("--layout", choices=("sweep", "phrase", "field", "spiral", "current"), default=Style.layout)
    parser.add_argument("--palette", choices=("iwa", "hue", "mineral"), default=Style.palette)
    parser.add_argument("--layers", choices=("glaze", "impasto", "reserve", *VOICE_LAYERS, "balanced", "recent"))
    study = parser.add_mutually_exclusive_group()
    study.add_argument("--whisper", action="store_const", const="cool", dest="whisper",
                       help="Breathy singing and unpitched white with a cool wash (defaults to timbre)")
    study.add_argument("--whisper-mode", choices=("cool", "pure", "pitch"), dest="whisper",
                       help="Compare cool wash, pure white, and pitched singing only")
    source, remaining = config.parse_known_args(argv)
    if source.config is not None:
        if remaining:
            parser.error("use --config by itself or supply command-line arguments")
        try:
            argv = _config_args(source.config)
        except (OSError, ValueError, yaml.YAMLError) as error:
            parser.error(f"{source.config}: {error}")
    args = parser.parse_args(argv)
    layers = args.layers or ("timbre" if args.whisper else Style.layers)
    style = Style(layout=args.layout, palette=args.palette, layers=layers,
                  whisper=args.whisper)
    if args.debug_json and args.debug_json.suffix.lower() != ".json":
        parser.error("--debug-json requires a .json file")
    recording = args.until_enter or args.record is not None
    if (args.input is not None) == recording:
        parser.error("provide an audio or video file, --record SECONDS, or --until-enter")
    if args.record is not None and args.record <= 0:
        parser.error("--record requires a positive number of seconds")
    if args.output.suffix.lower() != ".png":
        parser.error("the output path must end in .png")

    failure = None
    try:
        # Detect invalid output directories before opening the microphone.
        args.output.parent.mkdir(parents=True, exist_ok=True)
        if args.debug_json:
            args.debug_json.parent.mkdir(parents=True, exist_ok=True)
        blocks = _record(args.record) if recording else file_blocks(args.input)
        ground = None
        separation = None
        if args.split_underpaint or args.split:
            from .separation import vocal_blocks
            separation = "spleeter:2stems"
            if args.split_underpaint:
                from .underpainting import Underpainting
                ground = Underpainting()
                blocks = vocal_blocks(blocks, microphone=recording, accompaniment=ground.push)
            else:
                blocks = vocal_blocks(blocks, microphone=recording)
        session = None
        for rate, block in blocks:
            if session is None:
                session = Performance(rate, bool(args.debug_json), style, retain_features=False)
            session.push(block.mean(axis=1, dtype="float64"))
        if session is None:
            raise AudioError("The audio is empty.")
        features, composition = session.finish()
        strokes = composition.strokes
        print("🎨 Rendering...", flush=True)
        start = perf_counter()
        failure = "❌ Rendering failed 😭"
        paper = ground.paper(strokes, style.seed) if ground is not None else None
        painting = render_image(strokes, style, paper=paper)
        failure = "❌ PNG save failed 😭"
        with save_painting(painting, args.output, args.debug_json) as (saved, output):
            session.timings["render_png"] = perf_counter()-start
            print(f"🎊 Successfully Saved {saved} 🥳🎉")
            if output:
                failure = "❌ JSON save failed 😭"
                output.writelines(trace_parts(features, composition, session.timings, style,
                                              separation=separation, underpaint=args.split_underpaint))
        if output:
            print(f"Saved {output.name}")
    except Exception as error:
        if failure is None and not isinstance(error, (ValueError, OSError)):
            raise
        parser.exit(1, f"{failure or 'vox-picta'}: {str(error) or type(error).__name__}\n")
    except KeyboardInterrupt:
        parser.exit(130, "vox-picta: cancelled\n")

    if not strokes:
        result = "the accompaniment wash" if paper is not None else "a blank canvas"
        print(f"No voiced frames detected. Saved {result}.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
