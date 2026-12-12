"""Decor layer: original framed art on the walls and light finishing accessories along the walkthrough route.
Rental-friendly: frames hang on small picture hooks (or a battery picture light clipped on), rugs and baskets sit
on the floor, objects stand on existing furniture tops. Everything goes in collection 'Decor'."""
import math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
try:
    import bpy, bmesh
    from mathutils import Vector
    from enhance import util
except ImportError:   # plain python: texture generation only
    bpy = None

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.normpath(os.path.join(HERE, '..', '..', 'textures', 'decor'))
C = None   # the Decor collection (set in apply)

# ------------------------------------------------------------------ artwork textures (PIL/numpy, original)

PAL = dict(cream=(236, 226, 205), paper=(242, 236, 222), terracotta=(184, 92, 58), rust=(150, 62, 38),
           sage=(138, 156, 122), sage_d=(92, 110, 84), mustard=(214, 160, 62), charcoal=(46, 46, 48),
           navy=(30, 44, 66), ink=(28, 26, 26), brass=(196, 150, 80), plum=(58, 42, 46))
FONT_DIRS = ['/usr/share/fonts/truetype/dejavu/', '/usr/share/fonts/truetype/liberation/']

def font(size, bold=True, cond=False):
    names = (['DejaVuSansCondensed-Bold.ttf', 'DejaVuSans-Bold.ttf', 'LiberationSans-Bold.ttf'] if bold else
             ['DejaVuSansCondensed.ttf', 'DejaVuSans.ttf', 'LiberationSans-Regular.ttf'])
    if not cond: names = names[1:] + names[:1]
    for d in FONT_DIRS:
        for n in names:
            if os.path.exists(d + n): return ImageFont.truetype(d + n, size)
    try: return ImageFont.load_default(size)
    except TypeError: return ImageFont.load_default()

def noise(h, w, seed, base=4, octaves=5, persist=0.5):
    """fBm value noise in [0,1], shape (h, w)."""
    rng = np.random.default_rng(seed); out = np.zeros((h, w), np.float32); amp, tot = 1.0, 0.0
    for o in range(octaves):
        n = base * 2 ** o; g = rng.random((max(2, int(n * h / max(h, w))) + 1, n + 1)).astype(np.float32)
        out += amp * np.asarray(Image.fromarray(g, 'F').resize((w, h), Image.BICUBIC)); tot += amp; amp *= persist
    out /= tot; return (out - out.min()) / max(1e-6, out.max() - out.min())

def noise1d(n, seed, base=6, octaves=6, persist=0.55):
    rng = np.random.default_rng(seed); x = np.linspace(0, 1, n); out = np.zeros(n); amp = 1.0
    for o in range(octaves):
        k = base * 2 ** o; pts = rng.random(k + 1)
        xs = np.linspace(0, 1, k + 1); out += amp * np.interp(x, xs, pts); amp *= persist
    return (out - out.min()) / (out.max() - out.min())

def paper(img, seed, grain=0.035, mottle=0.04):
    a = np.asarray(img).astype(np.float32) / 255; h, w = a.shape[:2]
    m = noise(h, w, seed, base=3, octaves=4) - 0.5
    g = np.random.default_rng(seed + 1).normal(0, 1, (h, w)).astype(np.float32)
    a = a * (1 + mottle * m[..., None]) + grain * 0.5 * g[..., None]
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))

def hexc(c, a=255): return tuple(c) + (a,)

