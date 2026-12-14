"""Compose independent brush gestures from groups of voiced frames."""

from colorsys import hsv_to_rgb
from dataclasses import dataclass
from math import atan2, ceil, cos, sin, tau

import numpy as np

from .measurements import AcousticFeatures

RMS_RANGE_DB = 36
MAX_TIME_BINS = 116
GESTURE_SECONDS = 0.18

type RGB = tuple[int, int, int]
type Point = tuple[float, float]
type Curve = tuple[Point, Point, Point, Point]


@dataclass(frozen=True)
class Stroke:
    curve: Curve  # Cubic Bézier in canvas fractions, measured from the top left.
    width: float  # Brush width as a fraction of the canvas's shorter side.
    pigment: RGB
    highlight: RGB
    opacity: float


def _pigments(family: float, brightness: float, strength: float) -> tuple[RGB, RGB]:
    if brightness >= 0.74:
        # Give the brightest gestures a contrasting pigment family.
        hue = (family + 0.44 + 0.11 * brightness) % 1
        value = 0.63 + 0.32 * strength
        saturation = 0.76 + 0.13 * strength
    else:
        hue = (family - 0.06 + 0.16 * brightness) % 1
        value = 0.25 + 0.72 * brightness + 0.07 * strength
        saturation = 0.68 + 0.23 * strength

    red, green, blue = hsv_to_rgb(hue, saturation, value)
    light_red, light_green, light_blue = hsv_to_rgb(
        (hue - 0.027) % 1, saturation * 0.68, min(1.0, value + 0.21),
    )
    return (
        (round(red * 255), round(green * 255), round(blue * 255)),
        (round(light_red * 255), round(light_green * 255), round(light_blue * 255)),
    )


def _gesture_curve(progress: float, register: float, movement: float, extent: float) -> Curve:
    # Place successive gestures along an off-center spiral that opens at the canvas edges.
    angle = tau * (1.29 * progress - 0.42)
    radius_x = 0.55 - 0.29 * progress
    radius_y = 0.40 - 0.15 * progress
    wander = 0.047 * sin(tau * (9.7 * progress + register)) + 0.090 * (register - 0.5)
    x = 0.50 + 0.092 * sin(tau * progress) + (radius_x + wander) * cos(angle)
    y = 0.54 + 0.15 * cos(tau * progress + 0.55) + (radius_y + wander) * sin(angle)

    heading = atan2(radius_y * cos(angle), -radius_x * sin(angle))
    heading += 1.42 * (register - 0.5) + 0.44 * sin(tau * 5.2 * progress)
    dx, dy = cos(heading) * extent, sin(heading) * extent
    bend = (0.19 + 0.56 * movement) * (0.7 + 0.3 * sin(angle + 0.8))
    return (
        (x - 0.50 * dx, y - 0.50 * dy),
        (x - 0.23 * dx - bend * dy, y - 0.23 * dy + bend * dx),
        (x + 0.23 * dx - bend * dy, y + 0.23 * dy + bend * dx),
        (x + 0.50 * dx, y + 0.50 * dy),
    )


def map_strokes(features: AcousticFeatures) -> tuple[Stroke, ...]:
    voiced = np.flatnonzero(np.isfinite(features.f0_hz))
    if voiced.size == 0:
        return ()

    pitches = np.log2(features.f0_hz[voiced])
    centroid = np.log2(np.maximum(1, features.spectral_centroid_hz[voiced]))
    rms_db = 20 * np.log10(features.rms[voiced])
    reference_db = np.percentile(rms_db, 95)
    low_centroid, high_centroid = np.percentile(centroid, (12, 88))
    centroid_midpoint = (low_centroid + high_centroid) / 2
    centroid_span = max(float(high_centroid - low_centroid), 0.55)
    # A fixed register scale gives lower voices violet pigments and higher voices jade.
    recording_register = float(np.clip((np.median(pitches) - np.log2(146.83)) / 1.25, 0, 1))
    family = 0.88 - 0.45 * recording_register

    progress = features.time_s[voiced] / features.duration_s
    slots = min(MAX_TIME_BINS, ceil(features.duration_s / GESTURE_SECONDS))
    groups = np.minimum((progress * slots).astype(int), slots - 1)
    # A pause always divides gestures, even when both notes fit within one time bin.
    gaps = np.flatnonzero((np.diff(groups) != 0) | (np.diff(voiced) != 1)) + 1
    boundaries = (0, *gaps, len(voiced))

    strokes = []
    for start, end in zip(boundaries, boundaries[1:]):
        region = slice(start, end)
        register = float(np.clip((np.median(pitches[region]) - np.log2(98)) / 2.4, 0, 1))
        movement = float(np.clip(pitches[end - 1] - pitches[start], -0.65, 0.65))
        level_db = np.percentile(rms_db[region], 70)
        strength = float(np.clip(1 + (level_db - reference_db) / RMS_RANGE_DB, 0, 1))
        centroid_delta = np.median(centroid[region]) - centroid_midpoint
        brightness = float(np.clip(0.5 + centroid_delta / centroid_span, 0, 1))
        fullness = min(1, (end - start) / max(1, features.time_s.size / slots * 0.60))
        extent = (0.11 + 0.25 * strength) * (0.41 + 0.59 * fullness**0.55)
        width = (0.011 + 0.082 * strength**1.8) * (0.34 + 0.66 * fullness**0.5)
        pigment, highlight = _pigments(family, brightness, strength)
        curve = _gesture_curve(float(np.mean(progress[region])), register, movement, extent)
        strokes.append(Stroke(curve, width, pigment, highlight, 0.49 + 0.36 * strength))

    return tuple(strokes)
