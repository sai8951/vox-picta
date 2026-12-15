"""Stream a repeatable synthetic performance without allocating the entire recording."""

import argparse
import json
import resource
from pathlib import Path
from time import perf_counter

import numpy as np

from vox_picta.pipeline import Performance
from vox_picta.render import render_image
from vox_picta.style import Style


def phrase(rate):
    t = np.arange(6*rate) / rate
    beat = t % .75
    frequency = 148 * 2**(np.array([0, 5, 9, 16, 14, 9, 12, 7])[(t/.75).astype(int)]/12)
    phase = (2*np.pi/rate)*np.cumsum(frequency*2**(.033*np.sin(t*34)))
    envelope = np.clip(np.minimum(beat, .615-beat)*19, 0, 1)*(.13+.08*np.sin(t*5))
    return (envelope*(np.sin(phase)+.35*np.sin(phase*3)+.18*np.sin(phase*5))).astype('f')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('seconds', type=int)
    parser.add_argument('--rate', type=int, default=48000)
    parser.add_argument('--output', type=Path, default=Path("studio"))
    parser.add_argument('--recent', action='store_true')
    parser.add_argument('--retain-features', action='store_true',
                        help='Keep the full feature grid for comparison with analysis clients.')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    style = Style(layers="recent" if args.recent else "balanced")
    analyzer = Performance(args.rate, style=style, retain_features=args.retain_features)
    signal = phrase(args.rate)
    start = perf_counter()
    for offset in range(0, args.seconds, 6):
        analyzer.push(signal[:(args.seconds-offset)*args.rate])
    stop = perf_counter()
    features, comp = analyzer.finish()
    layout = perf_counter()
    print('Rendering', len(comp.strokes), layout-start, flush=True)
    image = render_image(comp.strokes, style)
    name = args.output / f"{args.seconds}-{style.layers}"
    image.save(name.with_suffix(".png"))
    end = perf_counter()
    result = dict(seconds=args.seconds, rate=args.rate, events=len(comp.strokes), coverage=comp.coverage,
                  voiced_s=comp.voiced_s, extent=comp.occupancy, **analyzer.timings, render_png=end-layout,
                  after_stop=end-stop, features_bytes=features.nbytes if features is not None else 0,
                  commands_bytes=sum(s.nbytes for s in comp.strokes),
                  maxrss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    name.with_suffix('.json').write_text(json.dumps(result, indent=2))
    print(result)


if __name__ == '__main__':
    main()
