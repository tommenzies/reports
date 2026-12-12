"""Decor layer for Verde #1208: original framed art and rental-friendly accessories along the walkthrough and in the stills.
Frames hang on small picture hooks or adhesive strips, or lean on furniture; rugs, baskets and cushions are loose; the lounge
sheers hang from no-drill tension rods inside the window reveals. Reuses the 402 decor helpers (enhance/decor.py).
Everything goes in collection 'Decor'. Artwork textures are generated with PIL into textures/decor_v1208/.
Run as plain python to (re)generate the textures:  python decor_v1208.py [names]"""
import math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
try:
    import bpy, bmesh
    from mathutils import Vector, noise as mnoise
    from enhance import util
    from enhance import decor as d4
    from enhance import furniture_v1208 as fu
except ImportError:   # plain python: texture generation only
    bpy = None
    import importlib.util as _iu
    _s = _iu.spec_from_file_location('d4', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'decor.py'))
    d4 = _iu.module_from_spec(_s); _s.loader.exec_module(d4)

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.normpath(os.path.join(HERE, '..', '..', 'textures', 'decor_v1208'))
noise, paper, PAL = d4.noise, d4.paper, d4.PAL
C = None

def _u8(a): return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
def _grid(W, H): return np.linspace(0, 1, H)[:, None], np.linspace(0, 1, W)[None, :]