# ---------------------------------------------------------------- 1 moody landscape photograph
def landscape(W=1500, H=1000, seed=11):
    y = np.linspace(0, 1, H)[:, None]; x = np.linspace(0, 1, W)[None, :]
    top, mid, hor = np.array([0.24, 0.27, 0.34]), np.array([0.46, 0.44, 0.48]), np.array([0.90, 0.72, 0.58])
    t = np.clip(y / 0.56, 0, 1)
    sky = np.where(t[..., None] < 0.6, top + (mid - top) * (t[..., None] / 0.6), mid + (hor - mid) * ((t[..., None] - 0.6) / 0.4))
    sky = np.broadcast_to(sky, (H, W, 3)).copy()
    glow = np.exp(-(((x - 0.67) / 0.16) ** 2 + ((y - 0.52) / 0.07) ** 2))[..., None]
    sky += glow * np.array([0.30, 0.18, 0.08])
    cl = noise(H, W, seed + 5, base=3, octaves=5); streak = np.asarray(Image.fromarray(cl.astype(np.float32), 'F').resize((W // 6, H)).resize((W, H), Image.BICUBIC))
    sky += ((streak - 0.5) * 0.10 * np.clip(1 - y / 0.5, 0, 1))[..., None]
    img = sky
    haze = np.array([0.66, 0.60, 0.60])
    layers = [(0.50, 0.05, np.array([0.55, 0.52, 0.56])), (0.56, 0.07, np.array([0.40, 0.39, 0.44])),
              (0.63, 0.09, np.array([0.27, 0.27, 0.31])), (0.72, 0.10, np.array([0.16, 0.17, 0.20])),
              (0.86, 0.09, np.array([0.08, 0.09, 0.10]))]
    for i, (base, amp, col) in enumerate(layers):
        r = noise1d(W, seed + 20 + i, base=3 + i, octaves=7)
        ridge = base - amp * r - 0.02 * np.sin(np.linspace(0, 3.0 + i, W) + i)
        below = (y >= ridge[None, :])
        k = W // 12; rs = np.convolve(np.pad(ridge, k, mode='edge'), np.ones(2 * k + 1) / (2 * k + 1), 'same')[k:-k]
        depth = np.clip((y - rs[None, :] + 0.01) / 0.14, 0, 1)
        fog = (0.75 - 0.12 * i) * depth ** 1.4
        c = col[None, None, :] * (1 - fog[..., None]) + haze * fog[..., None]
        if i == len(layers) - 1:   # conifer silhouettes on the nearest ridge
            rng = np.random.default_rng(seed + 99); tree = np.zeros((H, W), bool)
            for _ in range(70):
                tx = rng.uniform(0, 1); th = rng.uniform(0.03, 0.075); tw = th * rng.uniform(0.22, 0.32) * H / W
                gy = ridge[min(W - 1, int(tx * W))]
                inside = (y < gy + 0.01) & (y > gy - th) & (np.abs(x - tx) < tw * (y - (gy - th)) / th)
                tree |= inside
            below = below | tree; c = np.where(tree[..., None], col[None, None, :], c)
        img = np.where(below[..., None], c, img)
    vig = 1 - 0.38 * (((x - 0.5) / 0.75) ** 2 + ((y - 0.5) / 0.75) ** 2)
    img = img * vig[..., None]
    g = np.random.default_rng(seed).normal(0, 0.022, (H, W, 1))
    img = np.clip(img + g, 0, 1) ** (1 / 1.1)
    im = Image.fromarray((img * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))
    return im

# ---------------------------------------------------------------- 2 colour field (Rothko-like)
def colour_field(W=1400, H=1050, seed=21):
    y = np.linspace(0, 1, H)[:, None]; x = np.linspace(0, 1, W)[None, :]
    ground = np.array([0.56, 0.24, 0.15])
    img = np.broadcast_to(ground, (H, W, 3)).copy()
    streak = noise(H, W // 8, seed, base=6, octaves=5); streak = np.asarray(Image.fromarray(streak, 'F').resize((W, H), Image.BICUBIC))
    img *= (0.92 + 0.14 * streak)[..., None]
    rects = [(0.07, 0.07, 0.93, 0.50, np.array([0.86, 0.47, 0.22]), 1), (0.07, 0.57, 0.93, 0.92, np.array([0.20, 0.16, 0.17]), 2),
             (0.07, 0.505, 0.93, 0.555, np.array([0.70, 0.36, 0.20]), 3)]
    for x0, y0, x1, y1, col, k in rects:
        en = noise(H, W, seed + k, base=8, octaves=5) - 0.5
        dx = np.minimum(x - x0, x1 - x); dy = np.minimum(y - y0, y1 - y)
        d = np.minimum(dx * W / H, dy) + 0.012 * en
        m = np.clip(d / 0.03 + 0.5, 0, 1) ** 1.5
        br = noise(H, W // 10, seed + 10 + k, base=5, octaves=6); br = np.asarray(Image.fromarray(br, 'F').resize((W, H), Image.BICUBIC))
        c = col[None, None, :] * (0.88 + 0.22 * br)[..., None]
        img = img * (1 - m[..., None]) + c * m[..., None]
    weave = (np.sin(np.arange(W)[None, :] * 1.9) * np.sin(np.arange(H)[:, None] * 1.9)) * 0.018
    img = np.clip(img + weave[..., None] + np.random.default_rng(seed).normal(0, 0.012, (H, W, 1)), 0, 1)
    return Image.fromarray((img * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))

# ---------------------------------------------------------------- 3 mid-century shapes
def mcm_shapes(W=900, H=1200, seed=31):
    S = 2; w, h = W * S, H * S
    im = Image.new('RGB', (w, h), PAL['cream']); d = ImageDraw.Draw(im)
    d.ellipse([-0.25 * w, 0.55 * h, 0.62 * w, 1.20 * h], fill=PAL['terracotta'])
    d.pieslice([0.38 * w, 0.10 * h, 1.12 * w, 0.66 * h], 90, 270, fill=PAL['sage'])
    d.ellipse([0.14 * w, 0.17 * h, 0.40 * w, 0.37 * h], fill=PAL['mustard'])
    d.rectangle([0.62 * w, 0.66 * h, 0.80 * w, 0.92 * h], fill=PAL['charcoal'])
    d.pieslice([0.62 * w, 0.57 * h, 0.80 * w, 0.75 * h], 180, 360, fill=PAL['charcoal'])
    d.arc([0.10 * w, 0.42 * h, 0.52 * w, 0.72 * h], 180, 360, fill=PAL['charcoal'], width=int(0.012 * w))
    d.line([0.08 * w, 0.10 * h, 0.55 * w, 0.10 * h], fill=PAL['charcoal'], width=int(0.006 * w))
    for k in range(5): r = 0.012 * w; cx = 0.86 * w; cy = (0.70 + 0.05 * k) * h; d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=PAL['rust'])
    im = im.resize((W, H), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32) / 255
    speck = noise(H, W, seed, base=60, octaves=2)
    a *= (0.97 + 0.05 * speck)[..., None]
    return paper(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)), seed, grain=0.03)

# ---------------------------------------------------------------- 4 line drawing (eucalyptus sprig)
def line_drawing(W=900, H=1200, seed=41):
    S = 3; w, h = W * S, H * S; rng = np.random.default_rng(seed)
    im = Image.new('RGB', (w, h), PAL['paper']); d = ImageDraw.Draw(im); lw = int(3.6 * S)
    def bez(p0, p1, p2, p3, n=120):
        t = np.linspace(0, 1, n)[:, None]
        return ((1 - t) ** 3) * p0 + 3 * ((1 - t) ** 2) * t * p1 + 3 * (1 - t) * t * t * p2 + t ** 3 * p3
    P = lambda a, b: np.array([a * w, b * h])
    stems = [bez(P(0.42, 0.92), P(0.46, 0.70), P(0.30, 0.45), P(0.44, 0.10)),
             bez(P(0.40, 0.66), P(0.55, 0.62), P(0.66, 0.52), P(0.70, 0.36))]
    for si, st in enumerate(stems):
        d.line([tuple(p) for p in st], fill=PAL['ink'], width=lw, joint='curve')
        n = len(st)
        for k, i in enumerate(range(12 if si == 0 else 48, n - 4, 14 if si == 0 else 16)):
            p = st[i]; tg = st[min(n - 1, i + 2)] - st[max(0, i - 2)]; ang = math.atan2(tg[1], tg[0])
            for side in (-1, 1):
                a = ang + side * rng.uniform(1.0, 1.4); L = rng.uniform(0.055, 0.085) * w * (1.25 - 0.5 * i / n) * (1 if si == 0 else 0.8); R = L * 0.55
                c = p + np.array([math.cos(a), math.sin(a)]) * (L * 0.95)
                ts = np.linspace(0, 2 * math.pi, 80); ex = L * np.cos(ts); ey = R * np.sin(ts) * (1 - 0.25 * np.cos(ts))
                pts = [(c[0] + ex[j] * math.cos(a) - ey[j] * math.sin(a), c[1] + ex[j] * math.sin(a) + ey[j] * math.cos(a)) for j in range(80)]
                d.polygon(pts, fill=(208, 214, 192) if (k + side) % 3 else (226, 196, 170))
                d.line(pts + [pts[0]], fill=PAL['ink'], width=lw, joint='curve')
                d.line([tuple(p), (c[0] + 0.7 * L * math.cos(a), c[1] + 0.7 * L * math.sin(a))], fill=PAL['ink'], width=max(1, lw // 2))
    for st in stems: d.line([tuple(p) for p in st], fill=PAL['ink'], width=lw, joint='curve')
    d.line([(0.70 * w, 0.95 * h), (0.78 * w, 0.945 * h)], fill=PAL['terracotta'], width=lw)
    im = im.resize((W, H), Image.LANCZOS)
    return paper(im, seed, grain=0.02, mottle=0.03)

# ---------------------------------------------------------------- 5 vintage Mission Bay ballpark print
def ballpark(W=800, H=1200, seed=51):
    S = 2; w, h = W * S, H * S
    im = Image.new('RGB', (w, h), PAL['cream']); d = ImageDraw.Draw(im)
    orange, brick, navy, sage, cream = (226, 132, 58), (164, 70, 46), PAL['navy'], (150, 170, 140), PAL['cream']
    m = 0.06 * w
    d.rectangle([0, 0, w, 0.16 * h], fill=navy)
    f1 = font(int(0.105 * h / 1.0 * 0.62), True, True); txt = 'MISSION BAY'
    tw = d.textlength(txt, font=f1); d.text(((w - tw) / 2, 0.035 * h), txt, font=f1, fill=cream)
    sky_b = 0.62 * h
    r0 = 0.31 * w; d.ellipse([0.5 * w - r0, 0.45 * h - r0, 0.5 * w + r0, 0.45 * h + r0], fill=orange)
    for k in range(7):   # sun stripes
        yy = 0.50 * h + k * 0.018 * h * (1 + k * 0.25); d.rectangle([0, yy, w, yy + 0.006 * h * (1 + k * 0.4)], fill=cream)
    # distant bridge
    by = 0.585 * h
    T0, T1, top, deck = 0.05, 0.25, 0.46, by - 0.008 * h
    for tx in (T0, T1):
        d.rectangle([tx * w - 0.009 * w, top * h, tx * w + 0.009 * w, by], fill=sage)
        d.rectangle([tx * w - 0.012 * w, (top + 0.03) * h, tx * w + 0.012 * w, (top + 0.036) * h], fill=sage)
    d.rectangle([0, by - 0.012 * h, 0.32 * w, by - 0.004 * h], fill=sage)
    tt = np.linspace(0, 1, 50)
    main = [((T0 + (T1 - T0) * t) * w, (top + (deck / h - top - 0.012) * (1 - (2 * t - 1) ** 2)) * h) for t in tt]
    side = [((T0 - 0.12 * t) * w, (top + (deck / h - top) * t ** 0.8) * h) for t in tt]
    side2 = [((T1 + 0.12 * t) * w, (top + (deck / h - top) * t ** 0.8) * h) for t in tt]
    for pts in (main, side, side2): d.line(pts, fill=sage, width=int(0.006 * w))
    for k in range(1, 12):   # suspenders
        px, py = main[int(k * 49 / 12)]; d.line([(px, py), (px, deck)], fill=sage, width=max(1, int(0.002 * w)))
    # stadium
    sx0, sx1, sy0 = 0.30 * w, 1.02 * w, 0.47 * h
    d.polygon([(sx0, sky_b), (sx0, 0.52 * h), (0.42 * w, 0.49 * h), (sx1, sy0), (sx1, sky_b)], fill=brick)
    for k in range(8):   # arched openings
        ax = 0.36 * w + k * 0.08 * w; d.rectangle([ax, 0.535 * h, ax + 0.045 * w, 0.60 * h], fill=navy)
        d.pieslice([ax, 0.52 * h, ax + 0.045 * w, 0.55 * h], 180, 360, fill=navy)
    d.rectangle([0.30 * w, 0.43 * h, 0.37 * w, 0.52 * h], fill=brick)          # corner tower
    d.polygon([(0.29 * w, 0.43 * h), (0.335 * w, 0.395 * h), (0.38 * w, 0.43 * h)], fill=navy)
    for lx in (0.52, 0.78, 0.97):    # light towers
        d.rectangle([lx * w, 0.33 * h, lx * w + 0.008 * w, 0.48 * h], fill=navy)
        d.rectangle([lx * w - 0.035 * w, 0.31 * h, lx * w + 0.043 * w, 0.345 * h], fill=navy)
        for i in range(4):
            for j in range(2): d.rectangle([lx * w - 0.03 * w + i * 0.019 * w, 0.315 * h + j * 0.014 * h, lx * w - 0.02 * w + i * 0.019 * w, 0.324 * h + j * 0.014 * h], fill=cream)
    # water
    d.rectangle([0, sky_b, w, 0.90 * h], fill=navy)
    rng = np.random.default_rng(seed)
    for k in range(26):
        yy = sky_b + 0.012 * h + k * 0.011 * h; x0 = rng.uniform(-0.1, 0.9) * w; L = rng.uniform(0.05, 0.25) * w
        d.line([(x0, yy), (x0 + L, yy)], fill=(70, 90, 118), width=int(0.004 * w))
    bx, byy = 0.16 * w, 0.72 * h   # sailboat
    d.polygon([(bx, byy), (bx + 0.10 * w, byy), (bx + 0.085 * w, byy + 0.02 * h), (bx + 0.012 * w, byy + 0.02 * h)], fill=cream)
    d.polygon([(bx + 0.05 * w, byy - 0.004 * h), (bx + 0.05 * w, byy - 0.11 * h), (bx + 0.11 * w, byy - 0.006 * h)], fill=cream)
    d.polygon([(bx + 0.045 * w, byy - 0.006 * h), (bx + 0.045 * w, byy - 0.085 * h), (bx + 0.005 * w, byy - 0.008 * h)], fill=orange)
    # a baseball arcing over the bay (dotted path)
    for t in np.linspace(0.05, 0.75, 16):
        px, py = (0.62 - 0.55 * t) * w, (0.47 - 0.52 * t + 0.62 * t * t) * h; r = 0.004 * w; d.ellipse([px - r, py - r, px + r, py + r], fill=cream)
    f2 = font(int(0.034 * h), True, True); t2 = 'SAN FRANCISCO  ·  CALIFORNIA'
    tw = d.textlength(t2, font=f2); d.text(((w - tw) / 2, 0.925 * h), t2, font=f2, fill=navy)
    d.rectangle([m, 0.905 * h, w - m, 0.908 * h], fill=brick)
    im = im.resize((W, H), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32) / 255
    yy, xx = np.mgrid[0:H, 0:W]; dots = (np.sin(xx * 0.9) * np.sin(yy * 0.9) > 0.6)   # faint halftone
    a = a * (1 - 0.05 * dots[..., None]) * (0.96 + 0.06 * noise(H, W, seed + 3, base=40, octaves=2))[..., None]
    a = a * 0.93 + 0.07 * np.array([0.95, 0.88, 0.74])   # faded
    return paper(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)), seed, grain=0.03)

# ---------------------------------------------------------------- 6 sun over arches
def arch_sun(W=1000, H=1000, seed=61):
    S = 2; w, h = W * S, H * S
    im = Image.new('RGB', (w, h), PAL['cream']); d = ImageDraw.Draw(im)
    d.ellipse([0.36 * w, 0.18 * h, 0.64 * w, 0.46 * h], fill=PAL['terracotta'])
    cols = [PAL['sage_d'], PAL['mustard'], PAL['sage'], PAL['cream']]
    cx, base = 0.5 * w, 0.84 * h
    for i, r in enumerate([0.38, 0.29, 0.20, 0.11]):
        d.pieslice([cx - r * w, base - r * w, cx + r * w, base + r * w], 180, 360, fill=cols[i])
    d.rectangle([0.08 * w, base, 0.92 * w, base + 0.006 * h], fill=PAL['charcoal'])
    im = im.resize((W, H), Image.LANCZOS)
    return paper(im, seed, grain=0.03)

# ---------------------------------------------------------------- 7 topographic contour print
def topo(W=900, H=1200, seed=71):
    f = noise(H, W, seed, base=2, octaves=5, persist=0.45) * 0.8 + 0.2 * np.linspace(0, 1, W)[None, :]
    N = 22; v = f * N; gy, gx = np.gradient(v); g = np.hypot(gx, gy) + 1e-6
    band = v - np.floor(v); dist = np.minimum(band, 1 - band) / g
    line = np.clip(2.6 - dist, 0, 1)
    hi = (np.round(v).astype(int) % 4 == 0)
    bg = np.array(PAL['paper']) / 255.0
    img = np.broadcast_to(bg, (H, W, 3)).copy()
    ink = np.where(hi[..., None], np.array(PAL['terracotta']) / 255.0, np.array(PAL['charcoal']) / 255.0)
    lw = np.where(hi, 1.0, 0.9)
    img = img * (1 - (line * lw)[..., None]) + ink * (line * lw)[..., None]
    m = 50; img[:m] = img[-m:] = bg; img[:, :m] = img[:, -m:] = bg
    return paper(Image.fromarray((img * 255).astype(np.uint8)), seed, grain=0.02, mottle=0.03)

# ---------------------------------------------------------------- 8 bauhaus grid study
def grid_study(W=900, H=1200, seed=81):
    S = 2; w, h = W * S, H * S; rng = np.random.default_rng(seed)
    im = Image.new('RGB', (w, h), PAL['paper']); d = ImageDraw.Draw(im)
    cols = [PAL['terracotta'], PAL['sage'], PAL['mustard'], PAL['charcoal'], PAL['cream'], PAL['sage_d'], PAL['rust']]
    nx, ny, m = 3, 4, 0.09 * w; cw, ch = (w - 2 * m) / nx, (h - 2 * m) / ny; c = min(cw, ch)
    ox, oy = (w - c * nx) / 2, (h - c * ny) / 2
    for j in range(ny):
        for i in range(nx):
            X0, Y0 = ox + i * c, oy + j * c; bgc, fgc = rng.choice(len(cols), 2, replace=False)
            ci = int(c); tile = Image.new('RGB', (ci, ci), cols[bgc]); d = ImageDraw.Draw(tile); x0 = y0 = 0; c0 = c; c = ci
            kind = rng.integers(0, 4); q = rng.integers(0, 4)
            if kind == 0:   # quarter circle from a corner
                cxs, cys = [(x0, y0), (x0 + c, y0), (x0 + c, y0 + c), (x0, y0 + c)][q]
                d.ellipse([cxs - c, cys - c, cxs + c, cys + c], fill=cols[fgc])
            elif kind == 1:  # half circle
                a0 = [0, 90, 180, 270][q]; d.pieslice([x0, y0, x0 + c, y0 + c], a0, a0 + 180, fill=cols[fgc])
            elif kind == 2:  # circle
                d.ellipse([x0 + 0.18 * c, y0 + 0.18 * c, x0 + 0.82 * c, y0 + 0.82 * c], fill=cols[fgc])
            else:            # triangle
                pts = [(x0, y0 + c), (x0 + c, y0 + c), (x0 + c, y0), (x0, y0)]; del pts[q]; d.polygon(pts, fill=cols[fgc])
            im.paste(tile, (int(X0), int(Y0))); c = c0
    # tiles drawn whole; re-mask the outer margin (quarter circles may overrun)
    mk = Image.new('L', (w, h), 255); ImageDraw.Draw(mk).rectangle([ox, oy, ox + c * nx - 1, oy + c * ny - 1], fill=0)
    im.paste(Image.new('RGB', (w, h), PAL['paper']), (0, 0), mk)
    im = im.resize((W, H), Image.LANCZOS)
    return paper(im, seed, grain=0.03)

# ---------------------------------------------------------------- runner rug (flatweave)
def runner(W=512, H=1600, seed=91):
    rng = np.random.default_rng(seed)
    y = np.arange(H)[:, None]; x = np.arange(W)[None, :]
    char, cream, terra, sage = [np.array(c) / 255.0 for c in (PAL['charcoal'], (222, 212, 192), PAL['terracotta'], PAL['sage'])]
    img = np.broadcast_to(cream, (H, W, 3)).copy()
    img = np.where(((x < 34) | (x >= W - 34))[..., None], char, img)
    img = np.where((((x >= 44) & (x < 54)) | ((x >= W - 54) & (x < W - 44)))[..., None], terra, img)
    period = 200; yy = (y % period) - period / 2; xx = x - W / 2
    diamond = (np.abs(xx) / (W / 2 - 70) + np.abs(yy) / (period / 2 - 8))
    img = np.where(((diamond > 0.72) & (diamond < 0.84) & (np.abs(xx) < W / 2 - 64))[..., None], char, img)
    img = np.where(((diamond < 0.28))[..., None], terra, img)
    img = np.where(((diamond > 0.40) & (diamond < 0.48))[..., None], sage, img)
    weave = 0.06 * ((x % 4 < 2) ^ (y % 6 < 3)) + 0.05 * noise(H, W, seed, base=8, octaves=4)
    img = img * (0.92 + weave[..., None]) * (0.97 + 0.06 * noise(H, W, seed + 1, base=3, octaves=3))[..., None]
    img[:10] = img[-10:] = char * 0.9
    return Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))

