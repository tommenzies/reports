"""Decor layer for Verde #1505, "Bay light": original art, plants and soft furnishings along the walkthrough and in the
stills. Rental-friendly: frames hang on picture hooks or adhesive strips, plants and baskets stand on the floor or on
furniture tops, cushions and throws are loose. Reuses the 402 decor helpers (enhance/decor.py) and the 1208 soft-goods
and plant helpers (enhance/furniture_v1208.py).
  Art (all procedurally painted here, no existing artwork copied): a large abstract seascape canvas over the Togo
  (the 'Print (living)' spot), a vintage-style travel print of a generic Bay suspension bridge on the kitchen's north
  wall, three botanical line drawings over the sleeper sofa in bedroom 2, a soft horizon study over the bed.
  Plants: the olive tree (rebuilt in a chalk stoneware pot), a fiddle-leaf fig in a seagrass basket in the dining
  corner, a trailing golden pothos on the living-room desk.
  Soft goods: Togo cushions and throw recoloured navy, oat and one ochre accent; euro shams, lumbar and a navy waffle
  throw on the bed; cushions and a throw on the sleeper sofa; a rattan basket of throws by the Togo.
  Objects: books and a speckled stoneware vase of dried grasses on the footstool tray, books on the nightstands and desk.
  Lamps: the table, floor and pendant lights are warmed to about 2700 K.
Everything goes in collection 'Decor'. Textures are generated with PIL into textures/decor_v1505/.
Run as plain python to (re)generate them:  python decor_v1505.py [names]"""
import math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
try:
    import bpy, bmesh
    from mathutils import Vector, noise as mnoise
    from enhance import util
    from enhance import decor as d4
    from enhance import furniture as f4
    from enhance import furniture_v1208 as fu
except ImportError:   # plain python: texture generation only
    bpy = None
    import importlib.util as _iu
    _s = _iu.spec_from_file_location('d4', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'decor.py'))
    d4 = _iu.module_from_spec(_s); _s.loader.exec_module(d4)

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.normpath(os.path.join(HERE, '..', '..', 'textures', 'decor_v1505'))
noise, paper = d4.noise, d4.paper
C = None

NAVY = (0.10, 0.15, 0.24); BAY = (0.45, 0.53, 0.58); CHALK = (0.93, 0.92, 0.88); SAND = (0.84, 0.76, 0.62); OCHRE = (0.80, 0.58, 0.22)

def _u8(a): return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
def _grid(W, H): return np.linspace(0, 1, H)[:, None], np.linspace(0, 1, W)[None, :]
def _font(names, size):
    for d in ('/usr/share/fonts/truetype/dejavu/', '/usr/share/fonts/truetype/liberation/', '/usr/share/fonts/truetype/freefont/', '/usr/share/fonts/truetype/crosextra/'):
        for n in names:
            if os.path.exists(d + n): return ImageFont.truetype(d + n, size)
    return d4.font(size)

# ------------------------------------------------------------------ painting toolkit
def _stroke_mask(L, Wd, rng, dry=0.4):
    """A single brush stroke as an 'L' image (length L, width Wd px): rounded loaded head, width tapering toward the
    tail, bristle streaks along it and a dry-brush break-up where the paint runs out."""
    L, Wd = max(6, int(L)), max(4, int(Wd))
    y = np.linspace(-1, 1, Wd)[:, None]; x = np.linspace(0, 1, L)[None, :]
    wob = np.interp(np.linspace(0, 1, L), np.linspace(0, 1, 7), rng.uniform(0.85, 1.05, 7))[None, :]
    prof = np.clip(np.sin(np.pi * np.clip(x, 0, 1) ** 0.55), 0, 1) ** 0.35 * (1 - 0.35 * x) * wob
    body = np.clip((prof - np.abs(y)) / 0.18, 0, 1)
    br = rng.random(Wd); br = np.convolve(br, np.ones(3) / 3, 'same')[:, None]
    load = np.clip(1.15 - x * (0.6 + dry) - (1 - br) * x * 1.4 * dry, 0, 1)        # paint runs out bristle by bristle
    streak = 0.6 + 0.4 * br
    m = body * load * streak
    im = Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8))
    return im.filter(ImageFilter.GaussianBlur(0.7))

def _paint(img, rng, n, yband, col_fn, len_rng, wid_rng, alpha=(0.35, 0.8), tilt=3.0, dry=0.4, xr=(-0.1, 1.0)):
    """Lay n strokes on an RGB float image (H, W, 3) inside the vertical band yband (fractions)."""
    H, W = img.shape[:2]
    pil = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).convert('RGBA')
    for _ in range(n):
        L = rng.uniform(*len_rng) * W; Wd = rng.uniform(*wid_rng) * H
        m = _stroke_mask(L, Wd, rng, dry).rotate(rng.uniform(-tilt, tilt), expand=True, resample=Image.BILINEAR)
        a = rng.uniform(*alpha); m = m.point(lambda v, a=a: int(v * a))
        yy = rng.uniform(*yband); xx = rng.uniform(*xr)
        c = col_fn(yy, xx, rng)
        layer = Image.new('RGBA', m.size, tuple(int(255 * max(0, min(1, v))) for v in c) + (0,)); layer.putalpha(m)
        pil.alpha_composite(layer, (int(xx * W), int(yy * H - m.size[1] / 2)))
    return np.asarray(pil.convert('RGB'), np.float32) / 255

def _canvas_weave(img, seed, k=0.035):
    H, W = img.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    w = (np.sin(xx * 1.7) * 0.5 + 0.5) * (np.sin(yy * 1.7 + 1.3) * 0.5 + 0.5)
    return img * (1 - k + k * 1.6 * w)[..., None] + np.random.default_rng(seed).normal(0, 0.008, (H, W, 1))

def _lerp(a, b, t): return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))