# ------------------------------------------------------------------ artworks (all original, procedurally drawn)
def bay_fog(W=1800, H=900, seed=101):
    """Wide abstract seascape: soft horizontal bands of fog and water, a low warm light on the horizon, brushy texture."""
    y, x = _grid(W, H)
    stops = [(0.0, (0.70, 0.73, 0.74)), (0.30, (0.84, 0.83, 0.79)), (0.47, (0.93, 0.86, 0.74)), (0.52, (0.62, 0.66, 0.67)),
             (0.62, (0.42, 0.49, 0.52)), (0.80, (0.27, 0.33, 0.37)), (1.0, (0.20, 0.24, 0.27))]
    ys = np.array([s[0] for s in stops]); cs = np.array([s[1] for s in stops])
    wob = (noise(H, W // 4, seed, base=3, octaves=4) - 0.5)
    wob = np.asarray(Image.fromarray(wob.astype(np.float32), 'F').resize((W, H), Image.BICUBIC)) * 0.05
    yy = np.clip(y + wob, 0, 1)
    img = np.stack([np.interp(yy, ys, cs[:, k]) for k in range(3)], -1)
    streak = noise(H, W // 12, seed + 1, base=6, octaves=5); streak = np.asarray(Image.fromarray(streak, 'F').resize((W, H), Image.BICUBIC))
    img *= (0.94 + 0.10 * streak)[..., None]
    glow = np.exp(-(((x - 0.36) / 0.22) ** 2 + ((y - 0.49) / 0.035) ** 2))[..., None]
    img += glow * np.array([0.12, 0.07, 0.02])
    for k in range(9):   # brushed highlight strokes on the water
        rng = np.random.default_rng(seed + 10 + k); cy = rng.uniform(0.55, 0.92); cx = rng.uniform(0.1, 0.9); L = rng.uniform(0.05, 0.22)
        m = np.exp(-(((x - cx) / L) ** 2 + ((y - cy) / 0.004) ** 2))[..., None]; img += m * 0.10
    weave = (np.sin(np.arange(W)[None, :] * 2.1) * np.sin(np.arange(H)[:, None] * 2.1)) * 0.015
    img = img + weave[..., None] + np.random.default_rng(seed).normal(0, 0.01, (H, W, 1))
    return _u8(img).filter(ImageFilter.GaussianBlur(0.7))

def cypress(W=900, H=1260, seed=111):
    """Ink-wash study of a wind-bent coastal cypress on a headland, warm paper, one ochre accent."""
    S = 2; w, h = W * S, H * S; rng = np.random.default_rng(seed)
    y, x = _grid(w, h)
    ink = np.zeros((h, w), np.float32)
    # headland: a soft wash rising left to right
    ridge = 0.80 - 0.10 * x - 0.03 * np.sin(x * 7) + 0.02 * (noise(1, w, seed, base=6, octaves=4)[0][None, :] - 0.5)
    ink = np.maximum(ink, (y > ridge) * (0.35 + 0.25 * noise(h, w, seed + 1, base=5, octaves=5)))
    # trunk: a few bent strokes from the headland up to the canopy, with two side limbs
    im = Image.new('L', (w, h), 0); d = ImageDraw.Draw(im)
    def bez(p0, p1, p2, n=50): return [((1-t)**2*p0[0] + 2*(1-t)*t*p1[0] + t*t*p2[0], (1-t)**2*p0[1] + 2*(1-t)*t*p1[1] + t*t*p2[1]) for t in np.linspace(0, 1, n)]
    for k in range(4):
        d.line(bez((0.40*w + 6*k, 0.75*h), (0.40*w, 0.55*h), (0.60*w + 4*k, 0.42*h)), fill=210, width=int(0.018*w*(1 - k*0.18)), joint='curve')
    d.line(bez((0.43*w, 0.60*h), (0.35*w, 0.52*h), (0.28*w, 0.47*h)), fill=200, width=int(0.008*w), joint='curve')
    d.line(bez((0.55*w, 0.45*h), (0.68*w, 0.40*h), (0.82*w, 0.36*h)), fill=200, width=int(0.008*w), joint='curve')
    # flat wind-swept canopy: dabbed ellipse clusters over the limb ends, leaning with the wind
    for cx, cy, sx, n in ((0.58, 0.37, 0.11, 260), (0.80, 0.33, 0.08, 160), (0.30, 0.43, 0.07, 120), (0.45, 0.39, 0.07, 120)):
        for _ in range(n):
            px = (cx + rng.normal(0, sx)) * w; py = (cy + rng.normal(0, 0.022) - 0.02*rng.random()) * h
            rx = rng.uniform(0.008, 0.028) * w; ry = rx * rng.uniform(0.3, 0.55)
            d.ellipse([px - rx, py - ry, px + rx, py + ry], fill=int(rng.uniform(110, 235)))
    ink = np.maximum(ink, np.asarray(im.filter(ImageFilter.GaussianBlur(3)), np.float32) / 255)
    ink *= 0.85 + 0.3 * noise(h, w, seed + 2, base=30, octaves=3)
    bg = np.array(PAL['paper']) / 255.0; inkc = np.array([0.13, 0.14, 0.15])
    img = bg * (1 - ink[..., None]) + inkc * ink[..., None]
    sun = np.hypot((x - 0.22) * w / h, y - 0.24) < 0.055
    img = np.where(sun[..., None], img * 0.4 + np.array([0.84, 0.58, 0.28]) * 0.6, img)
    m = int(0.06 * w); img[:m] = img[-m:] = bg; img[:, :m] = img[:, -m:] = bg
    out = _u8(img).resize((W, H), Image.LANCZOS)
    return paper(out, seed, grain=0.025, mottle=0.04)

def riso_circles(W=900, H=1200, seed=121):
    """Two-colour risograph-style print: overlapping coral and teal discs with halftone and slight misregistration."""
    y, x = _grid(W, H); A = W / H
    def disc(cx, cy, r): return (np.hypot((x - cx) * A, y - cy) < r).astype(np.float32)
    coral = np.clip(disc(0.38, 0.36, 0.22) + disc(0.62, 0.70, 0.17) + (np.abs(y - 0.88) < 0.012) * (np.abs(x - 0.5) < 0.38), 0, 1)
    teal = np.clip(disc(0.60, 0.44, 0.20) + disc(0.33, 0.73, 0.13) * 0.55, 0, 1)
    yy, xx = np.mgrid[0:H, 0:W]
    ht = 0.5 + 0.5 * np.sin(xx * 0.55) * np.sin(yy * 0.55)
    teal = np.where(teal < 0.9, (ht < teal * 1.2).astype(np.float32) * (teal > 0), teal)
    teal = np.roll(teal, (3, -2), (0, 1))
    bg = np.array([0.95, 0.92, 0.86]); c1 = np.array([0.94, 0.42, 0.36]); c2 = np.array([0.10, 0.48, 0.52])
    img = np.broadcast_to(bg, (H, W, 3)).copy()
    img = img * (1 - coral[..., None]) + (img * c1) * coral[..., None] / bg
    img = img * (1 - teal[..., None] * 0.85) + (img * c2 / bg) * teal[..., None] * 0.85
    img *= (0.95 + 0.07 * noise(H, W, seed, base=80, octaves=2))[..., None]
    return paper(_u8(img), seed, grain=0.03)

def cyanotype(W=900, H=1200, seed=131):
    """Cyanotype photogram of fern fronds: white silhouettes on Prussian blue with brushed, uneven edges."""
    S = 2; w, h = W * S, H * S; rng = np.random.default_rng(seed)
    im = Image.new('L', (w, h), 0); d = ImageDraw.Draw(im)
    def frond(x0, y0, ang, L, n):
        dx, dy = math.cos(ang), math.sin(ang); px, py = -dy, dx
        pts = [(x0 + dx * L * t + px * 0.03 * w * math.sin(t * 2.5), y0 + dy * L * t + py * 0.03 * w * math.sin(t * 2.5)) for t in np.linspace(0, 1, 60)]
        d.line(pts, fill=255, width=int(0.006 * w), joint='curve')
        for i in range(4, 60, 3):
            t = i / 60; cx, cy = pts[i]; ll = L * 0.22 * math.sin(math.pi * min(1, t * 1.15)) + 4
            for s in (-1, 1):
                a = ang + s * (1.05 - 0.3 * t); ex, ey = cx + math.cos(a) * ll, cy + math.sin(a) * ll
                for j in range(6):   # leaflets along each pinna
                    u = (j + 1) / 7; qx, qy = cx + (ex - cx) * u, cy + (ey - cy) * u; r = ll * 0.11 * (1 - u * 0.6)
                    d.ellipse([qx - r, qy - r * 0.8, qx + r, qy + r * 0.8], fill=255)
                d.line([(cx, cy), (ex, ey)], fill=255, width=max(2, int(0.002 * w)))
    frond(0.50 * w, 0.95 * h, -math.pi / 2 - 0.12, 0.80 * h, 1)
    frond(0.38 * w, 0.98 * h, -math.pi / 2 - 0.45, 0.55 * h, 2)
    frond(0.62 * w, 0.97 * h, -math.pi / 2 + 0.38, 0.48 * h, 3)
    m = np.asarray(im.filter(ImageFilter.GaussianBlur(2.5)).resize((W, H), Image.LANCZOS), np.float32) / 255
    y, x = _grid(W, H)
    edge = noise(H, W, seed + 3, base=8, octaves=5)
    border = np.minimum(np.minimum(x, 1 - x) * W / H, np.minimum(y, 1 - y))
    brush = np.clip((border - 0.05 - 0.035 * edge) / 0.01, 0, 1)        # brushed emulsion edge on white paper
    blue = np.array([0.07, 0.20, 0.40]) * (0.85 + 0.3 * noise(H, W, seed + 4, base=6, octaves=5))[..., None]
    white = np.array([0.90, 0.92, 0.93])
    img = blue * (1 - m[..., None]) + white * m[..., None] * 0.95 + blue * m[..., None] * 0.05
    pap = np.array([0.95, 0.94, 0.90])
    img = pap * (1 - brush[..., None]) + img * brush[..., None]
    return paper(_u8(img), seed, grain=0.02)

def still_life(W=900, H=1150, seed=141):
    """Muted still life of bottles and bowls in flat gouache tones on a warm grey ground (original arrangement)."""
    S = 2; w, h = W * S, H * S
    im = Image.new('RGB', (w, h), (205, 196, 182)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0.62 * h, w, h], fill=(184, 174, 160))
    objs = [(0.22, 0.13, 0.42, (122, 128, 118), 'bottle'), (0.38, 0.16, 0.30, (226, 216, 196), 'jar'), (0.55, 0.09, 0.48, (168, 120, 92), 'bottle'),
            (0.68, 0.17, 0.20, (96, 104, 112), 'bowl'), (0.80, 0.11, 0.34, (214, 186, 140), 'jar')]
    base = 0.66 * h
    for cx, bw, bh, col, kind in objs:
        X, Wd, Hh = cx * w, bw * w, bh * h
        if kind == 'bottle':
            d.rounded_rectangle([X - Wd / 2, base - Hh * 0.62, X + Wd / 2, base], radius=int(Wd * 0.18), fill=col)
            d.rectangle([X - Wd * 0.16, base - Hh, X + Wd * 0.16, base - Hh * 0.55], fill=col)
            d.ellipse([X - Wd / 2, base - Hh * 0.70, X + Wd / 2, base - Hh * 0.52], fill=col)
        elif kind == 'jar':
            d.rounded_rectangle([X - Wd / 2, base - Hh, X + Wd / 2, base], radius=int(Wd * 0.12), fill=col)
            d.rectangle([X - Wd * 0.38, base - Hh - 0.02 * h, X + Wd * 0.38, base - Hh + 0.01 * h], fill=tuple(int(c * 0.85) for c in col))
        else:
            d.pieslice([X - Wd / 2, base - Hh * 1.2, X + Wd / 2, base + Hh * 0.2], 0, 180, fill=col)
        sh = tuple(int(c * 0.82) for c in col)   # flat shadow side
        d.rectangle([X + Wd * 0.18, base - Hh * 0.55, X + Wd * 0.48, base - 2], fill=sh) if kind != 'bowl' else None
    d.line([(0, 0.62 * h), (w, 0.62 * h)], fill=(160, 150, 136), width=3)
    im = im.resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.6))
    a = np.asarray(im).astype(np.float32) / 255
    a *= (0.95 + 0.08 * noise(H, W, seed, base=40, octaves=3))[..., None]   # gouache brush mottling
    a = a * 0.9 + 0.1 * np.array([0.93, 0.89, 0.82])
    out = Image.new('RGB', (W, H), PAL['paper']); m = int(0.07 * W)
    out.paste(_u8(a).crop((m, m, W - m, H - m)), (m, m))
    return paper(out, seed, grain=0.025)