ART = dict(landscape=landscape, colour_field=colour_field, mcm_shapes=mcm_shapes, line_drawing=line_drawing,
           ballpark=ballpark, arch_sun=arch_sun, topo=topo, grid_study=grid_study, runner=runner)

def path(outdir, name): return os.path.join(outdir, f'{name}.jpg')

def ensure(outdir, names=None, force=False):
    os.makedirs(outdir, exist_ok=True)
    for n in names or ART:
        p = path(outdir, n)
        if force or not os.path.exists(p): ART[n]().convert('RGB').save(p, quality=90)
    return {n: path(outdir, n) for n in ART}


# ------------------------------------------------------------------ materials
def _mat(name, col, rough=0.5, metal=0.0, coat=0.0, sheen=0.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.04
    if sheen: b.inputs['Sheen Weight'].default_value = sheen
    return m

def _wood(name, c0, c1, rough=0.45, scale=(1, 1, 1), wave=18.0, dir='X'):
    m = bpy.data.materials.get(name)
    if m: return m
    m = _mat(name, c0, rough); nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = scale
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = dir
    wv.inputs['Scale'].default_value = wave; wv.inputs['Distortion'].default_value = 6; wv.inputs['Detail'].default_value = 3
    rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color = (*c0, 1); rp.color_ramp.elements[1].color = (*c1, 1)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], wv.inputs['Vector'])
    nt.links.new(wv.outputs['Fac'], rp.inputs['Fac']); nt.links.new(rp.outputs['Color'], b.inputs['Base Color'])
    return m