# ------------------------------------------------------------------ artworks (original, procedurally painted)
def seascape(W=2000, H=1500, seed=505):
    """Large abstract seascape (1.2 x 0.9 m canvas): a pale sky of broad strokes with a sand-warm glow low on the left,
    a crisp navy horizon, bands of deep navy, Bay blue and sea-glass grey dragged in horizontal strokes, chalk surf,
    and a sand shore laid on with a knife at the bottom left."""
    rng = np.random.default_rng(seed); y, x = _grid(W, H)
    hor = 0.47 + 0.008 * (d4.noise1d(W, seed, base=4, octaves=4)[None, :] - 0.5)
    shore = 0.80 - 0.10 * x + 0.035 * np.sin(x * 5.0 + 0.6) + 0.015 * (d4.noise1d(W, seed + 1, base=6, octaves=5)[None, :] - 0.5)
    sky_top, sky_low, glow = np.array([0.66, 0.73, 0.77]), np.array([0.90, 0.89, 0.85]), np.array([0.93, 0.80, 0.60])
    t = np.clip(y / hor, 0, 1)[..., None]
    img = sky_top * (1 - t) + sky_low * t
    g = np.exp(-(((x - 0.22) / 0.30) ** 2 + ((y - hor + 0.03) / 0.07) ** 2))[..., None]
    img = img * (1 - 0.55 * g) + glow * 0.55 * g
    sea = [(0.0, np.array([0.07, 0.11, 0.19])), (0.18, np.array([0.14, 0.22, 0.32])), (0.45, np.array([0.30, 0.41, 0.47])),
           (0.75, np.array([0.52, 0.60, 0.60])), (1.0, np.array([0.70, 0.74, 0.70]))]
    s = np.clip((y - hor) / np.maximum(shore - hor, 0.05), 0, 1)
    seac = np.zeros_like(img)
    for (a, ca), (b, cb) in zip(sea, sea[1:]):
        m = ((s >= a) & (s <= b))[..., None]; tt = ((s - a) / (b - a))[..., None]
        seac = np.where(m, ca * (1 - tt) + cb * tt, seac)
    img = np.where((y > hor)[..., None], seac, img)
    sand = np.array([0.82, 0.72, 0.56])
    img = np.where((y > shore)[..., None], sand * (0.95 + 0.08 * (y - shore)[..., None] / 0.2), img)
    def sky_col(yy, xx, r):
        tt = min(1, yy / 0.47); c = _lerp((0.62, 0.70, 0.75), (0.93, 0.92, 0.88), tt)
        if r.random() < 0.25: c = _lerp(c, (0.95, 0.84, 0.66), 0.6 * math.exp(-((xx - 0.2) / 0.35) ** 2))
        return tuple(v * r.uniform(0.95, 1.05) for v in c)
    img = _paint(img, rng, 260, (0.02, 0.44), sky_col, (0.12, 0.45), (0.02, 0.06), (0.25, 0.6), tilt=2.5, dry=0.6)
    def sea_col(yy, xx, r):
        sh = 0.80 - 0.10 * xx + 0.035 * math.sin(xx * 5 + 0.6); ss = max(0, min(1, (yy - 0.47) / max(0.05, sh - 0.47)))
        k = min(len(sea) - 2, int(ss * 4)); c = sea[k][1] * (1 - (ss * 4 - k)) + sea[k + 1][1] * (ss * 4 - k)
        if r.random() < 0.18: c = np.array([0.88, 0.90, 0.87])            # chalk surf / glints
        elif r.random() < 0.10: c = np.array([0.05, 0.08, 0.15])
        return tuple(c * r.uniform(0.92, 1.08))
    img = _paint(img, rng, 520, (0.48, 0.80), sea_col, (0.05, 0.30), (0.008, 0.035), (0.35, 0.85), tilt=1.5, dry=0.7)
    # crisp horizon: a dark knife line, broken in places
    hl = np.exp(-((y - hor) / 0.0035) ** 2) * (d4.noise1d(W, seed + 7, base=10, octaves=4)[None, :] > 0.25)
    img = img * (1 - 0.7 * hl[..., None]) + np.array([0.06, 0.09, 0.16]) * 0.7 * hl[..., None]
    # surf line along the shore, then the knife-laid sand
    sl = np.exp(-((y - shore + 0.006) / 0.006) ** 2) * (0.5 + 0.5 * noise(H, W, seed + 3, base=20, octaves=3))
    img = img * (1 - sl[..., None]) + np.array([0.95, 0.95, 0.92]) * sl[..., None]
    def sand_col(yy, xx, r):
        c = _lerp((0.80, 0.70, 0.54), (0.90, 0.84, 0.72), r.random())
        if r.random() < 0.12: c = (0.86, 0.66, 0.36)                     # ochre streaks in the sand
        return c
    img = _paint(img, rng, 120, (0.83, 0.99), sand_col, (0.06, 0.22), (0.02, 0.05), (0.5, 0.9), tilt=6, dry=0.2, xr=(-0.05, 0.55))
    img = np.where((y > shore + 0.01)[..., None] | (y < shore - 0.012)[..., None], img, img)
    img = _canvas_weave(img, seed)
    return _u8(img).filter(ImageFilter.GaussianBlur(0.6))

def horizon_study(W=2000, H=1000, seed=515):
    """Quiet horizon study for over the bed: misty blue-grey sky, a thin sand line, a navy sea fading toward the edge."""
    rng = np.random.default_rng(seed); y, x = _grid(W, H)
    hor = 0.58
    img = np.where((y < hor)[..., None], np.array([0.78, 0.81, 0.82]) * (1 - 0.15 * (1 - y / hor))[..., None] + np.array([0.08, 0.06, 0.03]) * (y / hor)[..., None],
                   np.array([0.16, 0.23, 0.32]) * (1 - 0.35 * ((y - hor) / (1 - hor)))[..., None] + np.array([0.05, 0.06, 0.06]) * ((y - hor) / (1 - hor))[..., None])
    img = np.broadcast_to(img, (H, W, 3)).copy()
    def c1(yy, xx, r):
        k = r.uniform(0.95, 1.04); return tuple(v * k for v in ((0.72, 0.76, 0.78) if r.random() < 0.4 else (0.86, 0.86, 0.84) if yy < 0.45 else (0.90, 0.85, 0.76)))
    img = _paint(img, rng, 120, (0.03, 0.55), c1, (0.2, 0.6), (0.03, 0.08), (0.15, 0.35), tilt=1.0, dry=0.8)
    def c2(yy, xx, r):
        k = r.uniform(0.88, 1.1); return tuple(v * k for v in ((0.09, 0.14, 0.22) if r.random() > 0.3 else (0.26, 0.35, 0.43) if r.random() > 0.25 else (0.60, 0.66, 0.70)))
    img = _paint(img, rng, 220, (0.60, 0.98), c2, (0.08, 0.4), (0.012, 0.035), (0.3, 0.7), tilt=0.8, dry=0.7)
    band = np.exp(-((y - hor + 0.006) / 0.010) ** 2) * (0.7 + 0.3 * d4.noise1d(W, seed, base=8, octaves=3)[None, :])
    img = img * (1 - band[..., None]) + np.array([0.86, 0.74, 0.54]) * band[..., None]
    img = _canvas_weave(img, seed, 0.03)
    out = Image.new('RGB', (W, H), (240, 236, 226)); m = int(0.06 * H)
    out.paste(_u8(img).filter(ImageFilter.GaussianBlur(0.6)).crop((m, m, W - m, H - m)), (m, m))
    return paper(out, seed, grain=0.02, mottle=0.03)