def street_grid(W=900, H=1200, seed=151):
    """A minimal line map: an imagined waterfront street grid with a curving shoreline and one red marker."""
    S = 2; w, h = W * S, H * S; rng = np.random.default_rng(seed)
    im = Image.new('RGB', (w, h), (240, 236, 226)); d = ImageDraw.Draw(im)
    shore = [(w * (0.62 + 0.12 * math.sin(t * 2.2) + 0.05 * t), h * t) for t in np.linspace(0, 1, 80)]
    d.polygon(shore + [(w, h), (w, 0)], fill=(208, 220, 222))
    ang = math.radians(28); ca, sa = math.cos(ang), math.sin(ang)
    for k in range(-30, 30):
        off = k * 0.055 * w; lw = 5 if k % 4 == 0 else 2
        for a_, b_ in ((ca, sa), (-sa, ca)):
            x0, y0 = w * 0.4 + off * b_ * 1, h * 0.5 - off * a_ * -1
            p0 = (x0 - a_ * 2 * h, y0 - b_ * 2 * h); p1 = (x0 + a_ * 2 * h, y0 + b_ * 2 * h)
            d.line([p0, p1], fill=(60, 60, 62), width=lw)
    d.polygon(shore + [(w, h), (w, 0)], fill=(208, 220, 222))
    d.line(shore, fill=(60, 60, 62), width=5)
    for t in np.linspace(0.05, 0.95, 9):   # pier stubs
        sx, sy = shore[int(t * 79)]; d.line([(sx, sy), (sx + 0.08 * w, sy - 0.02 * h)], fill=(60, 60, 62), width=8)
    d.ellipse([0.36 * w, 0.46 * h, 0.40 * w, 0.49 * h], fill=(200, 64, 48))
    m = int(0.08 * w); d.rectangle([0, 0, w, m], fill=(240, 236, 226)); d.rectangle([0, h - int(0.16 * h), w, h], fill=(240, 236, 226))
    d.rectangle([0, 0, m, h], fill=(240, 236, 226)); d.rectangle([w - m, 0, w, h], fill=(240, 236, 226))
    d.rectangle([m, m, w - m, h - int(0.16 * h)], outline=(60, 60, 62), width=4)
    f = d4.font(int(0.04 * h), True, True); t = '37.77 N  122.39 W'; tw = d.textlength(t, font=f)
    d.text(((w - tw) / 2, h - 0.12 * h), t, font=f, fill=(60, 60, 62))
    return paper(im.resize((W, H), Image.LANCZOS), seed, grain=0.02, mottle=0.03)

def dunes(W=1500, H=1000, seed=161):
    """Soft layered dunes at dusk in sand, clay and blush, with grainy film texture: a calm piece for over the bed."""
    y, x = _grid(W, H)
    sky = np.array([0.93, 0.86, 0.78]) * (1 - y[..., None] * 0.3) + np.array([0.85, 0.66, 0.58]) * y[..., None] * 0.3
    img = np.broadcast_to(sky, (H, W, 3)).copy()
    sun = np.hypot((x - 0.70) * W / H, y - 0.30) < 0.075
    img = np.where(sun[..., None], np.array([0.96, 0.80, 0.62]), img)
    cols = [(0.86, 0.71, 0.60), (0.80, 0.60, 0.48), (0.72, 0.50, 0.40), (0.60, 0.40, 0.32), (0.48, 0.32, 0.26)]
    for i, c in enumerate(cols):
        base = 0.42 + i * 0.12; r = d4.noise1d(W, seed + i, base=2, octaves=4)
        ridge = base - 0.10 * r + 0.06 * np.sin(np.linspace(0, math.pi * (1.2 + 0.3 * i), W) + i * 1.7)
        below = y >= ridge[None, :]
        shade = np.clip((y - ridge[None, :]) / 0.12, 0, 1)
        lit = np.array(c)[None, None, :] * (1.08 - 0.25 * shade[..., None])
        img = np.where(below[..., None], lit, img)
    img += np.random.default_rng(seed).normal(0, 0.02, (H, W, 1))
    return _u8(img).filter(ImageFilter.GaussianBlur(1.0))

