"""Streaming windowed-sinc resampling on an integer output clock."""

from math import gcd

import numpy as np

from .measurements import SAMPLE_RATE


class Resampler:
    def __init__(self, rate: int, target: int = SAMPLE_RATE):
        if rate <= 0 or target <= 0:
            raise ValueError("Invalid input rate")
        factor = gcd(rate, target)
        self.step = rate // factor
        self.phases = target // factor
        self.count = self.sent = 0
        self.half = 16
        self.tail = np.zeros(self.half, np.float32)
        # Limit the table even for unusual device clocks.
        bins = min(self.phases, 1024)
        delta = np.arange(1 - self.half, self.half + 1) - np.arange(bins)[:, None] / bins
        cutoff = min(1, target / rate)
        taps = np.sinc(delta * cutoff) * np.sinc(delta / self.half)
        self.table = (taps / taps.sum(axis=1, keepdims=True)).astype(np.float32)

    def push(self, samples, final=False):
        if self.step == self.phases:
            return samples
        start = self.count - self.tail.size
        self.count += len(samples)
        data = np.concatenate((self.tail, samples))
        if final:
            data = np.pad(data, (0, self.half))
        stop = self.count if final else self.count - self.half
        end = max(self.sent, (stop * self.phases + self.step - 1) // self.step)
        clock = np.arange(self.sent, end, dtype=np.int64) * self.step
        pos, phase = np.divmod(clock, self.phases)
        self.sent = end
        self.tail = data[-2 * self.half:].copy()
        if not len(clock):
            return np.empty(0, np.float32)
        windows = np.lib.stride_tricks.sliding_window_view(data, 2 * self.half)
        weights = self.table[phase * len(self.table) // self.phases]
        return np.sum(windows[pos - start - self.half + 1] * weights, axis=1)
