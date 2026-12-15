"""One session per performance. Finalize closed phrases while capture continues."""

from dataclasses import replace
from time import perf_counter

import numpy as np

from .browser_features import Analyzer, measurements
from .composition import compose
from .events import HOP, WHISPER_GAP, whisper_candidates
from .mapping import make_gestures
from .measurements import SAMPLE_RATE
from .style import DEFAULT


class Performance:
    def __init__(self, rate, debug=False, style=DEFAULT, *, retain_features=True):
        self.style = style
        # Rendering needs only unresolved phrases. Analysis clients and traces
        # can still request the complete feature grid.
        self.analyzer = Analyzer(rate, debug, self._frames, retain_features=debug or retain_features,
                                 whisper=style.whisper is not None)
        self.timings = dict(analysis=0., gestures=0.)
        self.pending = []
        self.gestures = []
        self.offset = self.frames = self.last_voice = 0

    def push(self, pcm):
        start = perf_counter()
        self.analyzer.push(pcm)
        self.timings["analysis"] += perf_counter()-start

    def _frames(self, block):
        active = block[8].astype(bool)
        if self.style.paint_white:
            active |= whisper_candidates(block[1], block[6], block[7], block[9], block[10])
        voiced = np.flatnonzero(active) + self.frames
        # Allow the detector to examine both sides of a possible breath gap.
        # An upcoming attack also informs the preceding dot profile.
        if len(voiced):
            gaps = np.diff(voiced, prepend=self.last_voice-1)
            cuts = np.flatnonzero(gaps > (WHISPER_GAP if self.style.whisper is not None else 7))
            if len(cuts) and self.frames-self.offset >= 96:
                stop = int(voiced[cuts[-1]])
                n = stop-self.frames
                self.pending.append(block[:, :n])
                self.frames = stop
                self.last_voice = stop
                self._flush(stop*HOP, next_start=stop*HOP)
                block = block[:, n:]
            self.last_voice = int(voiced[-1])+1
        self.pending.append(block)
        self.frames += block.shape[1]
        if self.frames-self.last_voice >= 22:
            self._flush(self.frames*HOP)

    def _flush(self, end, next_start=None):
        if not self.pending:
            return
        start = perf_counter()
        if self.last_voice > self.offset:
            f = measurements(np.concatenate(self.pending, axis=1), self.offset, end,
                             whisper=self.style.whisper is not None)
            previous = self.gestures[-1].end if self.gestures else None
            for s in make_gestures(f, self.style, len(self.gestures), previous, next_start):
                s.event = replace(s.event, first=s.event.first+self.offset, stop=s.event.stop+self.offset)
                self.gestures.append(s)
        self.offset = self.frames
        self.pending.clear()
        self.timings["gestures"] += perf_counter()-start

    def finish(self):
        start = perf_counter()
        features = self.analyzer.finish()
        self._flush(self.analyzer.count / SAMPLE_RATE)
        self.timings["analysis"] += perf_counter()-start-self.timings["gestures"]
        start = perf_counter()
        result = compose(self.gestures, self.style)
        if features is not None and self.style.paint_white:
            # A rejected lag candidate inside a white mark is not a measured
            # pitch. Keep the raw periodicity confidence available for inspection.
            for stroke in result.strokes:
                if stroke.white is not None:
                    features.f0_hz[stroke.event.region][stroke.white] = np.nan
                    features.voiced[stroke.event.region][stroke.white] = False
        self.gestures.clear()
        self.timings["layout"] = perf_counter()-start
        return features, result