def waves_photo(W=1400, H=1000, seed=171):
    """Black-and-white long-exposure photograph: old pier pilings receding into misty, glassy water (procedural)."""
    y, x = _grid(W, H); hor = 0.46
    img = np.where(y < hor, 0.86 - 0.30 * (hor - y) / hor, 0.80 - 0.42 * (np.clip(y - hor, 0, 1) / (1 - hor)) ** 0.8)
    img = img + 0.04 * (noise(H, W, seed, base=3, octaves=4) - 0.5)
    rng = np.random.default_rng(seed); pil = np.zeros((H, W), np.float32)
    vx = 0.66                                            # vanishing point on the horizon
    for k in range(18):
        for X in (-0.55, -0.42):
            z = 1.2 + k * 0.55 + rng.uniform(-0.1, 0.1); px = vx + X / z; top = hor - 0.22 / z * rng.uniform(0.85, 1.1); bot = hor + 0.10 / z
            wd = 0.016 / z
            m = (np.abs(x - px) < wd) & (y > top) & (y < bot)
            refl = (np.abs(x - px) < wd) & (y >= bot) & (y < bot + 0.12 / z)
            dark = 0.92 * math.exp(-(z - 1.2) / 5.0)     # aerial perspective: far pilings fade into the mist
            pil = np.where(m, np.maximum(pil, dark), pil)
            pil = np.where(refl, np.maximum(pil, dark * 0.4 * np.clip(1 - (y - bot) / (0.12 / z), 0, 1)), pil)
    img = img * (1 - pil) + 0.08 * pil
    img += np.random.default_rng(seed).normal(0, 0.02, (H, W))
    vig = 1 - 0.28 * (((x - 0.5) / 0.8) ** 2 + ((y - 0.5) / 0.8) ** 2); g = np.clip(img * vig, 0, 1)
    return _u8(np.stack([g, g * 0.99, g * 0.97], -1)).filter(ImageFilter.GaussianBlur(0.9))

def cutouts(W=900, H=1200, seed=181):
    """Cut-paper collage: torn organic shapes in olive, ochre, blush and ink on cream, with paper shadows."""
    S = 2; w, h = W * S, H * S; rng = np.random.default_rng(seed)
    base = Image.new('RGB', (w, h), (238, 230, 214))
    shapes = [((0.50, 0.42), 0.30, (112, 120, 76)), ((0.32, 0.70), 0.20, (214, 160, 72)), ((0.68, 0.74), 0.16, (222, 170, 150)),
              ((0.62, 0.22), 0.10, (40, 38, 38)), ((0.28, 0.28), 0.08, (184, 96, 64))]
    for (cx, cy), r, col in shapes:
        n = 90; a = np.linspace(0, 2 * math.pi, n, endpoint=False)
        rad = r * (1 + 0.22 * np.sin(a * rng.integers(2, 5) + rng.uniform(0, 6)) + 0.06 * np.sin(a * 11 + rng.uniform(0, 6)) + rng.normal(0, 0.01, n))
        pts = [(cx * w + rr * w * math.cos(t), cy * h + rr * w * math.sin(t) * 1.1) for rr, t in zip(rad, a)]
        sh = Image.new('L', (w, h), 0); ImageDraw.Draw(sh).polygon([(px + 10, py + 14) for px, py in pts], fill=70)
        base.paste((150, 140, 124), (0, 0), sh.filter(ImageFilter.GaussianBlur(8)))
        mk = Image.new('L', (w, h), 0); ImageDraw.Draw(mk).polygon(pts, fill=255)
        base.paste(col, (0, 0), mk)
    d = ImageDraw.Draw(base)
    for k in range(7): d.line([(0.18 * w, (0.86 + 0.012 * k) * h), ((0.45 + 0.05 * (k % 3)) * w, (0.86 + 0.012 * k) * h)], fill=(40, 38, 38), width=4)
    out = base.resize((W, H), Image.LANCZOS)
    a = np.asarray(out).astype(np.float32) / 255; a *= (0.96 + 0.06 * noise(H, W, seed, base=50, octaves=2))[..., None]
    return paper(_u8(a), seed, grain=0.03)

def arches(W=900, H=1200, seed=191):
    """Gouache study of stacked arches and a sun in terracotta, sage and cream with hand-painted edges."""
    S = 2; w, h = W * S, H * S
    im = Image.new('RGB', (w, h), (232, 222, 204)); d = ImageDraw.Draw(im)
    cols = [(196, 112, 76), (150, 160, 128), (226, 196, 150), (92, 104, 88)]
    for i, (cx, top, ww, col) in enumerate([(0.32, 0.30, 0.34, cols[0]), (0.66, 0.44, 0.30, cols[1]), (0.46, 0.56, 0.26, cols[3])]):
        X0, X1 = (cx - ww / 2) * w, (cx + ww / 2) * w; R = ww / 2 * w
        d.pieslice([X0, top * h, X1, top * h + 2 * R], 180, 360, fill=col); d.rectangle([X0, top * h + R, X1, 0.86 * h], fill=col)
    d.ellipse([0.62 * w, 0.14 * h, 0.80 * w, 0.14 * h + 0.18 * w], fill=cols[2])
    d.rectangle([0.10 * w, 0.86 * h, 0.90 * w, 0.87 * h], fill=(60, 56, 52))
    im = im.resize((W, H), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32) / 255
    a *= (0.95 + 0.09 * noise(H, W, seed, base=30, octaves=4))[..., None]
    return paper(_u8(a).filter(ImageFilter.GaussianBlur(0.8)), seed, grain=0.03)