def _weave(name, c0, c1, scale=60.0, rough=0.85, bump=0.4):
    """Basket / coir weave: two crossing band textures -> colour ramp + bump (object coords)."""
    m = bpy.data.materials.get(name)
    if m: return m
    m = _mat(name, c0, rough); nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    w1 = nt.nodes.new('ShaderNodeTexWave'); w1.bands_direction = 'Z'; w2 = nt.nodes.new('ShaderNodeTexWave'); w2.bands_direction = 'X'
    for w, s in ((w1, scale), (w2, scale * 0.7)):
        w.wave_type = 'BANDS'; w.inputs['Scale'].default_value = s; w.inputs['Distortion'].default_value = 0.6
        nt.links.new(tc.outputs['Object'], w.inputs['Vector'])
    w3 = nt.nodes.new('ShaderNodeTexWave'); w3.bands_direction = 'Y'; w3.wave_type = 'BANDS'; w3.inputs['Scale'].default_value = scale * 0.7
    w3.inputs['Distortion'].default_value = 0.6; nt.links.new(tc.outputs['Object'], w3.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MULTIPLY'; mx2 = nt.nodes.new('ShaderNodeMath'); mx2.operation = 'MAXIMUM'
    nt.links.new(w2.outputs['Fac'], mx2.inputs[0]); nt.links.new(w3.outputs['Fac'], mx2.inputs[1])
    nt.links.new(w1.outputs['Fac'], mx.inputs[0]); nt.links.new(mx2.outputs[0], mx.inputs[1])
    rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color = (*c1, 1); rp.color_ramp.elements[1].color = (*c0, 1)
    nt.links.new(mx.outputs[0], rp.inputs['Fac']); nt.links.new(rp.outputs['Color'], b.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.004
    nt.links.new(mx.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m

def _img_mat(name, path, rough=0.6, coat=0.0, ext='EXTEND'):
    m = bpy.data.materials.get(name)
    if m: return m
    m = _mat(name, (0.8, 0.8, 0.8), rough, coat=coat); nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(path, check_existing=True); tx.extension = ext
    tx.image.colorspace_settings.name = 'sRGB'; tx.interpolation = 'Cubic'
    nt.links.new(tx.outputs['Color'], b.inputs['Base Color'])
    return m

def materials():
    M = {}
    M['oak'] = _wood('decor_oak', (0.60, 0.44, 0.27), (0.48, 0.33, 0.19), 0.45, scale=(1, 1, 1), wave=40.0)
    M['black'] = _mat('decor_black', (0.018, 0.018, 0.02), 0.35)
    M['brass'] = bpy.data.materials.get('brass') or _mat('decor_brass', (0.78, 0.58, 0.30), 0.3, 1.0)
    M['matboard'] = _mat('decor_matboard', (0.90, 0.89, 0.86), 0.9)
    M['backing'] = _mat('decor_backing', (0.35, 0.28, 0.20), 0.9)
    M['coir'] = _weave('decor_coir', (0.50, 0.36, 0.20), (0.30, 0.20, 0.10), scale=140.0, rough=0.95, bump=0.6)
    M['basket'] = _weave('decor_basket', (0.66, 0.52, 0.33), (0.30, 0.20, 0.11), scale=30.0, rough=0.85, bump=0.9)
    M['seagrass'] = _weave('decor_seagrass', (0.58, 0.52, 0.35), (0.28, 0.24, 0.14), scale=28.0, rough=0.85, bump=0.9)
    M['wool_t'] = _weave('decor_wool_terra', (0.58, 0.29, 0.17), (0.40, 0.18, 0.10), scale=45.0, rough=1.0, bump=0.8)
    M['wool_c'] = _weave('decor_wool_cream', (0.86, 0.82, 0.74), (0.64, 0.60, 0.52), scale=45.0, rough=1.0, bump=0.8)
    M['ceramic_c'] = _mat('decor_ceramic_cream', (0.86, 0.82, 0.74), 0.3)
    M['ceramic_s'] = _mat('decor_ceramic_sage', (0.45, 0.52, 0.42), 0.35)
    M['ceramic_t'] = _mat('decor_ceramic_terra', (0.58, 0.30, 0.19), 0.55)
    M['ceramic_k'] = _mat('decor_ceramic_char', (0.10, 0.10, 0.10), 0.4)
    M['wax'] = _mat('decor_wax', (0.92, 0.88, 0.80), 0.5)
    M['twig'] = _mat('decor_twig', (0.30, 0.21, 0.13), 0.8)
    M['leaf'] = _mat('decor_leaf', (0.06, 0.17, 0.05), 0.45)
    M['leaf2'] = _mat('decor_leaf2', (0.09, 0.22, 0.07), 0.5)
    M['book_t'] = _mat('decor_book_terra', (0.55, 0.26, 0.16), 0.7); M['book_c'] = _mat('decor_book_cream', (0.84, 0.80, 0.70), 0.7)
    M['book_k'] = _mat('decor_book_char', (0.12, 0.12, 0.13), 0.7); M['book_s'] = _mat('decor_book_sage', (0.40, 0.47, 0.37), 0.7)
    M['runner'] = _img_mat('decor_runner', os.path.join(TEX, 'runner.jpg'), 0.95)
    return M

# ------------------------------------------------------------------ mesh helpers
def _box(bm, cx, cy, cz, sx, sy, sz, mi=0):
    vs = [bm.verts.new((cx + dx * sx / 2, cy + dy * sy / 2, cz + dz * sz / 2)) for dx in (-1, 1) for dy in (-1, 1) for dz in (-1, 1)]
    for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        bm.faces.new([vs[i] for i in f]).material_index = mi

def _obj(name, bm, mats, loc=(0, 0, 0), rotz=0.0, smooth=False):
    me = bpy.data.meshes.new(name); bm.normal_update(); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    if smooth:
        for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); o.location = loc; o.rotation_euler = (0, 0, rotz); C.objects.link(o); return o

def _cyl(name, x, y, z0, r, h, m, verts=32, r_top=None, rot=(0, 0, 0), bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=verts, radius1=r, radius2=r if r_top is None else r_top, depth=h)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, h / 2))
    o = _obj(name, bm, [m], (x, y, z0)); o.rotation_euler = rot
    for p in o.data.polygons: p.use_smooth = len(p.vertices) == 4
    if bevel:
        bv = o.modifiers.new('bv', 'BEVEL'); bv.width = bevel; bv.segments = 2; bv.limit_method = 'ANGLE'
    return o

