"""Original artwork textures for the decor layer, drawn with PIL/numpy (no external images).
make_all(outdir) writes the JPEGs; decor.py calls ensure(outdir) to (re)generate any that are missing.
Run directly to regenerate everything:  python decor_art.py [outdir]"""
import os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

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
    top, mid, hor = np.array([0.17, 0.20, 0.26]), np.array([0.46, 0.44, 0.48]), np.array([0.90, 0.72, 0.58])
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
              (0.83, 0.12, np.array([0.07, 0.08, 0.09]))]
    for i, (base, amp, col) in enumerate(layers):
        r = noise1d(W, seed + 20 + i, base=3 + i, octaves=7)
        ridge = base - amp * r - 0.02 * np.sin(np.linspace(0, 3.0 + i, W) + i)
        below = (y >= ridge[None, :])
        depth = np.clip((y - ridge[None, :]) / 0.13, 0, 1)
        fog = (0.75 - 0.12 * i) * depth ** 1.4
        c = col[None, None, :] * (1 - fog[..., None]) + haze * fog[..., None]
        if i == len(layers) - 1:   # conifer silhouettes on the nearest ridge
            rng = np.random.default_rng(seed + 99); tree = np.zeros((H, W), bool)
            for _ in range(70):
                tx = rng.uniform(0, 1); th = rng.uniform(0.04, 0.11); tw = th * rng.uniform(0.22, 0.32) * H / W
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
    im = Image.new('RGB', (w, h), PAL['paper']); d = ImageDraw.Draw(im); lw = int(2.2 * S)
    def bez(p0, p1, p2, p3, n=120):
        t = np.linspace(0, 1, n)[:, None]
        return ((1 - t) ** 3) * p0 + 3 * ((1 - t) ** 2) * t * p1 + 3 * (1 - t) * t * t * p2 + t ** 3 * p3
    P = lambda a, b: np.array([a * w, b * h])
    stems = [bez(P(0.46, 0.92), P(0.50, 0.70), P(0.38, 0.45), P(0.56, 0.12)),
             bez(P(0.47, 0.70), P(0.60, 0.60), P(0.70, 0.45), P(0.74, 0.30))]
    for st in stems:
        d.line([tuple(p) for p in st], fill=PAL['ink'], width=lw, joint='curve')
        n = len(st)
        for k, i in enumerate(range(12, n - 4, 14)):
            p = st[i]; tg = st[min(n - 1, i + 2)] - st[max(0, i - 2)]; ang = math.atan2(tg[1], tg[0])
            for side in (-1, 1):
                a = ang + side * rng.uniform(1.0, 1.4); L = rng.uniform(0.055, 0.085) * w * (1.25 - 0.5 * i / n); R = L * 0.55
                c = p + np.array([math.cos(a), math.sin(a)]) * (L * 0.95)
                ts = np.linspace(0, 2 * math.pi, 80); ex = L * np.cos(ts); ey = R * np.sin(ts) * (1 - 0.25 * np.cos(ts))
                pts = [(c[0] + ex[j] * math.cos(a) - ey[j] * math.sin(a), c[1] + ex[j] * math.sin(a) + ey[j] * math.cos(a)) for j in range(80)]
                d.line(pts + [pts[0]], fill=PAL['ink'], width=lw, joint='curve')
                d.line([tuple(p), (c[0] + 0.7 * L * math.cos(a), c[1] + 0.7 * L * math.sin(a))], fill=PAL['ink'], width=max(1, lw // 2))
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
    d.ellipse([0.22 * w, 0.22 * h, 0.78 * w, 0.78 * h], fill=orange)
    for k in range(7):   # sun stripes
        yy = 0.50 * h + k * 0.018 * h * (1 + k * 0.25); d.rectangle([0, yy, w, yy + 0.006 * h * (1 + k * 0.4)], fill=cream)
    # distant bridge
    by = 0.585 * h
    for tx in (0.10, 0.40):
        d.rectangle([tx * w, 0.43 * h, tx * w + 0.018 * w, by], fill=sage)
    d.rectangle([0, by - 0.012 * h, w, by - 0.004 * h], fill=sage)
    for a, b in ((0.10, 0.40), (-0.2, 0.10), (0.40, 0.70)):
        pts = [((a + (b - a) * t) * w + 0.009 * w, (0.435 + 0.14 * (1 - (2 * t - 1) ** 2) if a >= 0.1 and b <= 0.4 else 0.435 + 0.14 * (t if a < 0.1 else 1 - t)) * h) for t in np.linspace(0, 1, 40)]
        d.line(pts, fill=sage, width=int(0.006 * w))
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
    d.ellipse([0.255 * w - 0.018 * w, 0.30 * h - 0.018 * w, 0.255 * w + 0.018 * w, 0.30 * h + 0.018 * w], fill=cream)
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
    line = np.clip(1.4 - dist, 0, 1)
    hi = (np.floor(v).astype(int) % 5 == 0)
    bg = np.array(PAL['paper']) / 255.0
    img = np.broadcast_to(bg, (H, W, 3)).copy()
    ink = np.where(hi[..., None], np.array(PAL['terracotta']) / 255.0, np.array(PAL['charcoal']) / 255.0)
    lw = np.where(hi, 1.0, 0.75)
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
            x0, y0 = ox + i * c, oy + j * c; bgc, fgc = rng.choice(len(cols), 2, replace=False)
            d.rectangle([x0, y0, x0 + c, y0 + c], fill=cols[bgc]); kind = rng.integers(0, 4); q = rng.integers(0, 4)
            if kind == 0:   # quarter circle from a corner
                cxs, cys = [(x0, y0), (x0 + c, y0), (x0 + c, y0 + c), (x0, y0 + c)][q]
                d.pieslice([cxs - c, cys - c, cxs + c, cys + c], 0, 360, fill=cols[fgc]); d.rectangle([x0 - c, y0 - c, x0, y0 + 2 * c], fill=None)
            elif kind == 1:  # half circle
                a0 = [0, 90, 180, 270][q]; d.pieslice([x0, y0, x0 + c, y0 + c], a0, a0 + 180, fill=cols[fgc])
            elif kind == 2:  # circle
                d.ellipse([x0 + 0.18 * c, y0 + 0.18 * c, x0 + 0.82 * c, y0 + 0.82 * c], fill=cols[fgc])
            else:            # triangle
                pts = [(x0, y0 + c), (x0 + c, y0 + c), (x0 + c, y0), (x0, y0)]; del pts[q]; d.polygon(pts, fill=cols[fgc])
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

if __name__ == '__main__':
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'textures', 'decor')
    ensure(out, sys.argv[2].split(',') if len(sys.argv) > 2 else None, force=True); print('wrote', out)
