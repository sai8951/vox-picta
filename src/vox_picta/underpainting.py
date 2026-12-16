"""Native-only, time-aligned washes of separated accompaniment."""

import numpy as np
from PIL import Image, ImageFilter

from .composition import CANVAS_SIZE
from .render import _paper
from .separation import RATE

# One slow wash per 1.5 seconds. Keep only three band levels per window.
WINDOW = RATE * 3 // 2
FRAME = 2048
TAPER = np.hanning(FRAME)
BINS = np.searchsorted(np.fft.rfftfreq(FRAME, 1/RATE), [250, 1800])
# Indigo below the voice, celadon around it, ochre above. Mute the
# pigments before mixing so a denser wash still leaves the voice distinct.
_COLORS = np.array([(57, 114, 173), (45, 166, 135), (227, 143, 35)], dtype="f")
LUMA = np.array([.2126, .7152, .0722], dtype="f")
_GRAY = (_COLORS @ LUMA)[:, None]
PIGMENTS = (_GRAY + .81*(_COLORS - _GRAY)) * .92
WASH_OPACITY = .46
GRID = (200, 113)


def _similar_hues(tint, strokes):
    """Feather a reserve around marks that share the ground's hue."""
    def hue(rgb):
        chroma = rgb - rgb.mean(axis=-1, keepdims=True)
        # Whites and near-neutrals have no reliable hue.
        return chroma / np.maximum(18, np.linalg.norm(chroma, axis=-1, keepdims=True))

    ground = hue(tint)
    mask = np.zeros(tint.shape[:2], dtype="f")
    for stroke in strokes:
        x, y = np.floor(stroke.xy * GRID / CANVAS_SIZE).astype(int).T
        inside = (x >= 0) & (x < GRID[0]) & (y >= 0) & (y < GRID[1])
        x, y = x[inside], y[inside]
        similarity = (ground[y, x] * hue(stroke.pigment[inside])).sum(axis=1)
        np.maximum.at(mask, (y, x), np.clip((similarity - .6)/.4, 0, 1))
    # Use the strongest match, so crossing the same path twice adds no halo.
    field = Image.fromarray((255*mask).astype("uint8"))
    field = field.filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.GaussianBlur(5))
    return np.asarray(field, dtype="f")/255


def _levels(samples):
    frames = np.pad(samples, (0, (-len(samples)) % FRAME)).reshape(-1, FRAME)
    spectrum = np.abs(np.fft.rfft(frames*TAPER))**2
    bands = np.sqrt(np.add.reduceat(spectrum.sum(axis=0), [0, *BINS]))
    rms = np.sqrt(np.mean(samples**2))
    strength = np.clip((20*np.log10(max(rms, 1e-8)) + 48)/32, 0, 1)
    return strength * bands / max(bands.sum(), 1e-8)


class Underpainting:
    def __init__(self):
        self.pending = np.empty(0, dtype="f")
        self.levels = []

    def push(self, samples):
        data = np.concatenate((self.pending, samples))
        while len(data) >= WINDOW:
            self.levels.append(_levels(data[:WINDOW]))
            data = data[WINDOW:]
        self.pending = data.copy()

    def paper(self, strokes, seed):
        levels = self.levels.copy()
        if len(self.pending):
            levels.append(_levels(self.pending) * np.sqrt(len(self.pending)/WINDOW))
        if not np.any(levels):
            return None

        # Anchor each window to the vocal path on the same clock. During
        # instrumental passages let the wash travel across the open sheet.
        centers = np.zeros((len(levels), 2))
        counts = np.zeros(len(levels))
        for stroke in strokes:
            index = np.minimum((stroke.time * RATE / WINDOW).astype(int), len(levels)-1)
            np.add.at(centers, index, stroke.xy)
            np.add.at(counts, index, 1)
        centers /= np.maximum(counts[:, None], 1) * CANVAS_SIZE

        rng = np.random.default_rng([seed, 730])

        def noise(size):
            field = rng.standard_normal(size, dtype="f")
            return np.asarray(Image.fromarray(field).resize(GRID, Image.Resampling.BICUBIC))

        # Distort the pigment pools at several scales, independently of the
        # brush RNG. Composite into the paper before any vocal paint lands.
        y, x = np.indices(GRID[::-1], dtype="f") / np.array(GRID[::-1], dtype="f")[:, None, None]
        x += .024*noise((6, 10)) + .008*noise((19, 32))
        y += .041*noise((6, 10)) + .014*noise((19, 32))
        pools = np.zeros((*x.shape, 3), dtype="f")
        fringe = np.zeros_like(pools)
        for i, (bands, center) in enumerate(zip(levels, centers)):
            if not bands.any():
                continue
            cx, cy = center if counts[i] else ((i+.5)/len(levels), .5 + .18*np.sin(i*1.7))
            slope = .35*np.sin(i*2.4)
            for k, level in enumerate(bands):
                dx = x - cx - (k-1)*.09 - .06*np.cos(i*2.4)
                dy = y - cy + (k-1)*.18 - dx*slope - .07*np.sin(i*2.4)
                radius = (dx/(.123+.13*level))**2 + (dy/(.070+.11*level))**2
                # A thin outer wash spreads from the same center as the
                # concentrated pool, preserving the band placement.
                amount = level*(1.4 if k == 2 else 1)
                pools[:, :, k] += amount*np.exp(-radius**1.8)
                fringe[:, :, k] += amount*np.exp(-radius/8)

        # Let the dilute layer fill open paper without muddying the cores.
        active = np.count_nonzero(np.any(levels, axis=1))
        buildup = max(1, active/24)
        pools += .12*fringe / (1 + 2*pools.sum(axis=2, keepdims=True)/buildup)
        mass = pools.sum(axis=2)
        tint = (pools @ PIGMENTS) / np.maximum(mass[:, :, None], 1e-6)
        # Limit buildup on long songs without diluting the wash during rests.
        opacity = WASH_OPACITY * (1 - np.exp(-1.85*mass / buildup))
        if strokes:
            reserve = _similar_hues(tint, strokes)
            tint += .42*reserve[:, :, None]*((tint @ LUMA)[:, :, None] - tint)
            opacity *= 1 - .23*reserve
        opacity *= np.clip(1 + .045*noise((34, 60)) + .025*noise(x.shape), .65, 1.25)
        wash = Image.fromarray(np.dstack((tint, 255*opacity)).astype("uint8"))
        paper = _paper(np.random.default_rng(seed))
        wash = wash.resize(CANVAS_SIZE, Image.Resampling.BICUBIC)
        paper.paste(wash, mask=wash)
        return paper