def bay_bridge(W=1200, H=1800, seed=525):
    """Vintage-style travel print of a generic suspension bridge across the Bay (original composition): a big pale sun,
    blue-grey hills, X-braced towers and a sweeping main cable, a navy bay with a sailboat and a ferry, period lettering,
    faded inks with a faint halftone on cream stock."""
    S = 2; w, h = W * S, H * S
    cream, navy, bay, sand, ochre, chalk = (238, 228, 206), (30, 42, 64), (112, 136, 150), (222, 196, 150), (206, 150, 64), (244, 238, 224)
    im = Image.new('RGB', (w, h), cream); d = ImageDraw.Draw(im)
    top, low = np.array([150, 176, 188]), np.array([236, 214, 172])
    sky_b = int(0.66 * h)
    for j in range(int(0.12 * h), sky_b):        # sky gradient in flat bands (screen-print look)
        t = (j - 0.12 * h) / (sky_b - 0.12 * h); t = math.floor(t * 9) / 9
        d.line([(0, j), (w, j)], fill=tuple(int(v) for v in top * (1 - t) + low * t))
    r0 = 0.24 * w; cx, cy = 0.62 * w, 0.50 * h
    d.ellipse([cx - r0, cy - r0, cx + r0, cy + r0], fill=(242, 222, 176))
    # far hills
    xs = np.linspace(0, w, 200)
    hill = sky_b - (0.035 * h + 0.03 * h * np.sin(xs / w * 5.2 + 1.0) + 0.012 * h * np.sin(xs / w * 17))
    d.polygon([(0, sky_b)] + list(zip(xs, hill)) + [(w, sky_b)], fill=(124, 146, 158))
    hill2 = sky_b - (0.012 * h + 0.012 * h * np.sin(xs / w * 9 + 2.0))
    d.polygon([(0, sky_b)] + list(zip(xs, hill2)) + [(w, sky_b)], fill=(96, 118, 132))
    # bridge: two towers, main span between, side spans to the edges
    deck = 0.70 * h; ttop = 0.34 * h; T = [0.30 * w, 0.82 * w]; tw = 0.022 * w
    d.rectangle([0, deck - 0.010 * h, w, deck + 0.014 * h], fill=navy)            # deck + truss band
    for k in range(0, int(w / (0.018 * w)) + 1):
        px = k * 0.018 * w; d.line([(px, deck + 0.012 * h), (px + 0.009 * w, deck - 0.008 * h)], fill=bay, width=max(1, int(0.002 * w)))
    for tx in T:
        for s_ in (-1, 1): d.rectangle([tx + s_ * tw - tw * 0.45, ttop, tx + s_ * tw + tw * 0.45, deck + 0.06 * h], fill=navy)
        for k in range(4):                                                         # X-bracing between the legs
            z0 = ttop + 0.02 * h + k * (deck - ttop - 0.04 * h) / 4; z1 = z0 + (deck - ttop - 0.04 * h) / 4
            d.line([(tx - tw, z0), (tx + tw, z1)], fill=navy, width=int(0.005 * w)); d.line([(tx + tw, z0), (tx - tw, z1)], fill=navy, width=int(0.005 * w))
        d.rectangle([tx - tw * 1.5, ttop - 0.008 * h, tx + tw * 1.5, ttop + 0.004 * h], fill=navy)
    def cable(xa, ya, xb, yb, sag, n=80):
        return [(xa + (xb - xa) * t, ya + (yb - ya) * t + sag * 4 * t * (1 - t)) for t in np.linspace(0, 1, n)]
    main = cable(T[0], ttop, T[1], ttop, deck - ttop - 0.025 * h)
    left = cable(-0.05 * w, deck - 0.03 * h, T[0], ttop, 0.05 * h); right = cable(T[1], ttop, w * 1.05, deck - 0.05 * h, 0.04 * h)
    for pts in (main, left, right): d.line(pts, fill=navy, width=int(0.006 * w), joint='curve')
    for pts in (main, left, right):
        for k in range(2, len(pts) - 2, 3):
            px, py = pts[k]
            if py < deck - 0.012 * h: d.line([(px, py), (px, deck - 0.01 * h)], fill=navy, width=max(1, int(0.0018 * w)))
    # water
    d.rectangle([0, deck + 0.014 * h, w, 0.90 * h], fill=navy)
    rng = np.random.default_rng(seed)
    for k in range(34):
        yy = deck + 0.03 * h + k * 0.0055 * h * (1 + k * 0.06)
        if yy > 0.893 * h: break
        x0 = rng.uniform(-0.1, 0.9) * w; L = rng.uniform(0.05, 0.3) * w
        d.line([(x0, yy), (x0 + L, yy)], fill=(64, 86, 112) if k % 3 else (150, 170, 180), width=int(0.003 * w))
    for tx in T:   # tower reflections
        d.rectangle([tx - tw * 1.6, deck + 0.02 * h, tx + tw * 1.6, deck + 0.10 * h], fill=(44, 60, 86))
    bx, by = 0.16 * w, 0.82 * h   # sailboat
    d.polygon([(bx, by), (bx + 0.11 * w, by), (bx + 0.095 * w, by + 0.016 * h), (bx + 0.012 * w, by + 0.016 * h)], fill=chalk)
    d.polygon([(bx + 0.055 * w, by - 0.004 * h), (bx + 0.055 * w, by - 0.12 * h), (bx + 0.115 * w, by - 0.006 * h)], fill=chalk)
    d.polygon([(bx + 0.05 * w, by - 0.006 * h), (bx + 0.05 * w, by - 0.09 * h), (bx + 0.008 * w, by - 0.008 * h)], fill=ochre)
    fx, fy = 0.62 * w, 0.785 * h  # ferry
    d.polygon([(fx, fy), (fx + 0.20 * w, fy), (fx + 0.185 * w, fy + 0.014 * h), (fx + 0.012 * w, fy + 0.014 * h)], fill=chalk)
    d.rectangle([fx + 0.04 * w, fy - 0.016 * h, fx + 0.15 * w, fy], fill=chalk)
    d.rectangle([fx + 0.07 * w, fy - 0.028 * h, fx + 0.12 * w, fy - 0.016 * h], fill=chalk)
    d.rectangle([fx + 0.09 * w, fy - 0.046 * h, fx + 0.105 * w, fy - 0.028 * h], fill=ochre)
    for k in range(6): d.rectangle([fx + (0.05 + k * 0.016) * w, fy - 0.011 * h, fx + (0.058 + k * 0.016) * w, fy - 0.005 * h], fill=navy)
    # lettering
    d.rectangle([0, 0, w, 0.12 * h], fill=navy)
    f1 = _font(['DejaVuSansCondensed-Bold.ttf', 'LiberationSans-Bold.ttf', 'DejaVuSans-Bold.ttf'], int(0.068 * h))
    t1 = 'SAN FRANCISCO'; tw_ = d.textlength(t1, font=f1); d.text(((w - tw_) / 2, 0.022 * h), t1, font=f1, fill=chalk)
    f2 = _font(['DejaVuSansCondensed-Bold.ttf', 'LiberationSans-Bold.ttf'], int(0.050 * h))
    t2 = 'THE BAY BRIDGE'; tw_ = d.textlength(t2, font=f2); d.text(((w - tw_) / 2, 0.915 * h), t2, font=f2, fill=navy)
    d.rectangle([0.08 * w, 0.905 * h, 0.92 * w, 0.908 * h], fill=ochre)
    im = im.resize((W, H), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32) / 255
    yy, xx = np.mgrid[0:H, 0:W]; dots = (np.sin(xx * 0.85) * np.sin(yy * 0.85) > 0.55)
    a = a * (1 - 0.05 * dots[..., None]) * (0.95 + 0.07 * noise(H, W, seed + 3, base=40, octaves=2))[..., None]
    a = a * 0.90 + 0.10 * np.array([0.95, 0.88, 0.74])   # faded, warm stock
    return paper(_u8(a), seed, grain=0.03, mottle=0.05)

def _botanical(W, H, seed, draw_fn, caption):
    S = 3; w, h = W * S, H * S
    im = Image.new('RGB', (w, h), (243, 238, 226)); d = ImageDraw.Draw(im)
    ink = (38, 40, 44); wash = Image.new('L', (w, h), 0); dw = ImageDraw.Draw(wash)
    draw_fn(d, dw, w, h, np.random.default_rng(seed), ink, int(2.2 * S))
    washc = Image.new('RGB', (w, h), (186, 198, 186)); im = Image.composite(washc, im, wash.filter(ImageFilter.GaussianBlur(3 * S)).point(lambda v: int(v * 0.35)))
    d = ImageDraw.Draw(im)
    draw_fn(d, None, w, h, np.random.default_rng(seed), ink, int(2.2 * S))   # redraw the ink over the wash
    f = _font(['LiberationSerif-Italic.ttf', 'FreeSerifItalic.ttf', 'DejaVuSerif.ttf'], int(0.032 * h)); tw = d.textlength(caption, font=f)
    d.text(((w - tw) / 2, 0.90 * h), caption, font=f, fill=(60, 60, 62))
    im = im.resize((W, H), Image.LANCZOS)
    return paper(im, seed, grain=0.02, mottle=0.03)