def _lathe(name, prof, x, y, z0, m, segs=32):
    """Revolve a (r, z) profile (bottom to top, outside then back down inside) around z."""
    bm = bmesh.new(); rings = []
    for k in range(segs):
        a = 2 * math.pi * k / segs; rings.append([bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for r, z in prof])
    n = len(prof)
    for k in range(segs):
        A, B = rings[k], rings[(k + 1) % segs]
        for i in range(n - 1):
            if A[i].co.xy.length < 1e-6 and A[i + 1].co.xy.length < 1e-6: continue
            try: bm.faces.new((A[i], B[i], B[i + 1], A[i + 1]))
            except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    o = _obj(name, bm, [m], (x, y, z0), smooth=True); return o

# ------------------------------------------------------------------ framed art
FRAMES = {'oak': (0.022, 0.030), 'black': (0.018, 0.028), 'brass': (0.012, 0.022), 'float': (0.012, 0.045)}

def artwork(name, img, at, normal, zc, iw, ih, mat_w=0.0, style='black', canvas=False, proud=0.008):
    """A framed picture hung flat on a wall. at = (x, y) on the wall face, normal = unit xy vector out of the wall,
    zc = centre height, iw x ih = visible image size; mat_w = white mat border; style = oak/black/brass/float."""
    M = MATS; fw, fd = FRAMES[style]
    fmat = M['oak'] if style in ('oak', 'float') else M[style]
    gap = 0.008 if style == 'float' else 0.0
    W, H = iw + 2 * mat_w + 2 * gap, ih + 2 * mat_w + 2 * gap            # inside of the frame
    OW, OH = W + 2 * fw, H + 2 * fw
    bm = bmesh.new(); y0 = -fd / 2                                          # local: wall at y=0, viewer at -y
    for sx in (-1, 1): _box(bm, sx * (W / 2 + fw / 2), y0, 0, fw, fd, OH, 0)
    for sz in (-1, 1): _box(bm, 0, y0, sz * (H / 2 + fw / 2), W, fd, fw, 0)
    _box(bm, 0, -0.003, 0, W, 0.004, H, 2)                                  # backing board
    if canvas:   # stretched canvas in a floater frame: image wraps onto a 3.5 cm deep box
        cd = 0.035; _box(bm, 0, -cd / 2 - 0.004, 0, iw, cd, ih, 3)
        front = -cd - 0.0045
    else:
        md = -fd + 0.008
        if mat_w > 0:
            for sx in (-1, 1): _box(bm, sx * (W / 2 - mat_w / 2), md, 0, mat_w, 0.003, H, 1)
            for sz in (-1, 1): _box(bm, 0, md, sz * (H / 2 - mat_w / 2), W - 2 * mat_w, 0.003, mat_w, 1)
        front = md + 0.0025
    uv = bm.loops.layers.uv.new('UVMap')
    vs = [bm.verts.new((sx * iw / 2, front, sz * ih / 2)) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    f = bm.faces.new(vs); f.material_index = 4
    for l, (u, v) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uv].uv = (u, v)
    for l2 in bm.faces:
        if l2 is not f:
            for l in l2.loops: l[uv].uv = (0.5, 0.5) if not canvas else (0.02, 0.5)
    art = _img_mat(f'decor_art_{img}', os.path.join(TEX, f'{img}.jpg'), 0.85 if canvas else 0.5, coat=0.0 if canvas else 0.35)
    nx, ny = normal; rot = math.atan2(nx, -ny)
    loc = (at[0] + nx * proud, at[1] + ny * proud, zc)
    o = _obj(f'Decor art {name}', bm, [fmat, M['matboard'], M['backing'], art, art], loc, rot)
    return o, (OW, OH)

