"""Adapters for native audio sources. Analysis is identical in WebAssembly."""

import numpy as np

from .audio import Audio, AudioError
from .browser_features import Analyzer
from .measurements import HOP_LENGTH, SAMPLE_RATE, AcousticFeatures


def extract_features(audio: Audio, *, whisper=False) -> AcousticFeatures:
    return analyze_blocks([(audio.sample_rate, audio.samples)], whisper=whisper)


def analyze_blocks(blocks, debug=False, *, whisper=False):
    analyzer = None
    try:
        for rate, samples in blocks:
            if analyzer is None:
                analyzer = Analyzer(rate, debug, whisper=whisper)
            if samples.ndim == 2:
                samples = samples.mean(axis=1, dtype=np.float64)
            analyzer.push(samples)
        if analyzer is None:
            raise AudioError("Empty audio stream")
        return analyzer.finish()
    except ValueError as error:
        raise AudioError(str(error)) from error