def _bez(p0, p1, p2, n=60):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0], (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in np.linspace(0, 1, n)]

def _fern(d, dw, w, h, rng, ink, lw):
    rach = _bez((0.52 * w, 0.86 * h), (0.40 * w, 0.50 * h), (0.55 * w, 0.10 * h), 90)
    for i in range(4, 86, 4):
        t = i / 90; cx, cy = rach[i]; tx, ty = rach[i + 2][0] - rach[i - 2][0], rach[i + 2][1] - rach[i - 2][1]; a = math.atan2(ty, tx)
        L = (0.30 * math.sin(math.pi * min(1, (t + 0.08) * 1.0)) + 0.02) * w * (1 - 0.5 * t)
        for s in (-1, 1):
            b = a + s * (1.25 - 0.25 * t); off = s * 0.012 * w
            ex, ey = cx + math.cos(b) * L, cy + math.sin(b) * L - 0.02 * h * (1 - t)
            mx_, my_ = (cx + ex) / 2 - math.sin(b) * 0.02 * w * s, (cy + ey) / 2 + math.cos(b) * 0.02 * w * s
            mid = _bez((cx, cy), (mx_, my_), (ex, ey), 24)
            wd = 0.020 * w * (1 - 0.4 * t)
            left = [(px - math.sin(b) * wd * math.sin(math.pi * min(1, k / 23 * 1.05)), py + math.cos(b) * wd * math.sin(math.pi * min(1, k / 23 * 1.05))) for k, (px, py) in enumerate(mid)]
            right = [(px + math.sin(b) * wd * math.sin(math.pi * min(1, k / 23 * 1.05)), py - math.cos(b) * wd * math.sin(math.pi * min(1, k / 23 * 1.05))) for k, (px, py) in enumerate(mid)]
            outline = left + right[::-1]
            if dw is not None: dw.polygon(outline, fill=255); continue
            d.line(outline + [outline[0]], fill=ink, width=lw, joint='curve')
            d.line(mid[:18], fill=ink, width=max(1, lw // 2))
            for k in range(3, 22, 3):   # teeth
                px, py = left[k]; d.line([(px, py), (px - math.sin(b) * 0.006 * w, py + math.cos(b) * 0.006 * w)], fill=ink, width=max(1, lw // 2))
    if dw is None: d.line(rach, fill=ink, width=int(lw * 1.6), joint='curve')

def _ginkgo(d, dw, w, h, rng, ink, lw):
    stem = _bez((0.50 * w, 0.88 * h), (0.47 * w, 0.55 * h), (0.58 * w, 0.20 * h), 80)
    if dw is None: d.line(stem, fill=ink, width=int(lw * 1.5), joint='curve')
    spots = [(0.12, -1, 0.17), (0.22, 1, 0.19), (0.34, -1, 0.21), (0.45, 1, 0.20), (0.56, -1, 0.18), (0.66, 1, 0.16), (0.76, -1, 0.14), (0.86, 1, 0.12), (0.97, 0, 0.13)]
    for t, s, size in spots:
        i = min(79, int(t * 79)); bx, by = stem[i]
        ang = -math.pi / 2 + s * rng.uniform(0.7, 1.1) + rng.uniform(-0.15, 0.15)
        pl = size * 0.55 * w; px, py = bx + math.cos(ang) * pl, by + math.sin(ang) * pl     # petiole tip = fan base
        R = size * w; spread = math.radians(rng.uniform(50, 62))
        pts = [(px, py)]
        for k in range(41):
            a = ang - spread + 2 * spread * k / 40
            notch = 1 - 0.16 * math.exp(-((k - 20) / 2.2) ** 2)
            wav = 1 + 0.02 * math.sin(k * 1.9 + t * 9)
            pts.append((px + math.cos(a) * R * notch * wav, py + math.sin(a) * R * notch * wav))
        if dw is not None: dw.polygon(pts, fill=255); continue
        d.line([(bx, by), (px, py)], fill=ink, width=lw)
        d.line(pts + [pts[0]], fill=ink, width=lw, joint='curve')
        for k in range(2, 40, 3):  # fan veins
            a = ang - spread + 2 * spread * k / 40; rr = R * (0.88 - 0.1 * math.exp(-((k - 20) / 2.2) ** 2))
            d.line([(px, py), (px + math.cos(a) * rr, py + math.sin(a) * rr)], fill=ink, width=max(1, lw // 3))

def _olive(d, dw, w, h, rng, ink, lw):
    br = _bez((0.30 * w, 0.88 * h), (0.62 * w, 0.58 * h), (0.52 * w, 0.12 * h), 90)
    tw = _bez(br[40], (0.30 * w, 0.40 * h), (0.24 * w, 0.24 * h), 50)
    for path, n0, n1, step in ((br, 4, 88, 5), (tw, 4, 48, 6)):
        if dw is None: d.line(path, fill=ink, width=int(lw * (1.5 if path is br else 1.1)), joint='curve')
        for i in range(n0, n1, step):
            cx, cy = path[i]; tx, ty = path[min(len(path) - 1, i + 2)][0] - path[i - 2][0], path[min(len(path) - 1, i + 2)][1] - path[i - 2][1]; a = math.atan2(ty, tx)
            for s in (-1, 1):
                b = a + s * rng.uniform(0.45, 0.8); L = rng.uniform(0.11, 0.16) * w; W_ = L * 0.16
                pts = []
                for k in range(25):
                    u = k / 24; r_ = W_ * math.sin(math.pi * u) ** 0.8
                    pts.append((cx + math.cos(b) * L * u - math.sin(b) * r_, cy + math.sin(b) * L * u + math.cos(b) * r_))
                for k in range(24, -1, -1):
                    u = k / 24; r_ = W_ * math.sin(math.pi * u) ** 0.8
                    pts.append((cx + math.cos(b) * L * u + math.sin(b) * r_, cy + math.sin(b) * L * u - math.cos(b) * r_))
                if dw is not None: dw.polygon(pts, fill=255); continue
                d.line(pts + [pts[0]], fill=ink, width=lw, joint='curve')
                d.line([(cx, cy), (cx + math.cos(b) * L * 0.8, cy + math.sin(b) * L * 0.8)], fill=ink, width=max(1, lw // 3))
    if dw is None:
        for (t, dx) in ((0.30, 0.04), (0.55, -0.05), (0.62, 0.05)):
            cx, cy = br[int(t * 89)]; ox, oy = cx + dx * w, cy + 0.03 * h; r = 0.018 * w
            d.line([(cx, cy), (ox, oy - r)], fill=ink, width=max(1, lw // 2))
            d.ellipse([ox - r * 0.8, oy - r, ox + r * 0.8, oy + r], outline=ink, width=lw)
            d.ellipse([ox - r * 0.25, oy - r * 0.6, ox - r * 0.05, oy - r * 0.3], fill=ink)

def bot_fern(): return _botanical(900, 1200, 601, _fern, 'Polystichum munitum')
def bot_ginkgo(): return _botanical(900, 1200, 602, _ginkgo, 'Ginkgo biloba')
def bot_olive(): return _botanical(900, 1200, 603, _olive, 'Olea europaea')

def pothos_leaf(W=256, H=320, seed=7):
    """Golden pothos leaf (RGBA): heart-shaped blade, glossy green with cream-yellow streaks; u across, v base->tip."""
    rng = np.random.default_rng(seed); v = np.linspace(0, 1, H)[:, None]; u = np.linspace(-1, 1, W)[None, :]
    half = 0.95 * np.sin(np.pi * np.clip(v, 0, 1) ** 0.62) ** 0.85
    heart = (v < 0.16) & (np.abs(u) < 0.22 * (1 - v / 0.16))     # notch at the petiole
    mask = ((np.abs(u) < half) & ~heart).astype(np.float32)
    mask = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0)), np.float32) / 255
    g = np.array([0.04, 0.16, 0.03]); light = np.array([0.10, 0.26, 0.05]); yel = np.array([0.62, 0.60, 0.22])
    streak = noise(H, W // 6, seed, base=5, octaves=4); streak = np.asarray(Image.fromarray(streak, 'F').resize((W, H), Image.BICUBIC))
    ang = np.arctan2(np.abs(u) + 1e-3, v + 0.1)
    st = np.clip((np.sin(ang * 34 + streak * 5) - 0.88) * 5, 0, 1) * np.clip((streak - 0.5) * 4, 0, 1) * 0.8
    mid = np.exp(-(u / 0.03) ** 2)
    col = g * (1 - mid[..., None] * 0.6) + light * mid[..., None] * 0.6
    col = col * (1 - st[..., None]) + yel * st[..., None]
    col *= (0.85 + 0.25 * noise(H, W, seed + 1, base=6, octaves=3))[..., None]
    rgba = np.concatenate([fu_srgb(col), mask[..., None]], -1)
    return Image.fromarray((np.clip(rgba, 0, 1) * 255).astype(np.uint8)[::-1], 'RGBA')

def fig_leaf(W=320, H=400, seed=9):
    """Fiddle-leaf fig leaf (RGB, for a mesh-shaped leaf): deep green, pale midrib and side veins, satin mottling."""
    v = np.linspace(0, 1, H)[:, None]; u = np.linspace(-1, 1, W)[None, :]
    base = np.array([0.03, 0.10, 0.025]); vein = np.array([0.20, 0.30, 0.12])
    mid = np.exp(-(u / 0.025) ** 2)
    side = np.zeros_like(mid)
    for k in range(9):
        vv = 0.08 + k * 0.10 + 0.35 * np.abs(u); side = np.maximum(side, np.exp(-((v - vv) * H / 3.0) ** 2) * (np.abs(u) > 0.02) * (np.abs(u) < 0.9))
    t = np.clip(mid + 0.5 * side, 0, 1)
    col = base * (1 - t[..., None]) + vein * t[..., None]
    col *= (0.85 + 0.3 * noise(H, W, seed, base=5, octaves=4))[..., None]
    return Image.fromarray((np.clip(fu_srgb(col), 0, 1) * 255).astype(np.uint8)[::-1])

def fu_srgb(a): return np.where(a <= 0.0031308, a * 12.92, 1.055 * np.power(np.clip(a, 0, 1), 1 / 2.4) - 0.055)

ART = dict(seascape=seascape, horizon_study=horizon_study, bay_bridge=bay_bridge, bot_fern=bot_fern, bot_ginkgo=bot_ginkgo, bot_olive=bot_olive)
PNG = dict(pothos_leaf=pothos_leaf, fig_leaf=fig_leaf)

def ensure(names=None, force=False):
    os.makedirs(TEX, exist_ok=True)
    for n in names or list(ART) + list(PNG):
        if n in ART:
            p = os.path.join(TEX, f'{n}.jpg')
            if force or not os.path.exists(p): ART[n]().convert('RGB').save(p, quality=88)
        else:
            p = os.path.join(TEX, f'{n}.png')
            if force or not os.path.exists(p): PNG[n]().save(p)

# ------------------------------------------------------------------ scene helpers
def wall_pt(a, b, along, by='x'):
    if by == 'x': return (along, a[1] + (b[1] - a[1]) * (along - a[0]) / (b[0] - a[0]))
    return (a[0] + (b[0] - a[0]) * (along - a[1]) / (b[1] - a[1]), along)

def hang(name, wall, along, zc, img, iw, ih, mat_w, style, canvas=False, by='x'):
    a, b, n = wall
    return d4.artwork(name, img, wall_pt(a, b, along, by), n, zc, iw, ih, mat_w, style, canvas)

def empty(name, x, y, rot, z=0.0):
    e = bpy.data.objects.new(name, None); C.objects.link(e); e.location = (x, y, z); e.rotation_euler = (0, 0, math.radians(rot)); return e

def soft(name, bm, m, parent, loc, rot=(0, 0, 0)):
    o = d4._obj(name, bm, [m], smooth=True); o.parent = parent; o.location = loc; o.rotation_euler = rot; return o

def recolour_linen(name, col):
    m = bpy.data.materials.get(name)
    if not m: return
    for n in m.node_tree.nodes:
        if n.type == 'VALTORGB':
            n.color_ramp.elements[0].color = (*[c * 0.86 for c in col], 1); n.color_ramp.elements[1].color = (*col, 1)

def impasto(name, strength=0.3):
    """Paint relief on a canvas: bump from the image's luminance plus fine canvas grain."""
    m = bpy.data.materials.get(name)
    if not m or any(n.type == 'BUMP' for n in m.node_tree.nodes): return
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; tx = next(n for n in nt.nodes if n.type == 'TEX_IMAGE')
    bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(tx.outputs['Color'], bw.inputs['Color'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength; bp.inputs['Distance'].default_value = 0.0015
    nt.links.new(bw.outputs['Val'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = 0.6; b.inputs['Coat Weight'].default_value = 0.15; b.inputs['Coat Roughness'].default_value = 0.35

def set_base(name, col):
    m = bpy.data.materials.get(name)
    if m: m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*col, 1)

# ------------------------------------------------------------------ plants
def olive(f, M):
    """Olive tree in a ribbed chalk stoneware pot: twin twisting trunks, an airy canopy of ~1400 narrow silver-green
    leaves, kept off the west wall and out of the north window reveal (1208's olive, re-fitted to this corner)."""
    x, y, hh = f['x'], f['y'], f.get('h', 1.9); R = f4.root('D15 Olive tree', x, y, 0); rnd = random.Random(15)
    pr, ph = 0.18, 0.42
    fu.pot('D15 Olive', R, pr, ph, M['pot_olive'], 0.0, M=M, ribs=20)
    f4.obj('D15 Olive mulch', f4.cylb(pr * 0.9, 0.012, 32, ph * 0.86 + 0.004), M['bark'], R)
    zs = ph * 0.86; zt = 1.12 * hh / 1.9
    xmin, ymax = 8.70 + 0.09 - x, 7.80 - y                      # west wall face, north window reveal
    cen = Vector((0.08, -0.06, zt + 0.3))
    trunks = []
    for s_, (dx, dy, ph_) in enumerate(((0.02, 0.0, 0.0), (-0.025, 0.02, 2.0))):
        pts = []
        for k in range(7):
            t = k / 6; zz = zs + (zt - zs) * t
            pts.append((dx + 0.035 * math.sin(t * 5 + ph_) + cen.x * 0.6 * t, dy + 0.03 * math.cos(t * 4 + ph_) + cen.y * 0.6 * t, zz))
        trunks.append(pts); f4.tube(f'D15 Olive trunk{s_}', pts, 0.024 - 0.005 * s_, M['bark'], R, kind='NURBS', res=3)
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); nl = 0
    for b in range(13):
        tr = trunks[b % 2]; p0 = Vector(tr[-1 - rnd.randint(0, 1)])
        az = 2 * math.pi * b / 13 + rnd.uniform(-0.3, 0.3); el = rnd.uniform(0.25, 0.95)
        dirv = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
        Lb = rnd.uniform(0.32, 0.48) * hh / 1.9
        p1 = p0 + dirv * Lb * 0.5 + Vector((0, 0, 0.05)); p2 = p0 + dirv * Lb
        for p in (p1, p2): p.x = max(p.x, xmin + 0.02); p.y = min(p.y, ymax - 0.02)
        f4.tube(f'D15 Olive branch{b}', [tuple(p0), tuple(p1), tuple(p2)], 0.008, M['bark'], R, kind='NURBS')
        for tw in range(6):
            q0 = p0.lerp(p2, 0.35 + 0.13 * tw); az2 = az + rnd.uniform(-1.2, 1.2); el2 = rnd.uniform(-0.3, 0.6)
            d2 = Vector((math.cos(az2) * math.cos(el2), math.sin(az2) * math.cos(el2), math.sin(el2))); Lt = rnd.uniform(0.14, 0.24)
            q1 = q0 + d2 * Lt; q1.x = max(q1.x, xmin); q1.y = min(q1.y, ymax)
            f4.tube(f'D15 Olive twig{b}_{tw}', [tuple(q0), tuple(q1)], 0.003, M['bark'], R)
            for i in range(18):
                u = 0.1 + 0.9 * i / 17; p = q0.lerp(q1, u); a = rnd.uniform(0, 2 * math.pi)
                side_ = (d2.cross(Vector((math.cos(a), math.sin(a), 0.3)))).normalized()
                fwd = (side_ * 0.8 + d2 * 0.5 + Vector((0, 0, rnd.uniform(-0.4, 0.2)))).normalized()
                sd = fwd.cross(Vector((0, 0, 1))); sd = sd.normalized() if sd.length > 1e-4 else Vector((1, 0, 0))
                L = rnd.uniform(0.055, 0.085); W_ = L * 0.2
                fu._leaf_quad(bm, uv, p, fwd, sd, L, W_, cup=0.3, droop=0.2, nu=2, nv=3, twist=rnd.uniform(-0.8, 0.8)); nl += 1
    f4.obj('D15 Olive leaves', bm, [M['olive']], R, smooth=True)
    return nl

def fig_leaf_mesh(M):
    """Shared fiddle-leaf mesh with UVs: violin-shaped blade, wavy margin, cupped along the midrib (~120 faces)."""
    me = bpy.data.meshes.get('decor15_fig_leaf')
    if me: return me
    L, W = 0.30, 0.20
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); nu, nv = 10, 6; rows = []
    for i in range(nu + 1):
        u = i / nu; half = W / 2 * (math.sin(math.pi * u ** 0.75) ** 0.8) * (1 - 0.16 * math.exp(-((u - 0.40) / 0.12) ** 2))
        row = []
        for j in range(-nv, nv + 1):
            v = j / nv; xx = v * half; yy = u * L
            zz = 0.02 * abs(v) ** 1.4 - 0.035 * u * u + 0.006 * math.sin(u * 19) * abs(v) ** 2
            row.append(bm.verts.new((xx, yy, zz)))
        rows.append(row)
    for i in range(nu):
        for j in range(2 * nv):
            fc = bm.faces.new((rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]))
            for l, (a, b) in zip(fc.loops, ((j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1))): l[uv].uv = (a / (2 * nv), b / nu)
    me = bpy.data.meshes.new('decor15_fig_leaf'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.materials.append(M['figleaf'])
    return me

def fig_tree(name, x, y, M, h=1.75, seed=11):
    """Fiddle-leaf fig in a seagrass belly basket: three stems, ~75 instanced leaves, larger toward the top."""
    rnd = random.Random(seed)
    d4.basket(f'{name} basket', x, y, 0.21, 0.38, M['seagrass'], flare=1.12)
    d4._cyl(f'Decor {name} soil', x, y, 0.32, 0.215, 0.02, M['soil'], verts=24)
    me = fig_leaf_mesh(M); k = 0
    for s in range(3):
        a = 2 * math.pi * s / 3 + 0.9; lean = rnd.uniform(0.05, 0.12); top = h * rnd.uniform(0.80, 1.0)
        bx, by = x + 0.04 * math.cos(a), y + 0.04 * math.sin(a)
        tx, ty = bx + lean * math.cos(a) * top, by + lean * math.sin(a) * top
        f4.tube(f'Decor {name} stem{s}', [(bx, by, 0.32), ((bx + tx) / 2 + 0.02, (by + ty) / 2, (0.32 + top) / 2), (tx, ty, top)], 0.011, M['twig'], None, kind='NURBS')
        n = 25
        for i in range(n):
            u = 0.22 + 0.78 * i / (n - 1); px, py, pz = bx + (tx - bx) * u, by + (ty - by) * u, 0.32 + (top - 0.32) * u
            o = bpy.data.objects.new(f'Decor {name} leaf{k}', me); C.objects.link(o); k += 1
            o.location = (px, py, pz); yaw = rnd.uniform(0, 2 * math.pi) + i * 2.4
            o.rotation_euler = (math.radians(rnd.uniform(-30, 20) + (25 if i >= n - 2 else 0)), math.radians(rnd.uniform(-15, 15)), yaw)
            sc = rnd.uniform(0.8, 1.1) * (0.75 + 0.45 * u); o.scale = (sc, sc, sc)

def pothos(name, x, y, z, M, seed=5, trail_dir=(1, 0)):
    """Golden pothos in a small speckled pot on a desk: a mound of heart-shaped leaves, and vines trailing over the
    desk edge in `trail_dir` and down its side."""
    rnd = random.Random(seed); R = f4.root(f'D15 {name}', x, y, 0, z)
    fu.pot(f'D15 {name}', R, 0.075, 0.12, M['pot_pothos'], 0.0, M=M)
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
    for k in range(16):                                         # mound of leaves on short petioles
        a = rnd.uniform(0, 2 * math.pi); r0 = rnd.uniform(0.0, 0.05); p = Vector((r0 * math.cos(a), r0 * math.sin(a), 0.11 + rnd.uniform(0.0, 0.06)))
        out = Vector((math.cos(a), math.sin(a), 0)); fwd = (out + Vector((0, 0, rnd.uniform(-0.1, 0.5)))).normalized()
        side = Vector((0, 0, 1)).cross(out).normalized(); L = rnd.uniform(0.07, 0.10)
        fu._leaf_quad(bm, uv, p, fwd, side, L, L * 0.75, cup=0.15, droop=0.25, nu=3, nv=4, twist=rnd.uniform(-0.4, 0.4))
    tx, ty = trail_dir
    for v in range(7):                                          # vines: over the edge, then down
        a = math.atan2(ty, tx) + rnd.uniform(-0.9, 0.9); reach = rnd.uniform(0.14, 0.22); drop = rnd.uniform(0.15, 0.62)
        ex, ey = reach * math.cos(a), reach * math.sin(a)
        pts = [(0, 0, 0.11), (ex * 0.5, ey * 0.5, 0.12), (ex, ey, 0.01), (ex * 1.08, ey * 1.08, -drop * 0.4), (ex * 1.1 + rnd.uniform(-0.03, 0.03), ey * 1.1, -drop)]
        f4.tube(f'D15 {name} vine{v}', pts, 0.0022, M['vine'], R, kind='NURBS')
        n = int(6 + drop * 14)
        for i in range(n):
            t = (i + 1) / (n + 1); seg = t * 4; j = min(3, int(seg)); fr = seg - j
            p0, p1 = Vector(pts[j]), Vector(pts[j + 1]); p = p0.lerp(p1, fr)
            dvec = (p1 - p0).normalized(); side = dvec.cross(Vector((0, 0, 1))); side = side.normalized() if side.length > 1e-3 else Vector((1, 0, 0))
            sgn = 1 if i % 2 else -1; out = (side * sgn + Vector((ex, ey, 0)).normalized() * 0.6).normalized()
            fwd = (out + Vector((0, 0, -0.3 + 0.3 * rnd.random()))).normalized(); sd = Vector((0, 0, 1)).cross(out).normalized()
            L = rnd.uniform(0.05, 0.08) * (1.1 - 0.4 * t)
            fu._leaf_quad(bm, uv, p, fwd, sd, L, L * 0.75, cup=0.12, droop=0.3, nu=3, nv=4, twist=rnd.uniform(-0.5, 0.5))
    f4.obj(f'D15 {name} leaves', bm, [M['pothos']], R, smooth=True)

def dried_vase(x, y, z, M, rot=0.0):
    """Speckled stoneware bud vase with a few stems of dried bunny-tail grass and a sprig of eucalyptus."""
    rnd = random.Random(4)
    prof = [(0, 0), (0.035, 0), (0.05, 0.012), (0.058, 0.05), (0.052, 0.10), (0.032, 0.14), (0.020, 0.16), (0.022, 0.175), (0.018, 0.175), (0.015, 0.16), (0, 0.15)]
    d4._lathe('Decor tray vase', prof, x, y, z, M['vase'], 40)
    for k in range(7):
        a = rnd.uniform(0, 2 * math.pi); tl = rnd.uniform(0.10, 0.38); L = rnd.uniform(0.20, 0.34)
        p0 = Vector((x, y, z + 0.14)); p1 = p0 + Vector((math.sin(tl) * math.cos(a) * L, math.sin(tl) * math.sin(a) * L, math.cos(tl) * L))
        mid = p0.lerp(p1, 0.5) + Vector((0, 0, 0.01))
        f4.tube(f'Decor grass stem{k}', [tuple(p0), tuple(mid), tuple(p1)], 0.0015, M['straw'], None, kind='NURBS')
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=0.012, location=tuple(p1))
        hd = bpy.context.active_object; hd.name = f'Decor grass head{k}'; util.put(hd, C); hd.scale = (0.8, 0.8, 1.7)
        hd.rotation_euler = (math.sin(a) * -tl, math.cos(a) * tl, 0); hd.data.materials.append(M['fluff'])
        for p in hd.data.polygons: p.use_smooth = True

# ------------------------------------------------------------------ entry
def apply(ctx):
    global C
    spec = ctx['spec']; ensure()
    C = util.coll('Decor'); d4.C = C; f4.C = C; f4.H = 2.80
    from enhance import furniture_v1505 as f15
    d4.ensure(d4.TEX, ['runner']); d4.MATS = d4.materials(); M = d4.MATS
    d4.TEX = TEX
    M['oak'] = f4.wood('f15_oak_x', (0.42, 0.29, 0.16), (0.60, 0.45, 0.28), 'X', 0.42, s=6.0, coat=0.12)   # pale oak frames
    fab = fu.fabric
    M.update(
        linen_navy=fab('decor15_linen_navy', (0.030, 0.045, 0.090), 450, 0.3, 0.5, 0.92, weave=300),
        linen_oat=fab('decor15_linen_oat', (0.60, 0.53, 0.42), 450, 0.3, 0.5, 0.92, weave=300),
        linen_bay=fab('decor15_linen_bay', (0.26, 0.33, 0.38), 450, 0.3, 0.5, 0.92, weave=300),
        linen_chalk=fab('decor15_linen_chalk', (0.80, 0.78, 0.72), 450, 0.3, 0.5, 0.92, weave=300),
        velvet_ochre=fab('decor15_velvet_ochre', (0.44, 0.245, 0.05), 600, 0.15, 0.7, 0.78),
        waffle_navy=fab('decor15_waffle_navy', (0.032, 0.046, 0.090), 220, 0.5, 0.5, 0.97, weave=140),
        knit_oat=d4._weave('decor15_knit_oat', (0.72, 0.66, 0.55), (0.48, 0.42, 0.33), scale=45.0, rough=1.0, bump=0.8),
        pot_olive=f15.stoneware('decor15_pot_chalk', (0.82, 0.80, 0.75), rough=0.6),
        pot_pothos=f15.stoneware('decor15_pot_sand', (0.62, 0.52, 0.38), rough=0.5),
        vase=f15.stoneware('decor15_vase_oat', (0.70, 0.64, 0.54), rough=0.6, density=0.75),
        soil=f4.P('decor15_soil', (0.07, 0.05, 0.035), 0.95, bump=(300, 0.5)),
        bark=f4.P('decor15_olive_bark', (0.22, 0.19, 0.15), 0.85, bump=(160, 0.6)),
        olive=f4.P('decor15_olive_leaf', (0.20, 0.26, 0.15), 0.55, sheen=0.4, spec=0.4),
        vine=f4.P('decor15_vine', (0.12, 0.22, 0.05), 0.5),
        straw=f4.P('decor15_straw', (0.55, 0.45, 0.28), 0.8),
        fluff=fab('decor15_bunnytail', (0.80, 0.74, 0.62), 300, 0.4, 1.0, 1.0),
        figleaf=fu.leaf_mat('decor15_fig_leaf', os.path.join(TEX, 'fig_leaf.png'), 0.35, 0.15, coat=0.35),
        pothos=fu.leaf_mat('decor15_pothos', os.path.join(TEX, 'pothos_leaf.png'), 0.35, 0.2, coat=0.3),
        book_n=d4._mat('decor15_book_navy', (0.04, 0.06, 0.11), 0.7), book_o=d4._mat('decor15_book_oat', (0.70, 0.64, 0.52), 0.7),
        book_b=d4._mat('decor15_book_bay', (0.30, 0.38, 0.43), 0.7), book_w=d4._mat('decor15_book_chalk', (0.85, 0.83, 0.78), 0.7),
        book_y=d4._mat('decor15_book_ochre', (0.62, 0.40, 0.12), 0.7),
        mug=f15.stoneware('decor15_mug', (0.86, 0.85, 0.80), rough=0.35),
    )
    F = {}
    for fr in spec['furniture']: F.setdefault(fr.get('label'), []).append(fr)
    done = []

    # ---- art (centre heights for the seated / standing eye; frames on picture hooks or adhesive strips)
    LIV_W = ((8.70, 4.305), (8.70, 7.851), (1, 0))          # west wall behind the Togo
    KIT_N = ((6.363, 4.305), (8.70, 4.305), (0, -1))        # kitchen's north wall (bedroom 2 behind), faces south
    BR2_W = ((5.355, 4.444), (5.355, 7.851), (1, 0))        # bedroom 2, over the sleeper sofa
    BR1_W = ((1.4595, 4.83), (1.4595, 7.851), (1, 0))       # bedroom 1, on the grasscloth over the bed
    util.hide('Print (living)_*', 'Print (bedroom 2)_*')
    hang('living seascape', LIV_W, 5.80, 1.33, 'seascape', 1.20, 0.90, 0.0, 'float', canvas=True, by='y')
    impasto('decor_art_seascape', 0.35)
    hang('kitchen bay bridge', KIT_N, 7.55, 1.52, 'bay_bridge', 0.50, 0.75, 0.065, 'oak')
    for k, (img, dy) in enumerate((('bot_fern', -0.48), ('bot_ginkgo', 0.0), ('bot_olive', 0.48))):
        hang(f'br2 {img}', BR2_W, 6.27 + dy, 1.36, img, 0.27, 0.36, 0.05, 'oak', by='y')
    hang('br1 horizon', BR1_W, 6.345, 1.74, 'horizon_study', 1.22, 0.61, 0.0, 'oak', by='y')
    impasto('decor_art_horizon_study', 0.2)
    done.append('art')

    # ---- plants
    if F.get('Olive tree'): util.hide('Olive tree_*'); olive(F['Olive tree'][0], M); done.append('olive')
    fig_tree('fig', 11.30, 1.26, M, 1.75)
    dk = (F.get('Desk 2') or [None])[0]
    if dk: pothos('Pothos', dk['x'] + 0.43, dk['y'] + 0.16, dk.get('h', 0.75), M, trail_dir=(1, 0.15))
    done.append('fig, pothos')

    # ---- Togo: navy, oat and ochre cushions, navy knit throw, footstool tray styling
    recolour_linen('togo_cushion_rust', (0.42, 0.235, 0.05))     # the ochre accent
    recolour_linen('togo_cushion_oat', (0.035, 0.050, 0.10))    # navy
    recolour_linen('togo_cushion_sage', (0.66, 0.60, 0.49))     # oat lumbar
    m = bpy.data.materials.get('togo_knit')
    if m:
        for n in m.node_tree.nodes:
            if n.type == 'VALTORGB': n.color_ramp.elements[0].color = (0.012, 0.018, 0.036, 1); n.color_ramp.elements[1].color = (0.055, 0.080, 0.145, 1)
    set_base('togo_book_b', (0.04, 0.06, 0.11)); set_base('togo_book_a', (0.72, 0.66, 0.55))
    jar = bpy.data.objects.get('Togo candle jar')
    if jar:
        util.hide('Togo candle jar', 'Togo candle wax')
        dried_vase(jar.location.x, jar.location.y, jar.location.z, M)
    done.append('togo styling')
    # rattan basket of throws at the north end of the west settee
    bx, by_ = 9.0, 6.99
    d4.basket('throw basket', bx, by_, 0.17, 0.34, M['basket'])
    d4.bunched_throw('Decor throw oat', bx, by_, 0.35, 0.165, M['knit_oat'], 0.45, 0.0)
    d4.draped_flap('Decor throw fold', bx, by_, 0.34, 0.185, math.radians(-30), 0.22, 0.20, M['knit_oat'])
    d4.draped_flap('Decor throw navy', bx, by_, 0.355, 0.185, math.radians(-110), 0.26, 0.14, M['waffle_navy'])

    # ---- bedroom 1: euro shams, an ochre lumbar, a navy waffle throw across the foot of the bed
    bf = next((f for f in spec['furniture'] if f.get('type') == 'bed'), None)
    if bf:
        Bd = empty('Decor bed styling', bf['x'], bf['y'], bf.get('rot', 0)); d = bf['d']; mt = 0.54; hf = d / 2 - 0.09
        pe = bpy.data.objects.get('F15 bed pillows')
        if pe: pe.location.y -= 0.13; pe.location.z += 0.01
        for k, sx in enumerate((-1, 1)):
            soft(f'Decor euro sham{k}', fu.cushion_bm(0.64, 0.64, 0.17, 0.3, 0.6, 0.4, seed=k + 9, wob=0.05), M['linen_bay'], Bd,
                 (sx * 0.355, hf - 0.10, mt + 0.36), (math.radians(76), 0, math.radians(-sx * 1.5)))
        soft('Decor lumbar', fu.cushion_bm(0.56, 0.30, 0.13, 0.3, 0.6, 0.45, seed=4.4, wob=0.05), M['velvet_ochre'], Bd,
             (0.0, hf - 0.63, mt + 0.19), (math.radians(62), 0, math.radians(2)))
        o = soft('Decor bed throw', fu.sheet_bm(1.82, 0.50, mt + 0.095, 0.30, 0.088, 46, 10, (1, 1, 0, 0), 0.010, 5.5, 0.012), M['waffle_navy'], Bd,
                 (0, -d / 2 + 0.38, 0))
        fu.solidify(o, 0.014)
        done.append('bed')
    for k, ns in enumerate(f for f in spec['furniture'] if f.get('type') == 'nightstand'):
        d4.book_stack(ns['x'] + (0.01 if k else -0.01), ns['y'] + 0.01, ns.get('h', 0.6) - 0.20 + 0.0145, 90 + 4 - 9 * k,
                      [(0.24, 0.17, 0.03, ('book_w', 'book_n')[k]), (0.21, 0.15, 0.022, ('book_b', 'book_o')[k])], f'nightstand{k} book')

    # ---- bedroom 2: cushions and a throw on the sleeper sofa
    sf = next((f for f in spec['furniture'] if f.get('type') == 'sofa'), None)
    if sf:
        S = empty('Decor sofa styling', sf['x'], sf['y'], sf.get('rot', 0)); w, d = sf['w'], sf['d']; seat = 0.13 + 0.22 + 0.15
        for k, (sx, m, sz) in enumerate(((-1, M['linen_navy'], 0.46), (1, M['linen_oat'], 0.46), (-0.55, M['linen_chalk'], 0.40))):
            soft(f'Decor sofa cushion{k}', fu.cushion_bm(sz, sz, 0.15, 0.3, 0.6, 0.45, seed=k * 1.7, wob=0.05), m, S,
                 (sx * (w / 2 - 0.15 - sz / 2 - 0.03), d / 2 - 0.30 - 0.06 * (k == 2), seat + sz / 2 - 0.02), (math.radians(72 - 6 * k), 0, math.radians(8 - 9 * k)))
        o = soft('Decor sofa throw', fu.sheet_bm(0.17, 0.50, 0.13 + 0.50 + 0.012, 0.36, 0.05, 14, 20, (1, 0, 0, 0), 0.012, 7.7, 0.006), M['knit_oat'], S,
                 (-(w / 2 - 0.075), -0.08, 0))
        fu.solidify(o, 0.012)
        done.append('sofa')

    # ---- living-room desk: a stack of books and a stoneware mug beside the laptop
    if dk:
        x0, y0, z0 = dk['x'], dk['y'], dk.get('h', 0.75)
        zz = d4.book_stack(x0 - 0.44, y0 + 0.02, z0, 3, [(0.26, 0.20, 0.032, 'book_o'), (0.23, 0.17, 0.026, 'book_n'), (0.20, 0.15, 0.02, 'book_y')], 'desk book')
        d4._lathe('Decor desk mug', [(0, 0), (0.038, 0), (0.042, 0.006), (0.044, 0.09), (0.040, 0.092), (0.038, 0.088), (0.036, 0.012), (0, 0.012)], x0 + 0.27, y0 - 0.12, z0, M['mug'], 32)
        d4._cyl('Decor desk coffee', x0 + 0.27, y0 - 0.12, z0 + 0.07, 0.0365, 0.002, f4.P('decor15_coffee', (0.06, 0.03, 0.015), 0.05), 24)

    # ---- warm the lamps to about 2700 K
    for n, wv in (('Lamp (south)_L', 14), ('Lamp (north)_L', 14), ('Floor lamp_L', 32), ('Plug-in pendant_L', 34)):
        o = bpy.data.objects.get(n)
        if o and o.type == 'LIGHT': o.data.color = (1.0, 0.64, 0.36); o.data.energy = wv
    print('decor_v1505:', ', '.join(done), flush=True)

if __name__ == '__main__':
    import sys
    ensure(sys.argv[1].split(',') if len(sys.argv) > 1 else None, force=True); print('wrote', TEX)