def picture_light(name, at, normal, ztop, width, watts=4.0):
    """Battery LED picture light clipped above a frame: brass bar on a short arm, small warm area light."""
    nx, ny = normal; rot = math.atan2(nx, -ny); M = MATS
    bm = bmesh.new()
    _box(bm, 0, -0.012, 0.02, 0.03, 0.024, 0.05, 0)                        # clip plate on the frame top
    _box(bm, 0, -0.07, 0.035, 0.012, 0.12, 0.010, 0)                       # arm
    o = _obj(f'Decor {name} arm', bm, [M['brass']], (at[0] + nx * 0.008, at[1] + ny * 0.008, ztop), rot)
    bar = _cyl(f'Decor {name} bar', 0, 0, 0, 0.018, width, M['brass'], verts=20)
    bar.rotation_euler = (0, math.pi / 2, rot); bar.location = (at[0] + nx * 0.13 - math.cos(rot) * width / 2, at[1] + ny * 0.13 - math.sin(rot) * width / 2, ztop + 0.035)
    ld = bpy.data.lights.new(f'Decor {name} L', 'AREA'); ld.shape = 'RECTANGLE'; ld.size = width * 0.9; ld.size_y = 0.02
    ld.energy = watts; ld.color = (1.0, 0.86, 0.68); ld.spread = math.radians(120)
    L = bpy.data.objects.new(f'Decor {name} L', ld); C.objects.link(L)
    L.location = (at[0] + nx * 0.12, at[1] + ny * 0.12, ztop + 0.02)
    tgt = Vector((at[0], at[1], ztop - 0.45)); L.rotation_euler = (tgt - L.location).to_track_quat('-Z', 'Y').to_euler()
    try: L.visible_glossy = True
    except Exception: pass
    return L

# ------------------------------------------------------------------ accessories
def rug(name, cx, cy, w, d, rot, m, h=0.008, bevel=0.004):
    bm = bmesh.new(); _box(bm, 0, 0, h / 2, w, d, h, 0)
    uv = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        for l in f.loops: l[uv].uv = (l.vert.co.x / w + 0.5, l.vert.co.y / d + 0.5)
    o = _obj(f'Decor {name}', bm, [m], (cx, cy, 0.0), math.radians(rot))
    if bevel: bv = o.modifiers.new('bv', 'BEVEL'); bv.width = bevel; bv.segments = 2
    return o

def basket(name, x, y, r, h, m, flare=1.08):
    t = 0.008
    prof = [(0.0, 0.0), (r * 0.92, 0.0), (r, 0.03), (r * flare, h), (r * flare + 0.006, h + 0.012), (r * flare - t, h), (r - t, 0.03 + t), (0.0, 0.03 + t)]
    return _lathe(f'Decor {name}', prof, x, y, 0.0, m, segs=40)

