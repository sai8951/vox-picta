"""Art direction in 1600 × 900 paper units. Absolute observed levels for brush pressure."""

from dataclasses import dataclass
from typing import Literal


VOICE_LAYERS = ("timbre", "articulation")


@dataclass(frozen=True)
class Style:
    layout: Literal["sweep", "phrase", "field", "spiral", "current"] = "field"
    palette: Literal["iwa", "hue", "mineral"] = "iwa"
    layers: Literal["glaze", "impasto", "reserve", "timbre", "articulation", "balanced", "recent"] = "glaze"
    seed: int = 6181
    db_floor: float = -58
    db_ceiling: float = -5
    width_range: tuple = (11, 128)
    reach: float = 1190
    duration_scale: float = 1.34
    dot_seconds: float = .18
    pitch_rise: float = 265
    bend: float = .17
    vibrato_px: float = 17
    occupancy_range: tuple = (.19, .94)
    expansion_s: float = 36
    # A broad, open path leaves through the frame as a phrase develops.
    legato_easing: int = 16
    sweep_span: tuple = (970, 400)
    sweep_growth_s: float = 9
    breath_s: float = .42
    context_s: float = 1.4
    pass_s: float = 2.85
    sweep_stride: float = .24
    edge_bleed: float = .41
    scatter: float = .32
    accent_load: float = .98
    accents: tuple = ((246, 178, 52), (88, 220, 44), (92, 227, 17), (247, 169, 23),
                      (245, 160, 21), (222, 58, 45), (222, 39, 65), (156, 36, 102), (39, 82, 165))
    wash: float = .28
    pigment_load: float = 1.25
    filaments: int = 31
    spray_rate: float = 195
    spray_radius: float = 125
    glaze_opacity_power: float = .61
    glaze_body_power: float = .86
    # Local voice quality and brush response, on the 256-sample frame clock.
    quality_radius: int = 6
    quality_contrast: float = 3.
    timbre_knee: float = .034
    articulation_knee: float = .015
    attack_s: float = .19
    release_s: float = .30
    whisper: Literal["cool", "pure", "pitch"] | None = None
    white_blend_radius: int = 11
    shell_white: tuple = (255, 255, 255)
    shell_wash: tuple = (173, 181, 188)
    resonance_bend: float = 54.
    veil_gain: float = .42
    film_load: float = .42
    core_load: float = 1.28
    deposit_scale: float = .56
    ridge_gain: float = 1.13
    reserve_strength: float = .97
    breakthrough: float = .75
    accent_priority: float = .85
    layer_budget: float = 3.6
    raster_budget: float = 4.5
    # Semitones relative to A3. Unwrapped hue in degrees.
    pitches: tuple = (-22, -8, 0, 9, 18, 29, 40)
    iwa_pitches: tuple = (-22, -8, -3, 0, 4, 9, 15, 25, 40)
    iwa: tuple = ((151, 23, 42), (145, 16, 128), (74, 11, 121), (26, 65, 173),
                  (0, 65, 81), (1, 97, 94), (0, 155, 110), (58, 175, 94), (211, 61, 36))
    hues: tuple = (351, 311, 246, 174, 139, 74, 30)
    minerals: tuple = ((154, 39, 59), (126, 45, 125), (45, 61, 161), (12, 123, 132),
                       (44, 145, 104), (199, 166, 58), (217, 95, 43))

    @property
    def paint_white(self):
        return self.whisper in ("cool", "pure")


DEFAULT = Style()
