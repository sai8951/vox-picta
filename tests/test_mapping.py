from dataclasses import replace

import numpy as np
import pytest

from vox_picta.features import AcousticFeatures
from vox_picta.mapping import map_strokes


def test_unvoiced_pause_splits_a_brush_gesture_within_one_time_bin() -> None:
    features = AcousticFeatures(
        duration_s=0.15,
        time_s=np.array([0.01, 0.04, 0.07, 0.10, 0.13]),
        f0_hz=np.array([180.0, 220.0, np.nan, 330.0, 290.0]),
        rms=np.array([0.010, 0.015, 0.0, 0.10, 0.12]),
        spectral_centroid_hz=np.array([350.0, 500.0, np.nan, 2_000.0, 4_000.0]),
    )

    quiet, strong = map_strokes(features)
    assert quiet.curve != strong.curve
    assert quiet.width < strong.width
    assert quiet.opacity < strong.opacity
    assert quiet.pigment != strong.pigment
    assert features.f0_hz[0] == 180.0
    assert np.isnan(features.f0_hz[2])

    scaled = map_strokes(replace(features, rms=features.rms * 2))
    assert [stroke.width for stroke in scaled] == pytest.approx([quiet.width, strong.width])


def test_register_changes_color_and_direction_and_pitch_motion_changes_curve() -> None:
    features = AcousticFeatures(
        duration_s=0.16,
        time_s=np.array([0.01, 0.04, 0.07, 0.10, 0.13]),
        f0_hz=np.array([160.0, 170.0, 180.0, 190.0, 200.0]),
        rms=np.full(5, 0.1),
        spectral_centroid_hz=np.full(5, 1_000.0),
    )
    low, = map_strokes(features)
    high, = map_strokes(replace(features, f0_hz=features.f0_hz * 2))
    falling, = map_strokes(replace(features, f0_hz=features.f0_hz[::-1]))

    assert low.pigment != high.pigment
    assert low.curve != high.curve
    assert low.curve[0] == falling.curve[0]
    assert low.curve[1] != falling.curve[1]
