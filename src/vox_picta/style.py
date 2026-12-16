"""Art direction in 1600 × 900 paper units. Absolute observed levels for brush pressure."""

from dataclasses import dataclass
from typing import Literal


VOICE_LAYERS = ("timbre", "articulation")

# Fixed semitones from A3, body pigment, second pigment for bright notes.
# Keep the two pigments together so a new stop cannot shift their pairing.
_IWA_PITCHES, _IWA, _ACCENTS = zip(
    (-22, ( 90,  27,  43), (196,  95,  53)),  # B1
    (-15, (139,  47,  30), (223, 152,  61)),
    ( -9, (189,  42,  65), (240, 165,  61)),  # C3
    ( -6, (145,  23,  99), (238, 177,  76)),
    ( -3, ( 68,  24, 123), (135, 187,  91)),
    (  0, ( 28,  63, 164), (246, 187,  64)),  # A3 群青
    (  2, (  6,  95, 136), (227, 122,  42)),
    (  4, ( 10, 139, 177), (218,  78,  40)),  # C#4 浅葱
    (  6, (  3, 110, 132), (235, 140,  42)),
    (  8, (  0,  86,  87), (244, 175,  48)),  # F4 深碧
    ( 10, (  1, 125,  86), (224,  94,  42)),  # G4 緑青
    ( 12, ( 38, 105,  55), (187,  36,  61)),  # A4 松葉
    ( 14, ( 47, 149,  79), (218,  55,  47)),
    ( 16, (105, 166,  56), (232, 109,  47)),  # C#5 若葉
    ( 18, (163, 154,  50), (186,  43,  75)),
    ( 20, (202, 139,  46), (145,  47, 100)),  # F5 黄土
    ( 23, (228, 102,  48), ( 91,  53, 136)),
    ( 28, (202,  56,  41), ( 31,  81, 155)),
    ( 34, (158,  32,  65), ( 12, 126, 139)),
    ( 40, (110,  34,  85), ( 44, 168, 137)),  # C#7
)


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
    accents: tuple = _ACCENTS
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
    # Fixed semitones from A3. Concentrate the color changes between C3 and F5.
    pitches: tuple = (-22, -9, -6, -3, 0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 29, 40)
    iwa_pitches: tuple = _IWA_PITCHES
    iwa: tuple = _IWA
    # Unwrapped degrees keep the transition through red continuous.
    hues: tuple = (351, 323, 296, 269, 240, 217, 193, 166, 138, 110, 83, 60, 39, 18, -3, -21, -35)
    minerals: tuple = (
        (104, 32, 52), (171, 51, 59), (133, 44, 99), (82, 55, 132),
        (45, 79, 150), (22, 117, 143), (18, 142, 112), (62, 134, 79),
        (126, 143, 65), (189, 148, 58), (207, 110, 45), (186, 66, 45),
        (147, 42, 63), (134, 65, 103), (96, 70, 128), (69, 59, 103), (49, 38, 77),
    )

    @property
    def paint_white(self):
        return self.whisper in ("cool", "pure")


DEFAULT = Style()
