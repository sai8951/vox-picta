"""Paint curved strokes with translucent washes, grain and bristle marks."""

from math import ceil, floor

import numpy as np
from numpy.random import Generator
from numpy.typing import NDArray
from PIL import Image, ImageDraw, ImageFilter

from .mapping import Stroke

CANVAS_SIZE = (1_600, 900)
PAPER_COLOR = (247, 242, 232)
CURVE_STEPS = 48

type Coordinates = NDArray[np.float64]
type Bounds = tuple[int, int, int, int]


def _paper(rng: Generator) -> Image.Image:
    width, height = CANVAS_SIZE
    contours = rng.integers(106, 150, (15, 28), dtype=np.uint8)
    mottling = Image.fromarray(contours).resize(CANVAS_SIZE, Image.Resampling.BICUBIC)
    texture = (np.asarray(mottling, dtype=np.float32) - 128) * 0.26
    texture += rng.normal(0, 1.45, (height, width)).astype(np.float32)
    colors = np.array(PAPER_COLOR, dtype=np.float32) + texture[:, :, None]
    return Image.fromarray(np.clip(colors, 0, 255).astype(np.uint8))


def _brush(stroke: Stroke, rng: Generator) -> tuple[Coordinates, Coordinates]:
    t = np.linspace(0, 1, CURVE_STEPS)[:, None]
    start, control_a, control_b, end = np.array(stroke.curve) * CANVAS_SIZE
    center = ((1 - t)**3 * start + 3 * (1 - t)**2 * t * control_a
              + 3 * (1 - t) * t**2 * control_b + t**3 * end)
    tangent = np.gradient(center, axis=0)
    normal = tangent[:, ::-1] * (-1, 1) / np.linalg.norm(tangent, axis=1)[:, None]
    # Start with a loaded brush and let the tip taper as pigment runs out.
    profile = np.sin(np.pi * t[:, 0])**0.57 * (1.17 - 0.46 * t[:, 0])
    radius = profile * stroke.width * min(CANVAS_SIZE) / 2
    irregularity = np.interp(t[:, 0], np.linspace(0, 1, 11), rng.uniform(0.81, 1.16, 11))
    return center, normal * (radius * irregularity)[:, None]


def _bounds(center: Coordinates, offset: Coordinates, padding: int) -> Bounds:
    limits = np.concatenate((center - offset, center + offset))
    left, top = limits.min(axis=0)
    right, bottom = limits.max(axis=0)
    return (max(0, floor(left) - padding), max(0, floor(top) - padding),
            min(CANVAS_SIZE[0], ceil(right) + padding),
            min(CANVAS_SIZE[1], ceil(bottom) + padding))


def _mask(center: Coordinates, offset: Coordinates, bounds: Bounds) -> Image.Image:
    left, top, right, bottom = bounds
    mask = Image.new("L", (right - left, bottom - top))
    outline = np.concatenate((center + offset, (center - offset)[::-1])) - (left, top)
    ImageDraw.Draw(mask).polygon([tuple(point) for point in outline], fill=255)
    return mask


def _paint_wash(image: Image.Image, stroke: Stroke, center: Coordinates, radius: Coordinates) -> None:
    halo = 9
    wash_radius = radius * 2.25
    bounds = _bounds(center, wash_radius, halo * 3)
    left, top, right, bottom = bounds
    if left >= right or top >= bottom:
        return
    wash = _mask(center, wash_radius, bounds).filter(ImageFilter.GaussianBlur(halo))
    wash = wash.point([round(value * 0.24 * stroke.opacity) for value in range(256)])
    image.paste(stroke.pigment, bounds, wash)


def _paint_brush(
    image: Image.Image, stroke: Stroke, center: Coordinates, radius: Coordinates, rng: Generator,
) -> None:
    bounds = _bounds(center, radius, 4)
    left, top, right, bottom = bounds
    if left >= right or top >= bottom:
        return
    mask = _mask(center, radius, bounds).filter(ImageFilter.GaussianBlur(0.5))

    bristles = Image.new("L", mask.size)
    draw = ImageDraw.Draw(bristles)
    for position in rng.uniform(-0.97, 0.97, 24):
        start = rng.integers(0, CURVE_STEPS - 7)
        end = min(CURVE_STEPS, start + rng.integers(5, 34))
        filament = center + position * radius - (left, top)
        draw.line([tuple(point) for point in filament[start:end]],
                  fill=int(rng.integers(45, 235)), width=int(rng.integers(1, 3)))

    grain = rng.random((bottom - top, right - left), dtype=np.float32)
    bristle_light = np.asarray(bristles, dtype=np.float32) / 255
    start, end = center[[0, -1]]
    dx, dy = end - start
    along = ((np.arange(left, right) - start[0]) * dx
             + (np.arange(top, bottom)[:, None] - start[1]) * dy) / (dx * dx + dy * dy)
    along = np.clip(along, 0, 1)
    dry_tip = 0.89 - 0.56 * along**3
    paper_showing = np.where(grain > (0.85 - 0.20 * along), 0.37 + 0.43 * grain, 1.0)
    density = stroke.opacity * dry_tip * paper_showing * (0.82 + 0.18 * grain)
    alpha = Image.fromarray(np.rint(np.asarray(mask) * density).astype(np.uint8))

    base = np.array(stroke.pigment, dtype=np.float32)
    contrast = np.array(stroke.highlight, dtype=np.float32) - base
    light = 0.04 + 0.34 * along + 0.27 * grain + 0.32 * bristle_light
    pixels = (base + light[:, :, None] * contrast).astype(np.uint8)
    image.paste(Image.fromarray(pixels), bounds, alpha)


def render_image(strokes: tuple[Stroke, ...]) -> Image.Image:
    if not strokes:
        return Image.new("RGB", CANVAS_SIZE, PAPER_COLOR)

    rng = np.random.default_rng(6181)
    image = _paper(rng)
    brushes = [_brush(stroke, rng) for stroke in strokes]
    for stroke, (center, radius) in zip(strokes, brushes, strict=True):
        if stroke.width >= 0.025:
            _paint_wash(image, stroke, center, radius)
    for stroke, (center, radius) in zip(strokes, brushes, strict=True):
        _paint_brush(image, stroke, center, radius, rng)
    return image