def _hash_noise(v, k=7.0):
    return (math.sin(v.x * k + 1.3) * math.cos(v.y * k * 1.1 - 0.7) + math.sin(v.z * k * 1.7 + v.x * 3.1)) * 0.5

def bunched_throw(name, x, y, z, r, m, squash=0.55, seed=1.0):
    """A loosely bunched knit throw: a lumpy squashed blob (smooth-shaded icosphere with folds)."""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r)
    for v in bm.verts:
        n = v.co.normalized(); d = 0.16 * _hash_noise(v.co * (1 / r) + Vector((seed, 0, 0)), 3.0) + 0.06 * _hash_noise(v.co * (1 / r), 9.0)
        v.co = v.co * (1 + d); v.co.z *= squash
        if v.co.z < -r * squash * 0.35: v.co.z = -r * squash * 0.35 + (v.co.z + r * squash * 0.35) * 0.2
    return _obj(name, bm, [m], (x, y, z), smooth=True)

def draped_flap(name, x, y, zrim, r, ang, width, drop, m):
    """A blanket fold hanging over a basket rim at angle ang (radians): curved strip + solidify."""
    bm = bmesh.new(); nu, nv = 10, 6; rows = []
    prof = [(-0.05, 0.03), (-0.02, 0.045), (0.005, 0.04), (0.02, 0.02), (0.028, -0.02)] + [(0.03 + 0.004 * t, -0.02 - drop * t / 4) for t in range(1, 5)]
    for i, (dr, dz) in enumerate(prof):
        row = []
        for j in range(nv + 1):
            s = (j / nv - 0.5) * width; a = ang + s / r; rr = r + dr + 0.006 * math.sin(j * 1.9 + i)
            row.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), dz + 0.008 * math.sin(j * 2.3 + i * 0.7))))
        rows.append(row)
    for i in range(len(rows) - 1):
        for j in range(nv): bm.faces.new((rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]))
    o = _obj(name, bm, [m], (x, y, zrim), smooth=True)
    so = o.modifiers.new('so', 'SOLIDIFY'); so.thickness = 0.012; so.offset = 0
    sd = o.modifiers.new('sd', 'SUBSURF'); sd.levels = 1; sd.render_levels = 1
    return o

def leaf_mesh(L=0.24, W=0.15):
    """A shared fiddle-leaf-fig style leaf: violin-shaped blade with a slight cup and midrib fold, ~100 faces."""
    me = bpy.data.meshes.get('decor_leaf_fig')
    if me: return me
    bm = bmesh.new(); nu, nv = 10, 6; rows = []
    for i in range(nu + 1):
        u = i / nu; half = W / 2 * (math.sin(math.pi * u ** 0.8) ** 0.9) * (1 - 0.18 * math.exp(-((u - 0.45) / 0.12) ** 2))
        row = []
        for j in range(-nv, nv + 1):
            v = j / nv; xx = v * half; zz = 0.012 * (abs(v) ** 1.5) * (half / (W / 2) + 0.2) - 0.006 * (1 - abs(v)); yy = u * L
            zz -= 0.03 * u * u
            row.append(bm.verts.new((xx, yy, zz)))
        rows.append(row)
    for i in range(nu):
        for j in range(2 * nv):
            try: bm.faces.new((rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]))
            except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    me = bpy.data.meshes.new('decor_leaf_fig'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return me

def fig_tree(name, x, y, h=1.65, seed=7):
    """Fiddle-leaf fig in a seagrass belly basket: three stems, ~48 instanced leaves."""
    M = MATS; rnd = random.Random(seed)
    basket(f'{name} basket', x, y, 0.20, 0.36, M['seagrass'], flare=1.12)
    _cyl(f'Decor {name} soil', x, y, 0.30, 0.205, 0.02, MATS['twig'], verts=24)
    me = leaf_mesh(); k = 0
    for s in range(3):
        a = 2 * math.pi * s / 3 + 0.4; lean = rnd.uniform(0.06, 0.14); top = h * rnd.uniform(0.82, 1.0)
        bx, by = x + 0.04 * math.cos(a), y + 0.04 * math.sin(a)
        tx, ty = bx + lean * math.cos(a) * top, by + lean * math.sin(a) * top
        st = _cyl(f'Decor {name} stem{s}', 0, 0, 0, 0.012, 1.0, MATS['twig'], verts=8, r_top=0.007)
        v = Vector((tx - bx, ty - by, top - 0.3)); st.scale = (1, 1, v.length)
        st.location = (bx, by, 0.3); st.rotation_euler = v.to_track_quat('Z', 'Y').to_euler()
        n = 20
        for i in range(n):
            u = 0.25 + 0.75 * i / (n - 1); px, py, pz = bx + (tx - bx) * u, by + (ty - by) * u, 0.3 + (top - 0.3) * u
            o = bpy.data.objects.new(f'Decor {name} leaf{k}', me); C.objects.link(o); k += 1
            o.location = (px, py, pz); yaw = rnd.uniform(0, 2 * math.pi) + i * 2.4
            o.rotation_euler = (math.radians(rnd.uniform(-35, 25) + (20 if i == n - 1 else 0)), 0, yaw)
            sc = rnd.uniform(0.85, 1.2) * (0.85 + 0.4 * (1 - abs(u - 0.6))); o.scale = (sc, sc, sc)
    if not me.materials: me.materials.append(MATS['leaf'])

def candle_tray(x, y, z):
    M = MATS
    _lathe('Decor candle tray', [(0, 0), (0.07, 0), (0.075, 0.012), (0.068, 0.012), (0.062, 0.004), (0, 0.004)], x, y, z, M['brass'], 32)
    _cyl('Decor candle tall', x - 0.022, y - 0.012, z + 0.004, 0.028, 0.13, M['wax'], 24)
    _cyl('Decor candle short', x + 0.028, y + 0.02, z + 0.004, 0.028, 0.075, M['wax'], 24)

def vase_branches(x, y, z, seed=3):
    M = MATS; rnd = random.Random(seed)
    prof = [(0, 0), (0.045, 0), (0.062, 0.05), (0.066, 0.12), (0.05, 0.21), (0.026, 0.27), (0.03, 0.29), (0.022, 0.29), (0.018, 0.27), (0, 0.27)]
    _lathe('Decor bookcase vase', prof, x, y, z, M['ceramic_t'], 32)
    for i in range(4):   # dried branches
        a = rnd.uniform(0, 2 * math.pi); tl = math.radians(rnd.uniform(8, 24)); L = rnd.uniform(0.32, 0.5)
        b = _cyl(f'Decor branch{i}', x, y, z + 0.12, 0.004, L, M['twig'], verts=6, r_top=0.0015)
        b.rotation_euler = (tl * math.cos(a), tl * math.sin(a), 0)
        for j in range(5):   # small seed heads / leaves along each branch
            u = 0.45 + 0.5 * j / 4; dx = math.sin(tl * math.sin(a)) * L * u; dy = -math.sin(tl * math.cos(a)) * L * u
            bpy.ops.mesh.primitive_ico_sphere_add(radius=0.012, subdivisions=1, location=(x + dx, y + dy, z + 0.12 + L * u * math.cos(tl)))
            s = bpy.context.active_object; s.name = f'Decor branch{i}_{j}'; util.put(s, C); s.scale = (1, 0.5, 1.4)
            s.data.materials.append(M['ceramic_c' if i % 2 else 'twig'])

def book_stack(x, y, z, rot, books, name='books'):
    M = MATS; zz = z
    for i, (w, d, t, m) in enumerate(books):
        bm = bmesh.new(); _box(bm, 0, 0, t / 2, w, d, t, 0)
        o = _obj(f'Decor {name}{i}', bm, [M[m]], (x, y, zz), math.radians(rot + (i * 7 % 11) - 5)); zz += t
        bv = o.modifiers.new('bv', 'BEVEL'); bv.width = 0.002; bv.segments = 1
    return zz

# ------------------------------------------------------------------ geometry helpers on the spec walls
def on_wall(a, b, s):
    """Point at parameter s (metres from a) along wall face a->b."""
    L = math.dist(a, b); return (a[0] + (b[0] - a[0]) * s / L, a[1] + (b[1] - a[1]) * s / L)

def y_on(a, b, x): return a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0])
def x_on(a, b, y): return a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1])