def runner_1208(W=480, H=1920, seed=201):
    """Flatweave runner: charcoal and oat stripes with a small ochre diamond band (new colourway)."""
    y = np.arange(H)[:, None]; x = np.arange(W)[None, :]
    oat, char, ochre, rust = [np.array(c) / 255.0 for c in ((206, 196, 176), (58, 56, 54), (196, 146, 70), (150, 74, 50))]
    img = np.broadcast_to(oat, (H, W, 3)).copy()
    img = np.where(((x < 28) | (x >= W - 28))[..., None], char, img)
    band = (y % 260)
    img = np.where(((band < 22) | ((band > 34) & (band < 42)))[..., None] & ((x >= 28) & (x < W - 28))[..., None], char, img)
    dm = np.abs(x - W / 2) / 60 + np.abs((y % 260) - 140) / 60
    img = np.where((dm < 1)[..., None], ochre, img); img = np.where((dm < 0.45)[..., None], rust, img)
    tri = ((x + y) % 40 < 20) & ((band > 60) & (band < 70))
    img = np.where(tri[..., None], char, img)
    weave = 0.07 * ((x % 4 < 2) ^ (y % 6 < 3)) + 0.06 * noise(H, W, seed, base=8, octaves=4)
    img = img * (0.9 + weave[..., None]) * (0.96 + 0.08 * noise(H, W, seed + 1, base=3, octaves=3))[..., None]
    return _u8(img)

