"""Paint curved strokes with translucent washes, grain and bristle marks."""

import numpy as np
from numpy.random import Generator
from PIL import Image, ImageDraw, ImageFilter

from .composition import CANVAS_SIZE
from .style import DEFAULT, VOICE_LAYERS
from .mapping import smooth

PAPER_COLOR = (247, 242, 232)


# Keep scratch arrays bounded independently of the size of a single gesture.
PIXELS_PER_BATCH = 24576
PAPER_ROWS = 32


def _paper(rng: Generator) -> Image.Image:
    width, height = CANVAS_SIZE
    contours = rng.integers(106, 150, (15, 28), dtype=np.uint8)
    mottling = np.asarray(Image.fromarray(contours).resize(CANVAS_SIZE, Image.Resampling.BICUBIC))
    paper = Image.new("RGB", CANVAS_SIZE)
    base = np.array(PAPER_COLOR, dtype=np.float32)
    # Draw noise in the same scan order as a full sheet.
    for top in range(0, height, PAPER_ROWS):
        texture = (mottling[top:top+PAPER_ROWS].astype(np.float32) - 128) * .26
        texture += rng.normal(0, 1.45, texture.shape).astype(np.float32)
        colors = base + texture[:, :, None]
        np.clip(colors, 0, 255, out=colors)
        paper.paste(Image.fromarray(colors.astype(np.uint8)), (0, top))
    return paper


def _ribbon(center, offset, radii, dot, size, joins):
    """Rasterize sample IDs. Each pixel receives pigment once even at tight bends."""
    field = Image.new("I", size)
    draw = ImageDraw.Draw(field)
    a, b = (center + offset).tolist(), (center - offset).tolist()
    for i in joins:
        x, y = center[i]
        r = radii[i]
        draw.ellipse((x-r, y-r, x+r, y+r), i+1)
    for i in range(1, len(center)):
        draw.polygon([tuple(a[i-1]), tuple(b[i-1]), tuple(b[i]), tuple(a[i])], i+1)
    # Round the loaded brush continuously towards a dab.
    if dot > .001:
        for i, ((x, y), r) in enumerate(zip(center.tolist(), (radii * dot**.52).tolist())):
            draw.ellipse((x-r, y-r, x+r, y+r), i+1)
    return np.asarray(field)


def _deposit(depth, alpha, wet, force, dilution, style):
    """Return brush and wash opacities and the updated local pigment load.

    Unlike visible opacity, depth is cumulative and is not erased by overpainting.
    A thin halo deposits much less solid pigment than the center of a mark.
    """
    built = depth / (depth + style.deposit_scale)
    if style.layers in VOICE_LAYERS:
        # One deposit map, two distinct processes at this time sample.
        # The thin film leaves earlier pigment visible. Loaded bristles sit
        # on top of that film and catch on previous ridges.
        film = alpha * style.film_load * dilution * (1-style.reserve_strength*built**2)
        if style.whisper:
            # Let a little more translucent pigment catch on bare paper.
            # Existing ridges, spray, and the voice-to-technique curve stay intact.
            film += alpha * style.veil_gain * dilution * (1-force)**2 * (1-built)**2
        ridge = alpha * force * (style.core_load*(.57+.43*dilution) + built*style.ridge_gain)
        ridge /= 1 + np.maximum(0, ridge-.84)
        core = film + (1-film)*ridge
        wash = np.minimum(1-core, wet*dilution*(.72-.46*built))
        return core, wash, depth + film*.25 + ridge + .18*wash
    if style.layers == "impasto":
        # A loaded brush catches on earlier ridges. A breathy wash can still
        # run across them without turning every overlap into a solid patch.
        body = dilution*(.48 + .44*force) + built*force*style.ridge_gain
        veil = dilution*(.68 - .32*built)
    else:
        # Strong, bright marks reserve their color for later. A second
        # accent can still break through, even on heavily coated paper.
        resist = built**2 * style.reserve_strength
        breakthrough = force**3 * (.19 + style.breakthrough*resist**2)
        body = dilution*(.73 + .30*force)*(1-resist) + breakthrough*dilution**.42
        veil = dilution*(.52 - .46*built)
    # Roll off highlights smoothly so the grain survives a thick pass.
    core = alpha * body / (1 + alpha * np.maximum(0, body-1))
    wash = np.minimum(1-core, wet * veil)
    solids = core + .18*wash
    if style.layers == "reserve":
        solids *= .16 + 2.6*force**2
    return core, wash, depth + solids


def _force(stroke, style):
    """Relative emphasis within a mark, keeping the actual RGB command intact."""
    if style.layers in VOICE_LAYERS:
        if stroke.technique is None:
            raise ValueError("Generate the brush commands with the requested voice layer first")
        return stroke.technique
    pressure = np.clip((stroke.pressure-.08)/.61, 0, 1)
    return np.clip(.14 + .76*pressure + style.accent_priority*stroke.accent
                   + .35*stroke.splash - .2*stroke.breath, 0, 1)