# ------------------------------------------------------------------ placement
def wall_n(a, b, inside):
    dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy); n = (dy / L, -dx / L)
    if (inside[0] - a[0]) * n[0] + (inside[1] - a[1]) * n[1] < 0: n = (-n[0], -n[1])
    return n

# wall faces from the spec 'walls' polygons (metres, plan coordinates)
CORR = ((5.264, 4.165), (7.331, 4.174), (6.0, 3.6))      # bedroom-2 wall at the end of the hall / corridor corner
HALL_E = ((6.322, 1.231), (6.331, 2.074), (5.6, 1.6))    # hall east, between W/D and coat-closet doors
HALL_W = ((4.884, 1.983), (4.884, 3.116), (5.6, 2.5))    # hall west, between bath door and corridor
LIV_W = ((7.331, 4.174), (7.331, 7.529), (8.0, 5.5))     # living-room west wall behind the Togo
DESK = ((8.248, 2.14), (14.306, 2.14), (13.0, 3.0))      # kitchen wall at the east end, above desk 2

def hang(name, wall, along, zc, img, iw, ih, mat_w, style, canvas=False, by='x'):
    a, b, ins = wall; n = wall_n(a, b, ins)
    p = (along, y_on(a, b, along)) if by == 'x' else (x_on(a, b, along), along)
    return artwork(name, img, p, n, zc, iw, ih, mat_w, style, canvas)

MATS = {}
def apply(ctx):
    global C, MATS
    ensure(TEX)
    C = util.coll('Decor'); MATS = materials(); M = MATS
    # 1. corridor corner: a tight gallery on the bedroom-2 wall, centred on the wall, eye level 1.5 m
    o, (bw, bh) = hang('corridor landscape', CORR, 6.10, 1.50, 'landscape', 0.72, 0.48, 0.10, 'black')
    hang('corridor arch sun', CORR, 6.86, 1.50 + 0.03 + 0.192, 'arch_sun', 0.22, 0.22, 0.06, 'oak')
    hang('corridor topo', CORR, 6.86, 1.50 - 0.03 - 0.242, 'topo', 0.24, 0.32, 0.06, 'oak')
    a, b, ins = CORR; picture_light('corridor picture light', (6.10, y_on(a, b, 6.10)), wall_n(a, b, ins), 1.50 + bh / 2, 0.36, 5.0)
    # 2. hall walls between the doors
    hang('hall ballpark', HALL_E, 1.652, 1.48, 'ballpark', 0.30, 0.45, 0.06, 'black', by='y')
    hang('hall eucalyptus', HALL_W, 2.55, 1.48, 'line_drawing', 0.36, 0.48, 0.07, 'oak', by='y')
    # 3. living room: big colour-field canvas over the Togo; a pair of prints above desk 2
    hang('living colour field', LIV_W, 5.45, 1.56, 'colour_field', 1.30, 0.975, 0.0, 'float', canvas=True, by='y')
    hang('desk grid study', DESK, 13.41 - 0.27, 1.68, 'grid_study', 0.30, 0.40, 0.06, 'oak')
    hang('desk shapes', DESK, 13.41 + 0.27, 1.68, 'mcm_shapes', 0.30, 0.40, 0.06, 'oak')
    # floor: coir doormat inside the entry, flatweave runner up the hall
    rug('doormat', 5.442, 0.52, 0.80, 0.50, 0, M['coir'], h=0.016, bevel=0.006)
    rug('hall runner', 5.60, 1.95, 0.70, 2.20, 0, M['runner'], h=0.007, bevel=0.003)
    # living room: fiddle-leaf fig in the north-east corner, basket of throws beside the Togo
    fig_tree('fig', 13.74, 5.90, 1.65)
    basket('throw basket', 8.08, 6.92, 0.19, 0.36, M['basket'])
    bunched_throw('Decor throw cream', 8.08, 6.92, 0.37, 0.185, M['wool_c'], 0.45, 0.0)
    draped_flap('Decor throw fold', 8.08, 6.92, 0.36, 0.205, math.radians(-120), 0.24, 0.22, M['wool_c'])
    draped_flap('Decor throw terracotta', 8.08, 6.92, 0.375, 0.205, math.radians(-25), 0.30, 0.15, M['wool_t'])
    # cabinet top (z 1.0, between the monstera and the money tree) and bookcase top (z 1.8, beside the croton)
    candle_tray(7.64, 7.03, 1.0005)
    vase_branches(14.12, 4.98, 1.8005)
    z = book_stack(14.12, 5.56, 1.8005, 90, [(0.24, 0.17, 0.03, 'book_k'), (0.22, 0.16, 0.025, 'book_t')])
    _lathe('Decor bookcase bowl', [(0, 0), (0.03, 0), (0.06, 0.03), (0.07, 0.05), (0.064, 0.05), (0.055, 0.032), (0, 0.008)], 14.12, 5.56, z, M['ceramic_s'], 32)

if __name__ == '__main__':   # regenerate the artwork textures:  python decor.py [names]
    import sys
    ensure(TEX, sys.argv[1].split(',') if len(sys.argv) > 1 else None, force=True); print('wrote', TEX)