def horizon_stripes(W=1200, H=900, seed=221):
    """Gouache horizon study: soft hand-painted bands of sage, sand, mist and clay with feathered, wavering edges."""
    y, x = _grid(W, H)
    bands = [(0.0, (0.86, 0.84, 0.78)), (0.22, (0.78, 0.80, 0.74)), (0.40, (0.63, 0.68, 0.58)), (0.55, (0.88, 0.80, 0.66)),
             (0.68, (0.77, 0.56, 0.42)), (0.82, (0.47, 0.50, 0.44))]
    img = np.zeros((H, W, 3), np.float32)
    for i, (y0, c) in enumerate(bands):
        e = y0 + 0.012 * (d4.noise1d(W, seed + i, base=5, octaves=5)[None, :] - 0.5) + 0.004 * np.sin(x * 40 + i)
        m = np.clip((y - e) / 0.006, 0, 1) if i else np.ones_like(y + x)
        br = noise(H, W // 6, seed + 20 + i, base=5, octaves=5); br = np.asarray(Image.fromarray(br, 'F').resize((W, H), Image.BICUBIC))
        col = np.array(c)[None, None, :] * (0.93 + 0.12 * br)[..., None]
        img = img * (1 - m[..., None]) + col * m[..., None]
    out = Image.new('RGB', (W, H), PAL['paper']); mg = int(0.07 * H)
    out.paste(_u8(img).crop((mg, mg, W - mg, H - mg)), (mg, mg))
    return paper(out.filter(ImageFilter.GaussianBlur(0.6)), seed, grain=0.025)

def pebbles(W=900, H=1200, seed=231):
    """Balanced pebbles: a stack of smooth stones in flat gouache tones with soft shading, on warm paper."""
    S = 2; w, h = W * S, H * S
    im = Image.new('RGB', (w, h), (236, 228, 212)); d = ImageDraw.Draw(im)
    stones = [(0.50, 0.80, 0.30, 0.10, (120, 118, 108)), (0.49, 0.665, 0.24, 0.075, (196, 160, 120)), (0.52, 0.56, 0.18, 0.065, (88, 96, 92)),
              (0.50, 0.47, 0.13, 0.05, (210, 196, 172)), (0.51, 0.40, 0.08, 0.04, (170, 96, 70))]
    d.rectangle([0.12 * w, 0.895 * h, 0.88 * w, 0.90 * h], fill=(70, 66, 60))
    for cx, cy, rx, ry, col in stones:
        d.ellipse([(cx - rx) * w, (cy - ry) * h, (cx + rx) * w, (cy + ry) * h], fill=col)
        sh = tuple(int(c * 0.82) for c in col)
        d.chord([(cx - rx) * w, (cy - ry) * h, (cx + rx) * w, (cy + ry) * h], 10, 170, fill=sh)
    im = im.resize((W, H), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32) / 255; a *= (0.95 + 0.08 * noise(H, W, seed, base=30, octaves=4))[..., None]
    return paper(_u8(a).filter(ImageFilter.GaussianBlur(0.7)), seed, grain=0.03)

def ripples(W=1300, H=950, seed=241):
    """Ripple rings spreading on still water from three dropped pebbles: fine ink lines on blue-grey paper, one rust ring."""
    y, x = _grid(W, H); A = W / H; rng = np.random.default_rng(seed)
    img = np.broadcast_to(np.array([0.80, 0.83, 0.82]), (H, W, 3)).copy()
    img *= (0.96 + 0.06 * noise(H, W, seed, base=4, octaves=4))[..., None]
    ink = np.zeros((H, W), np.float32); rust = np.zeros((H, W), np.float32)
    for k, (cx, cy, n) in enumerate(((0.34, 0.46, 9), (0.70, 0.62, 7), (0.60, 0.26, 5))):
        r = np.hypot((x - cx) * A, y - cy) + 0.004 * (noise(H, W, seed + k, base=6, octaves=3) - 0.5)
        for i in range(1, n + 1):
            R = 0.028 * i * (1 + 0.04 * i); wdt = 0.0016 + 0.0004 * (n - i)
            ring = np.exp(-((r - R) / wdt) ** 2) * (1 - 0.6 * i / (n + 1))
            if k == 0 and i == 3: rust = np.maximum(rust, ring)
            else: ink = np.maximum(ink, ring)
    img = img * (1 - 0.75 * ink[..., None]) + np.array([0.16, 0.22, 0.26]) * 0.75 * ink[..., None]
    img = img * (1 - 0.85 * rust[..., None]) + np.array([0.66, 0.30, 0.18]) * 0.85 * rust[..., None]
    out = Image.new('RGB', (W, H), PAL['paper']); mg = int(0.07 * H)
    out.paste(_u8(img).crop((mg, mg, W - mg, H - mg)), (mg, mg))
    return paper(out, seed, grain=0.02, mottle=0.03)

ART = dict(bay_fog=bay_fog, cypress=cypress, riso_circles=riso_circles, cyanotype=cyanotype, still_life=still_life,
           street_grid=street_grid, dunes=dunes, waves_photo=waves_photo, cutouts=cutouts, arches=arches,
           runner_1208=runner_1208, horizon_stripes=horizon_stripes, pebbles=pebbles, ripples=ripples)

def ensure(names=None, force=False):
    os.makedirs(TEX, exist_ok=True)
    for n in names or ART:
        p = os.path.join(TEX, f'{n}.jpg')
        if force or not os.path.exists(p): ART[n]().convert('RGB').save(p, quality=90)

# ------------------------------------------------------------------ scene helpers
def wall_pt(a, b, along, by='x'):
    """Point on the wall face a-b at coordinate `along` (x or y)."""
    if by == 'x': return (along, a[1] + (b[1] - a[1]) * (along - a[0]) / (b[0] - a[0]))
    return (a[0] + (b[0] - a[0]) * (along - a[1]) / (b[1] - a[1]), along)

def hang(name, wall, along, zc, img, iw, ih, mat_w, style, canvas=False, by='x'):
    a, b, n = wall
    return d4.artwork(name, img, wall_pt(a, b, along, by), n, zc, iw, ih, mat_w, style, canvas)

def lean(name, wall, along, ztop, img, iw, ih, mat_w, style, tilt=8.0, by='x'):
    """A framed print leaning on a furniture top against the wall (no fixings)."""
    a, b, n = wall; o, (OW, OH) = d4.artwork(name, img, wall_pt(a, b, along, by), n, 0, iw, ih, mat_w, style)
    t = math.radians(tilt); h = OH / 2; p = wall_pt(a, b, along, by)
    back = 0.012 + h * math.sin(t)                                 # frame depth + lean offset of the centre from the wall
    o.location = (p[0] + n[0] * back, p[1] + n[1] * back, ztop + h * math.cos(t) + 0.004)
    o.rotation_euler = (-t, 0, o.rotation_euler[2])
    return o

def empty(name, x, y, rot, z=0.0):
    e = bpy.data.objects.new(name, None); C.objects.link(e); e.location = (x, y, z); e.rotation_euler = (0, 0, math.radians(rot)); return e

def soft(name, bm, m, parent, loc, rot=(0, 0, 0)):
    o = d4._obj(name, bm, [m], smooth=True); o.parent = parent; o.location = loc; o.rotation_euler = rot; return o

def sheer_mat():
    m = bpy.data.materials.get('decor12_sheer')
    if m: return m
    m = bpy.data.materials.new('decor12_sheer'); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes['Principled BSDF']; out = nt.nodes['Material Output']
    b.inputs['Base Color'].default_value = (0.90, 0.88, 0.83, 1); b.inputs['Roughness'].default_value = 0.85
    b.inputs['Sheen Weight'].default_value = 0.4
    tc = nt.nodes.new('ShaderNodeTexCoord'); wv = nt.nodes.new('ShaderNodeTexWave'); wv.bands_direction = 'Z'; wv.wave_type = 'BANDS'
    wv.inputs['Scale'].default_value = 300; wv.inputs['Distortion'].default_value = 3; nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.15; nt.links.new(wv.outputs['Fac'], bp.inputs['Height'])
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    tl = nt.nodes.new('ShaderNodeBsdfTranslucent'); tl.inputs['Color'].default_value = (0.95, 0.92, 0.86, 1)
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs['Fac'].default_value = 0.45
    nt.links.new(b.outputs['BSDF'], mx.inputs[1]); nt.links.new(tl.outputs['BSDF'], mx.inputs[2])
    nt.links.new(mx.outputs['Shader'], out.inputs['Surface'])
    return m

def sheer_stack(name, p0, u, n, width, z0, z1, m, folds=7, depth=0.045, seed=0):
    """A gathered linen sheer panel pushed to one side: pleated strip from p0 along u (unit, along the window) by `width`,
    folds bulging toward n (into the room); slightly fuller at the hem."""
    bm = bmesh.new(); nu, nv = folds * 6, 10; rows = []; rnd = random.Random(seed)
    for j in range(nv + 1):
        t = j / nv; z = z0 + (z1 - z0) * t; row = []
        full = 1.0 + 0.25 * (1 - t)          # hem flares a little
        for i in range(nu + 1):
            s = i / nu; ph = s * folds * 2 * math.pi
            off = depth * 0.5 * (1 - math.cos(ph)) * (0.7 + 0.3 * full) + 0.004 * math.sin(ph * 0.5 + seed + t * 3)
            along = s * width * full - (full - 1) * width * 0.5 * (s - 0.5) * 0
            row.append(bm.verts.new((p0[0] + u[0] * along + n[0] * off, p0[1] + u[1] * along + n[1] * off, z)))
        rows.append(row)
    for j in range(nv):
        for i in range(nu): bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
    o = d4._obj(name, bm, [m], smooth=True); fu.solidify(o, 0.003, 0); return o

def window_sheers(i, w, m, rodm, ends=(0.24, 0.24)):
    """No-drill tension rod inside the window reveal, near its room face, with a sheer stacked open at each end."""
    a, b = Vector((*w['a'], 0)), Vector((*w['b'], 0)); L = (b - a).length; u = (b - a) / L
    n = Vector((-u.y, u.x, 0))
    # room side: the side where the floor is (lounge interior lies away from the outer walls)
    probe = (a + b) / 2 + n * 0.3
    if not (1.0 < probe.x < 7.9 and probe.y < 11.8): n = -n
    off = 0.072; zr = w['head'] - 0.06; zs = w['sill'] + 0.035
    p0 = a + n * off; p1 = b + n * off
    rod = d4._cyl(f'Decor sheer rod{i}', 0, 0, 0, 0.0075, L - 0.01, rodm, verts=12)
    rod.rotation_euler = (0, math.pi / 2, math.atan2(u.y, u.x)); rod.location = (p0.x + u.x * 0.005, p0.y + u.y * 0.005, zr)
    for k, (pp, uu, wd) in enumerate(((p0 + u * 0.035, u, ends[0]), (p1 - u * 0.035, -u, ends[1]))):
        if wd <= 0: continue
        cap = d4._cyl(f'Decor sheer cap{i}{k}', 0, 0, 0, 0.016, 0.02, MATS_LOCAL['rubber'], verts=12)
        cap.rotation_euler = rod.rotation_euler; e = pp - uu * 0.035; cap.location = (e.x, e.y, zr)
        sheer_stack(f'Decor sheer {i}{k}', (pp.x - n.x * 0.02, pp.y - n.y * 0.02), (uu.x, uu.y), (n.x, n.y), wd, zs, zr + 0.03, m, seed=i * 3 + k)

MATS_LOCAL = {}
def apply(ctx):
    global C
    spec = ctx['spec']
    ensure()
    C = util.coll('Decor'); d4.C = C
    d4.ensure(d4.TEX, ['runner']); d4.MATS = d4.materials(); M = d4.MATS          # 402 decor materials (its runner texture loads from textures/decor)
    d4.TEX = TEX                                     # artwork images for this unit come from textures/decor_v1208
    MATS_LOCAL['rubber'] = d4._mat('decor12_rubber', (0.85, 0.85, 0.83), 0.6)
    M['runner12'] = d4._img_mat('decor12_runner', os.path.join(TEX, 'runner_1208.jpg'), 0.95)
    M['linen_c'] = fu.fabric('decor12_linen_cream', (0.82, 0.78, 0.70), 450, 0.3, 0.5, 0.92, weave=300)
    M['linen_t'] = fu.fabric('decor12_linen_terra', (0.55, 0.27, 0.16), 450, 0.3, 0.5, 0.92, weave=300)
    M['linen_s'] = fu.fabric('decor12_linen_sage', (0.40, 0.46, 0.36), 450, 0.3, 0.5, 0.92, weave=300)
    M['linen_o'] = fu.fabric('decor12_linen_oat', (0.70, 0.64, 0.54), 450, 0.3, 0.5, 0.92, weave=300)
    M['knit_m'] = fu.fabric('decor12_knit_mustard', (0.62, 0.44, 0.16), 160, 0.6, 0.6, 1.0, weave=120)
    util.hide('Print (bed)_*', 'Print (desk 1)_*', 'Print (corridor)_*')

    # ---- wall faces: (a, b, outward normal) in plan metres
    ENTRY_S = ((1.15, 3.009), (4.673, 3.0), (0, 1))          # entry, south wall (bath side), seen down the entry
    PIER_WD = ((3.14, 4.495), (3.533, 4.505), (0, -1))       # pier beside the W/D door, faced at the corner (frame 121)
    WD_E = ((3.533, 4.505), (3.533, 5.701), (1, 0))          # W/D/mech block, east face along the hall
    HALL_E = ((4.673, 4.093), (4.673, 6.682), (-1, 0))       # hall east wall, between the cabinet and the BR2 door
    CORR = ((4.673, 7.477), (4.682, 8.458), (-1, 0))         # end of the hall, beside the lounge
    TVW = ((4.682, 8.458), (7.832, 8.458), (0, 1))           # lounge south wall: tallboy + TV console
    WEST = ((1.215, 9.48), (1.215, 11.486), (1, 0))          # lounge west wall: bookcase, desk 2
    PIER_N = ((3.907, 11.729), (4.991, 11.729), (0, -1))     # pier between the two north windows
    BED = ((4.9, 1.315), (7.83, 1.315), (0, 1))              # bedroom 1, on the peel-and-stick accent wall
    BR2W = ((4.813, 5.12), (4.813, 6.68), (1, 0))            # bedroom 2, west wall above desk 1
    BR2S = ((4.822, 5.112), (7.832, 5.112), (0, 1))          # bedroom 2, south wall facing the door

    # ---- art (centre heights ~1.5 m; frames on picture hooks / adhesive strips)
    hang('entry pebbles', ENTRY_S, 2.05, 1.50, 'pebbles', 0.33, 0.44, 0.06, 'oak')
    hang('entry cutouts', ENTRY_S, 2.64, 1.50, 'cutouts', 0.33, 0.44, 0.06, 'oak')
    hang('pier still life', PIER_WD, 3.37, 1.66, 'still_life', 0.18, 0.23, 0.035, 'black')
    hang('hall cypress', WD_E, 5.10, 1.50, 'cypress', 0.45, 0.63, 0.07, 'black', by='y')
    hang('hall riso', HALL_E, 6.06, 1.50, 'riso_circles', 0.42, 0.56, 0.06, 'oak', by='y')
    hang('corridor map', CORR, 7.97, 1.52, 'street_grid', 0.48, 0.64, 0.07, 'black', by='y')
    hang('tv bay fog', TVW, 6.27, 1.83, 'bay_fog', 1.10, 0.55, 0.0, 'float', canvas=True)
    lean('tallboy arches', TVW, 5.02, 1.20, 'arches', 0.36, 0.48, 0.06, 'oak')
    hang('west cyanotype', WEST, 11.00, 1.48, 'cyanotype', 0.36, 0.48, 0.06, 'oak', by='y')
    hang('pier piers', PIER_N, 4.45, 1.48, 'waves_photo', 0.62, 0.44, 0.08, 'black')
    hang('bed dunes', BED, 6.36, 1.70, 'dunes', 0.90, 0.60, 0.05, 'oak')
    hang('br2 horizon', BR2W, 5.90, 1.52, 'horizon_stripes', 0.64, 0.48, 0.06, 'oak', by='y')
    hang('br2 ripples', BR2S, 6.18, 1.55, 'ripples', 0.86, 0.63, 0.0, 'black')

    # ---- floor: coir doormat inside the front door, flatweave runner along the entry
    d4.rug('doormat', 0.52, 3.96, 0.50, 0.80, 0, M['coir'], h=0.016, bevel=0.006)
    d4.rug('entry runner', 2.45, 3.76, 0.70, 2.80, 90, M['runner12'], h=0.007, bevel=0.003)

    # ---- lounge: throw basket beside the Togo, sheers on tension rods in the lounge windows
    bx, by = 5.15, 11.02
    d4.basket('throw basket', bx, by, 0.19, 0.36, M['basket'])
    d4.bunched_throw('Decor throw oat', bx, by, 0.37, 0.185, M['linen_o'], 0.45, 0.0)
    d4.draped_flap('Decor throw fold', bx, by, 0.36, 0.205, math.radians(-60), 0.24, 0.22, M['linen_o'])
    d4.draped_flap('Decor throw mustard', bx, by, 0.375, 0.205, math.radians(-150), 0.30, 0.16, M['knit_m'])
    sm = sheer_mat(); rodm = d4._mat('decor12_rod', (0.90, 0.90, 0.88), 0.35)
    W_ = spec['windows']
    window_sheers(0, W_[0], sm, rodm, ends=(0.16, 0.24)); window_sheers(1, W_[1], sm, rodm); window_sheers(2, W_[2], sm, rodm)

    # ---- tallboy top (z 1.2): leaning print, bud vase, books with a small bowl
    d4._lathe('Decor tallboy budvase', [(0, 0), (0.035, 0), (0.05, 0.05), (0.045, 0.11), (0.02, 0.16), (0.018, 0.19), (0.022, 0.2), (0.016, 0.2), (0.013, 0.19), (0, 0.17)],
              4.80, 8.74, 1.2005, M['ceramic_k'], 32)
    for k, (dx, dy, L) in enumerate(((0.0, 0.0, 0.30), (0.03, 0.01, 0.26), (-0.025, 0.012, 0.22))):
        st = d4._cyl(f'Decor tallboy stem{k}', 4.80 + dx * 0.3, 8.74 + dy * 0.3, 1.36, 0.0025, L, M['twig'], verts=6, r_top=0.001)
        st.rotation_euler = (dy * 6, -dx * 6, 0)
    z = d4.book_stack(5.33, 8.70, 1.2005, 8, [(0.25, 0.19, 0.035, 'book_c'), (0.22, 0.17, 0.028, 'book_s'), (0.20, 0.15, 0.022, 'book_k')], 'tallboy book')
    d4._lathe('Decor tallboy bowl', [(0, 0), (0.035, 0), (0.07, 0.035), (0.08, 0.055), (0.074, 0.055), (0.064, 0.038), (0, 0.008)], 5.33, 8.70, z, M['ceramic_t'], 32)
    # ---- bookcase top (z 1.8) beside the croton: a stack of books and a candle
    z = d4.book_stack(1.40, 10.36, 1.8005, 90, [(0.24, 0.17, 0.03, 'book_k'), (0.21, 0.16, 0.025, 'book_t')], 'bookcase book')
    d4._cyl('Decor bookcase candle', 1.40, 10.36, z, 0.035, 0.09, M['wax'], 24)
    d4._lathe('Decor bookcase dish', [(0, 0), (0.05, 0), (0.06, 0.012), (0.055, 0.012), (0.045, 0.004), (0, 0.004)], 1.40, 9.74, 1.8005, M['brass'], 32)

    # ---- bedroom 1: euro shams, lumbar cushion and a knitted throw across the foot of the bed
    bf = next((f for f in spec['furniture'] if f.get('type') == 'bed'), None)
    if bf:
        Bd = empty('Decor bed styling', bf['x'], bf['y'], bf.get('rot', 0)); d = bf['d']; mt = 0.54; hf = d / 2 - 0.09
        pe = bpy.data.objects.get('F12 bed pillows')
        if pe: pe.location.y -= 0.13; pe.location.z += 0.01          # pull the sleeping pillows forward onto the shams
        for k, sx in enumerate((-1, 1)):
            soft(f'Decor euro sham{k}', fu.cushion_bm(0.64, 0.64, 0.17, 0.3, 0.6, 0.4, seed=k + 9, wob=0.05), M['linen_s'], Bd,
                 (sx * 0.355, hf - 0.10, mt + 0.36), (math.radians(76), 0, math.radians(-sx * 1.5)))
        soft('Decor lumbar', fu.cushion_bm(0.56, 0.30, 0.13, 0.3, 0.6, 0.45, seed=4.4, wob=0.05), M['knit_m'], Bd,
             (0.0, hf - 0.63, mt + 0.19), (math.radians(62), 0, math.radians(2)))
        o = soft('Decor bed throw', fu.sheet_bm(1.82, 0.46, mt + 0.095, 0.30, 0.088, 46, 10, (1, 1, 0, 0), 0.010, 5.5, 0.012), M['wool_t'], Bd,
                 (0, -d / 2 + 0.36, 0))
        fu.solidify(o, 0.014)
    # books in the open niche of each nightstand
    for k, ns in enumerate(f for f in spec['furniture'] if f.get('type') == 'nightstand'):
        d4.book_stack(ns['x'] + (0.02 if k else -0.02), ns['y'] + 0.01, 0.1885, 4 - 9 * k,
                      [(0.24, 0.17, 0.03, ('book_c', 'book_k')[k]), (0.21, 0.15, 0.022, ('book_s', 'book_t')[k])], f'nightstand{k} book')
    # ---- bedroom 2: two cushions and a throw over the near arm of the sleeper sofa
    sf = next((f for f in spec['furniture'] if f.get('type') == 'sofa'), None)
    if sf:
        S = empty('Decor sofa styling', sf['x'], sf['y'], sf.get('rot', 0)); w, d = sf['w'], sf['d']; seat = 0.13 + 0.22 + 0.15
        for k, (sx, m, sz) in enumerate(((-1, M['linen_s'], 0.46), (1, M['linen_c'], 0.46), (-0.55, M['linen_t'], 0.40))):
            soft(f'Decor sofa cushion{k}', fu.cushion_bm(sz, sz, 0.15, 0.3, 0.6, 0.45, seed=k * 1.7, wob=0.05), m, S,
                 (sx * (w / 2 - 0.15 - sz / 2 - 0.03), d / 2 - 0.30 - 0.06 * (k == 2), seat + sz / 2 - 0.02), (math.radians(72 - 6 * k), 0, math.radians(8 - 9 * k)))
        o = soft('Decor sofa throw', fu.sheet_bm(0.17, 0.50, 0.13 + 0.50 + 0.012, 0.36, 0.05, 14, 20, (1, 0, 0, 0), 0.012, 7.7, 0.006), M['wool_c'], S,
                 (-(w / 2 - 0.075), -0.08, 0))
        fu.solidify(o, 0.012)
    print('decor_v1208: art, rugs, sheers, styling', flush=True)

if __name__ == '__main__':
    import sys
    ensure(sys.argv[1].split(',') if len(sys.argv) > 1 else None, force=True); print('wrote', TEX)