def _paint(stroke, scale, size, style, pigment, weight, retention, deposit, force, dilution):
    rng = np.random.default_rng([style.seed, stroke.id, 1])
    n = len(stroke.xy)
    # Limit subpixel work on an exceptionally long single gesture. Preserve its endpoints.
    idx = np.linspace(0, n-1, min(n, 4096)).round().astype(int)
    center = stroke.xy[idx]*scale
    t = idx / (n-1)
    noise = np.interp(t, np.linspace(0, 1, 14), rng.uniform(-1, 1, 14))
    radius = stroke.width[idx]*scale*.5*(1+noise*(.046+.23*stroke.splash[idx]))
    # Orient the brush along the trend, keeping short oscillations on both edges.
    tangent = np.column_stack([np.gradient(smooth(axis, 11)) for axis in center.T])
    normal = tangent[:, ::-1] * (-1, 1) / np.maximum(.001, np.hypot(*tangent.T))[:, None]
    offset = normal * radius[:, None]
    padding = radius.max()*2.2 + scale*20 + 2
    left = np.maximum(0, np.floor(center.min(0)-padding)).astype(int)
    right = np.minimum(size, np.ceil(center.max(0)+padding)).astype(int)
    center -= left
    tile = tuple(right-left)
    joins = []
    if stroke.event.linked:
        joins.append(0)
    if not stroke.lift:
        joins.append(len(center)-1)
    field = _ribbon(center, offset, radius, stroke.dot, tile, joins)
    mask = Image.fromarray((field != 0).astype('B') * 255).filter(ImageFilter.GaussianBlur(.52))
    breath = stroke.breath[idx]
    spread = 1.61+.55*breath
    halo = _ribbon(center, offset*spread[:, None], radius*spread, stroke.dot, tile, joins)
    wash = Image.fromarray((halo != 0).astype('B') * 255)
    wash = wash.filter(ImageFilter.GaussianBlur(max(1, float(scale*(7+6*breath.mean())))))

    bristles = Image.new("L", tile)
    draw = ImageDraw.Draw(bristles)
    for pos in rng.uniform(-.94, .94, max(3, round(style.filaments*scale))):
        start = int(rng.uniform(0, .79)*len(idx))
        end = start + max(2, int(rng.uniform(.12, .64)*len(idx)))
        path = center[start:end] + pos*offset[start:end]
        draw.line([tuple(p) for p in path.tolist()], fill=int(rng.uniform(45, 235)),
                  width=max(1, round(rng.uniform(1, 2)*scale)))

    # Only touched pixels need brush calculations. Flattening the two spatial
    # axes lets us gather one channel at a time, without copies of RGB tiles.
    mask = np.asarray(mask).ravel()
    wash = np.asarray(wash).ravel()
    bristles = np.asarray(bristles).ravel()
    field, halo = field.ravel(), halo.ravel()
    base = stroke.pigment[idx].astype('f')
    wash_color = base
    if stroke.white is not None and style.whisper == "cool":
        # A faint cool wash gives white pigment an edge on the warm paper.
        wash_color = base.copy()
        wash_color[stroke.white[idx]] = style.shell_wash
    contrast = np.minimum(255, 1.18*base+24) - base
    strength = stroke.density[idx]
    wash_density = stroke.density.mean()
    # A shout carries a dense center even when its noisy edges are dry.
    blast = None
    if style.layers in VOICE_LAYERS and stroke.splash.max() > .08:
        blast = np.clip((stroke.splash[idx]-.08)/.22, 0, 1)
    ink = pigment.reshape(3, -1)
    mass = weight.ravel()
    if deposit is not None:
        depth = deposit.ravel()
        emphasis = force[idx]
    touched = np.flatnonzero(wash | mask)
    for start in range(0, len(touched), PIXELS_PER_BATCH):
        pos = touched[start:start+PIXELS_PER_BATCH]
        sample = np.maximum(field[pos], 1)-1
        grain = rng.random(len(pos), dtype=np.float32)
        dryness = breath[sample]
        along = t[sample]
        light = .015+.20*along+.20*grain+.44*bristles[pos]/255
        holes = np.where(grain < .11+.36*dryness+.14*along, .7-.6*dryness, 1)
        alpha = (mask[pos]/255 * holes * (.9+.10*grain) * strength[sample]
                 * (1-.29*along**3*(1-stroke.dot)))
        if blast is not None:
            alpha += .82*blast[sample]*(mask[pos]/255-alpha)
        wash_sample = halo[pos]
        wash_sample = np.where(wash_sample, wash_sample-1, len(base)//2)
        wet = wash[pos]/255 * style.wash * wash_density * (.8+breath.mean()) * (1-alpha)
        y, x = np.divmod(pos, tile[0])
        target = (y+left[1])*size[0] + x+left[0]
        if deposit is not None:
            alpha, wet, depth[target] = _deposit(
                depth[target], alpha, wet, emphasis[sample], dilution, style)
        total = alpha + wet
        remain = 1-retention*total
        for channel, color, tint, under in zip(ink, base.T, contrast.T, wash_color.T):
            paint = color[sample] + light*tint[sample]
            rgb = paint*alpha + under[wash_sample]*wet
            channel[target] = channel[target]*remain + rgb
        mass[target] = mass[target]*remain + total


def _spray(stroke, scale, style, accumulate):
    if not len(stroke.drops):
        return
    rng = np.random.default_rng([style.seed, stroke.id, 3])
    angles = np.linspace(0, 2*np.pi, 12, endpoint=False)
    unit = np.column_stack((np.cos(angles), np.sin(angles)))
    for index, dx, dy, radius, roughness in stroke.drops:
        i = int(index)
        center = (stroke.xy[i] + (dx, dy))*scale
        r = radius*scale
        origin = np.maximum(0, np.floor(center-1.5*r)).astype(int)
        size = int(3*r)+2
        dab = Image.new("L", (size, size))
        irregular = 1 + roughness*rng.uniform(-.39, .39, (len(unit), 1))
        path = center-origin + r*irregular*unit
        ImageDraw.Draw(dab).polygon([tuple(p) for p in path.tolist()], 215)
        alpha = np.asarray(dab)/255 * stroke.density[i]
        accumulate(origin, stroke.pigment[i], alpha, i)


def render_image(strokes, style=DEFAULT, *, paper=None):
    if not strokes:
        return paper if paper is not None else Image.new("RGB", CANVAS_SIZE, PAPER_COLOR)
    # Increasing coverage changes raster work, never the command widths or note count.
    strokes = sorted(strokes, key=lambda s: s.id)
    area = sum(s.area for s in strokes)
    load = area/np.prod(CANVAS_SIZE)
    scale = max(.30, min(1, (style.raster_budget/max(load, .01))**.5))
    size = tuple(np.ceil(np.array(CANVAS_SIZE)*scale).astype(int))
    pigment = np.zeros((3, *size[::-1]), 'f')
    weight = np.zeros(size[::-1], 'f')
    mix = min(1, style.layer_budget/max(.001, load))
    deposit = None
    dilution = mix**style.glaze_opacity_power
    if style.layers in ("impasto", "reserve", *VOICE_LAYERS):
        # One float32 plane at working resolution, independent of note count.
        deposit = np.zeros_like(weight)
        retention = 1.
    elif style.layers == "glaze":
        retention = dilution
    else:
        retention = mix if style.layers == "balanced" else mix**.55

    def accumulate(origin, color, alpha, i):
        x, y = origin
        h, w = alpha.shape
        dest = pigment[:, y:y+h, x:x+w]
        mass = weight[y:y+h, x:x+w]
        h, w = mass.shape
        alpha = alpha[:h, :w]
        if deposit is not None:
            depth = deposit[y:y+h, x:x+w]
            # A droplet is a compact deposit, including a short shout whose
            # peak falls between smoothed samples. Keep its parent color.
            load = 1. if style.layers in VOICE_LAYERS else force[i]
            alpha, _, depth[:] = _deposit(depth, alpha, 0., load, dilution, style)
        rgb = alpha[:, :, None]*color
        remain = 1-retention*alpha
        dest *= remain
        dest += rgb.transpose(2, 0, 1)
        mass *= remain
        mass += alpha

    for stroke in strokes:
        force = _force(stroke, style) if deposit is not None else None
        _paint(stroke, scale, size, style, pigment, weight, retention, deposit, force, dilution)
        _spray(stroke, scale, style, accumulate)

    del deposit

    # Resolve the floating point layers into small RGB bands. Reuse the
    # coverage buffer for opacity after the last pigment contribution.
    ink = Image.new("RGB", size)
    for top in range(0, size[1], PAPER_ROWS):
        band = slice(top, top+PAPER_ROWS)
        colors = pigment[:, band]
        colors /= np.maximum(.0001, weight[band])
        np.clip(colors, 0, 255, out=colors)
        ink.paste(Image.fromarray(colors.transpose(1, 2, 0).astype('B')), (0, top))
    del colors, pigment
    weight *= retention
    if style.layers in ("glaze", "impasto", "reserve", *VOICE_LAYERS):
        # Restore body in overlapping glazes without making each wash opaque.
        np.maximum(weight, 0, out=weight)
        weight **= style.glaze_body_power
    np.minimum(.99, weight, out=weight)
    if scale < 1:
        ink = ink.resize(CANVAS_SIZE, Image.Resampling.BICUBIC)
        opacity = np.asarray(Image.fromarray(weight).resize(CANVAS_SIZE))
    else:
        opacity = weight
    if paper is None:
        paper = _paper(np.random.default_rng(style.seed))
    rng = np.random.default_rng(style.seed+1)
    for top in range(0, CANVAS_SIZE[1], PAPER_ROWS):
        band = opacity[top:top+PAPER_ROWS]
        if scale < 1:
            band = band * (.94 + .06*rng.random(band.shape, dtype=np.float32))
        mask = Image.fromarray(np.clip(band*255, 0, 255).astype('B'))
        box = (0, top, CANVAS_SIZE[0], top+len(band))
        paper.paste(ink.crop(box), box, mask)
    return paper
