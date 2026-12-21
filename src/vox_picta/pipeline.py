"""One session per performance. Finalize closed phrases while capture continues."""

from collections import deque
from dataclasses import fields
from time import perf_counter

import numpy as np

from sonivestigia.core import HOP_SECONDS
from sonivestigia.mono import AcousticFeatures, EventStream

from .composition import compose
from .mapping import paint_event
from .style import DEFAULT


class Performance:
    def __init__(self, rate, debug=False, style=DEFAULT, *, retain_features=True):
        self.style = style
        self.recent = deque()
        self.parts = []
        self.waiting = None
        self.trace = [] if debug or retain_features else None
        self.stream = EventStream(
            self._event, rate=rate, debug=debug, whisper=style.whisper is not None,
            include_unpitched=style.paint_white,
            on_features=self._features, on_contour=self._contour,
        )
        self.timings = dict(analysis=0., gestures=0.)
        self.pending = []
        self.gestures = []

    def push(self, pcm):
        start = perf_counter()
        self.stream.push(pcm)
        self.timings["analysis"] += perf_counter()-start

    def _features(self, first, batch):
        # Discard batches older than Mono's unresolved window. Contours
        # already hold the feature slices needed by the current stroke.
        cutoff = first - self.stream.buffered_frames
        while self.recent and self.recent[0][1] <= cutoff:
            self.recent.popleft()
        end = first + len(batch.time_s)
        self.recent.append((first, end, batch))
        if self.trace is not None:
            self.trace.append(batch)

    def _contour(self, part):
        stop = part.first + len(part.pitch)
        for first, end, batch in self.recent:
            if first < stop and end > part.first:
                region = slice(max(0, part.first-first), min(end, stop)-first)
                self.pending.append((batch, region))
        self.parts.append(part)

    def _event(self, event):
        # The next event determines the preceding stroke's release and dot size.
        self._paint_waiting(event)
        self.waiting = (event, self.pending, self.parts)
        self.pending, self.parts = [], []

    def _paint_waiting(self, following=None):
        if self.waiting is None:
            return
        start = perf_counter()
        event, batches, parts = self.waiting
        self.waiting = None
        end = min(event.stop * HOP_SECONDS, self.stream.duration_s)
        columns = {key: np.concatenate([getattr(b, key)[r] for b, r in batches])
                   for key in ("time_s", "rms", "confidence", "harmonic", "spectral_centroid_hz",
                               "flatness", "f1_hz", "f2_hz", "f0_hz")
                   if getattr(batches[0][0], key) is not None}
        f = AcousticFeatures(duration_s=end, **columns)
        motion = [np.concatenate([getattr(part, key) for part in parts])
                  for key in ("trend", "vibrato", "unpitched")]
        if len(f.time_s) != event.stop-event.first or len(motion[0]) != len(f.time_s):
            raise RuntimeError("Incomplete event on the Mono frame clock")
        previous = self.gestures[-1].end if self.gestures else None
        stroke = paint_event(f, self.style, len(self.gestures), previous, following, event, *motion)
        self.gestures.append(stroke)
        self.timings["gestures"] += perf_counter()-start

    def _finish_stream(self):
        self.stream.finish()
        self._paint_waiting()
        self.recent.clear()
        if self.trace is None:
            return None
        arrays = {field.name: np.concatenate([getattr(b, field.name) for b in self.trace])
                  for field in fields(AcousticFeatures)
                  if isinstance(getattr(self.trace[0], field.name), np.ndarray)}
        self.trace.clear()
        return AcousticFeatures(duration_s=self.stream.duration_s, **arrays)

    def finish(self):
        start = perf_counter()
        features = self._finish_stream()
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
