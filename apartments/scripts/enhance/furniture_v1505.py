"""Furniture detail layer for Verde #1505, "Bay light" (coastal modern: pale oak, chalk white, Bay blue-grey, oat
linen, cane, jute). Reuses the 402 builders in enhance/furniture.py (glass dining table, desks, office chairs, TV,
floor lamp) and the 1208 soft-goods pieces in enhance/furniture_v1208.py (sleeper sofa, super king bed), re-dressed
in this unit's materials, and adds unit-specific pieces: cane-back oak dining chairs, a woven rattan plug-in pendant
with its cord swagged to the south wall, oak nightstands with cane drawer fronts, ribbed stoneware table lamps, an
arched oak leaning mirror, a laptop set-up on the living-room desk, a blue-grey grasscloth peel-and-stick accent wall,
and three rugs (chunky jute 8x10 in the living room, two flat-weaves in the bedrooms).
The Togo modules (togo.py) are recoloured to a warm oat microfibre; their shape is untouched.
Every piece sits inside its spec footprint, parented to an empty at the spec position/rotation (back toward local +y,
as in build.py). Originals are hidden; build.py's lamp light objects are kept. Collection 'FurnitureDetail'.
Textures (PIL) go in textures/furniture_v1505/; run as plain python to regenerate them:  python furniture_v1505.py"""
import math, os, random
import numpy as np
try:
    import bpy, bmesh
    from mathutils import Vector
    from enhance import util
    from enhance import furniture as f4
    from enhance import furniture_v1208 as fu
except ImportError:   # plain python: texture generation only
    bpy = None

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.normpath(os.path.join(HERE, '..', '..', 'textures', 'furniture_v1505'))
H = 2.80

# ------------------------------------------------------------------ textures (PIL, original)
def _srgb(a): return np.where(a <= 0.0031308, a * 12.92, 1.055 * np.power(np.clip(a, 0, 1), 1 / 2.4) - 0.055)
def _u8(a): return (np.clip(a, 0, 1) * 255).astype(np.uint8)

def _vnoise(h, w, seed, base=4, octaves=4, persist=0.5):
    from PIL import Image
    rng = np.random.default_rng(seed); out = np.zeros((h, w), np.float32); amp = 1.0; tot = 0.0
    for o in range(octaves):
        k = base * 2 ** o
        g = rng.random((k + 1, k + 1)).astype(np.float32)
        out += amp * np.asarray(Image.fromarray(g, 'F').resize((w, h), Image.BICUBIC)); tot += amp; amp *= persist
    out /= tot; return (out - out.min()) / max(1e-6, out.max() - out.min())

def make_cane(path, N=512, cells=8, seed=3):
    """Tileable Viennese cane webbing (RGBA): paired horizontal and vertical strands and two diagonals leave
    octagonal holes; each strand is shaded like a flat glossy reed. One tile = `cells` x `cells` holes."""
    from PIL import Image
    rng = np.random.default_rng(seed); s = N / cells
    y, x = np.mgrid[0:N, 0:N].astype(np.float32) + 0.5
    col = np.zeros((N, N, 3), np.float32); alpha = np.zeros((N, N), np.float32)
    reed = np.array([0.78, 0.60, 0.36]); dark = np.array([0.50, 0.34, 0.17])
    def strand(dist, width, along, var):
        """dist: signed distance across the strand (px); returns coverage and a cylindrical shade."""
        cov = np.clip((width / 2 - np.abs(dist)) / 1.2 + 0.5, 0, 1)
        t = np.clip(dist / (width / 2), -1, 1)
        shade = 0.70 + 0.30 * np.sqrt(np.clip(1 - t * t, 0, 1)) - 0.10 * t
        fib = 0.92 + 0.08 * np.sin(along * 0.9 + var * 7) * np.sin(along * 0.23 + var * 3)
        return cov, shade * fib
    def lay(cov, shade, tint):
        c = (reed * (1 - tint) + dark * tint)[None, None, :] * shade[..., None]
        col[:] = col * (1 - cov[..., None]) + c * cov[..., None]
        alpha[:] = np.maximum(alpha, cov)
    # diagonals first (underneath), then verticals, then horizontals on top
    for sgn in (1, -1):
        d = ((x * sgn + y) % s) - s / 2            # distance to the diagonal through the cell corners (scaled)
        d = d / math.sqrt(2)
        cov, sh = strand(d, s * 0.16, (x - sgn * y) / math.sqrt(2), sgn)
        lay(cov, sh, 0.25 + 0.1 * sgn)
    for k, (coord, along) in enumerate(((x, y), (y, x))):
        for off in (-0.13, 0.13):                  # paired strands
            d = ((coord - s * (0.5 + off)) % s); d = np.where(d > s / 2, d - s, d)
            cov, sh = strand(d, s * 0.115, along, k + off)
            lay(cov, sh, 0.05 + 0.1 * k)
    mott = _vnoise(N, N, seed, base=4, octaves=3)
    col *= (0.9 + 0.2 * mott)[..., None]
    rgba = np.concatenate([_srgb(col), alpha[..., None]], -1)
    Image.fromarray(_u8(rgba), 'RGBA').save(path)

def make_jute(path, W=1600, Hh=1280, seed=8, size=(3.05, 2.44)):
    """Chunky jute rug, whole-rug image: rows of braided loops in a herringbone, a 5 cm bound border woven
    lengthwise, natural colour variation between fibre bundles."""
    from PIL import Image, ImageFilter
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:Hh, 0:W].astype(np.float32)
    mx, my = x * size[0] / W, y * size[1] / Hh            # metres
    pitch = 0.032                                          # braid row height
    r = (my / pitch); rowi = np.floor(r); fr = r - rowi
    jit = _vnoise(Hh, W, seed + 5, base=6, octaves=2) * 0.15
    u = (mx / (pitch * 0.62) + rowi * 0.37 + jit)           # loops along each braid
    side = np.where(fr < 0.5, 1.0, -1.0)                    # two strands per braid lean opposite ways: a chevron
    uu = (u + side * (fr - 0.25) * 0.9) % 1.0
    loop = np.sin(np.pi * uu) * np.sin(np.pi * ((fr * 2) % 1.0))
    loop = np.clip(loop, 0, 1) ** 0.45
    gap = np.clip(np.minimum(fr, 1 - fr) / 0.06, 0, 1)       # dark groove between braid rows
    fib = _vnoise(Hh, W, seed, base=60, octaves=3)
    hi = loop * gap * (0.80 + 0.35 * fib)
    border = np.minimum(np.minimum(mx, size[0] - mx), np.minimum(my, size[1] - my))
    inb = border < 0.05
    v = (np.where(np.minimum(mx, size[0] - mx) < np.minimum(my, size[1] - my), my, mx) / 0.012) % 1.0   # border cord runs along the edge
    cord = np.sin(np.pi * v) ** 0.5
    hi = np.where(inb, cord * (0.85 + 0.25 * fib), hi)
    groove = np.clip((border - 0.05) / 0.004, 0, 1) * np.clip((0.056 - border) / 0.004, 0, 1)   # sewn seam line
    base = np.array([0.26, 0.17, 0.08]); lite = np.array([0.66, 0.50, 0.30])
    bundle = _vnoise(Hh, W, seed + 1, base=16, octaves=4)
    tint = (0.82 + 0.30 * bundle)[..., None]
    img = (base * (1 - hi[..., None]) + lite * hi[..., None]) * tint
    img *= (1 - 0.4 * groove)[..., None]
    out = Image.fromarray(_u8(_srgb(img))).filter(ImageFilter.GaussianBlur(0.5))
    out.save(path, quality=88)

def make_flatweave(path, kind, W=1400, Hh=872, seed=21, size=(2.44, 1.52)):
    """Bedroom flat-weaves (rug long side = image width). kind 'navy': oat ground, navy and Bay-blue bands
    toward the ends, a fine tick pattern; kind 'lattice': chalk ground with a thin blue-grey diamond lattice."""
    from PIL import Image, ImageFilter
    y, x = np.mgrid[0:Hh, 0:W].astype(np.float32)
    mx, my = x * size[0] / W, y * size[1] / Hh
    oat = np.array([0.62, 0.55, 0.44]); navy = np.array([0.035, 0.055, 0.10]); bay = np.array([0.28, 0.36, 0.42]); chalk = np.array([0.80, 0.78, 0.72])
    if kind == 'navy':
        img = np.broadcast_to(oat, (Hh, W, 3)).copy()
        e = np.minimum(mx, size[0] - mx)                   # distance from the short ends
        for a, b, c in ((0.10, 0.20, navy), (0.24, 0.26, bay), (0.29, 0.31, navy), (0.34, 0.36, bay)):
            img = np.where(((e > a) & (e < b))[..., None], c, img)
        side = np.minimum(my, size[1] - my)
        img = np.where(((side > 0.05) & (side < 0.07) & (e > 0.10))[..., None], navy, img)
        tick = ((np.floor(mx / 0.012) + np.floor(my / 0.006)) % 2 == 0) & (e > 0.40) & (side > 0.10)
        img = np.where(tick[..., None], img * 0.93, img)
    else:   # 'lattice' kept as the name: a tonal striped flat-weave in chalk, oat and sand with fine Bay-blue pinstripes
        rng = np.random.default_rng(seed)
        cols = [chalk, oat * 1.08, np.array([0.72, 0.66, 0.55]), chalk * 0.96]
        img = np.zeros((Hh, W, 3), np.float32); pos = 0.0
        while pos < size[0]:
            wdt = rng.choice([0.02, 0.04, 0.06, 0.12, 0.18]); c = cols[rng.integers(0, len(cols))]
            if rng.random() < 0.18: wdt, c = 0.008, bay
            m = (mx >= pos) & (mx < pos + wdt); img[m] = c; pos += wdt
        heather = _vnoise(Hh, W, seed + 5, base=90, octaves=2)
        img *= (0.94 + 0.10 * heather)[..., None]
    # weave: warp-faced ribs + yarn slubs
    rib = 0.94 + 0.06 * ((np.floor(x / 2) + np.floor(y / 3)) % 2)
    slub = _vnoise(Hh, W, seed, base=60, octaves=2)
    img = img * (rib * (0.95 + 0.08 * slub))[..., None]
    img *= (0.96 + 0.06 * _vnoise(Hh, W, seed + 3, base=5, octaves=3))[..., None]
    Image.fromarray(_u8(_srgb(img))).filter(ImageFilter.GaussianBlur(0.4)).save(path, quality=88)

def make_grasscloth(path, W=1200, Hh=1116, seed=31, size=(3.0, 2.79)):
    """Blue-grey grasscloth-look peel-and-stick panels: horizontal grass fibres with slubs, 0.61 m panels with a
    faint seam and a slight tone shift between panels (as real grasscloth has)."""
    from PIL import Image, ImageFilter
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:Hh, 0:W].astype(np.float32)
    mx = x * size[0] / W
    base = np.array([0.24, 0.30, 0.34])
    rows = rng.random(Hh).astype(np.float32)
    fib = np.repeat(rows[:, None], W, 1)
    brk = _vnoise(Hh, W, seed + 4, base=80, octaves=2)        # grass strands break and restart along the row
    fib = 0.80 + 0.32 * np.clip(fib * 0.7 + 0.5 * brk - 0.1, 0, 1)
    slub = _vnoise(Hh, W // 8, seed, base=30, octaves=3); slub = np.asarray(Image.fromarray(slub, 'F').resize((W, Hh), Image.BICUBIC))
    knot = (_vnoise(Hh, W, seed + 2, base=50, octaves=2) > 0.80) * 0.10
    panel = np.floor(mx / 0.61); shift = 0.96 + 0.08 * ((panel * 0.6180339) % 1.0)
    seam = 1 - 0.22 * np.exp(-((mx - (panel + 0) * 0.61) / 0.0025) ** 2)
    warp = 0.95 + 0.05 * ((x % 5) < 1)
    img = base[None, None, :] * (fib * (0.90 + 0.18 * slub) + knot)[..., None] * (shift * seam * warp)[..., None]
    Image.fromarray(_u8(_srgb(img))).filter(ImageFilter.GaussianBlur(0.3)).save(path, quality=88)

def ensure(force=False):
    os.makedirs(TEX, exist_ok=True)
    jobs = {'cane.png': make_cane, 'jute_8x10.jpg': make_jute,
            'flatweave_navy.jpg': lambda p: make_flatweave(p, 'navy'), 'flatweave_lattice.jpg': lambda p: make_flatweave(p, 'lattice', seed=22),
            'grasscloth.jpg': make_grasscloth}
    for n, fn in jobs.items():
        p = os.path.join(TEX, n)
        if force or not os.path.exists(p): fn(p)
    return {n: os.path.join(TEX, n) for n in jobs}

# ------------------------------------------------------------------ materials
def img_mat(name, path, rough=0.9, sheen=0.3, bump=0.3, alpha=False, scale=None, coat=0.0, spec=0.3, tint=None):
    """Image material. scale=None: UVs are 0..1 over the object; scale=s: UVs are in metres, tiled every s m."""
    m, new = f4._newmat(name)
    if not new: return m
    nt = m.node_tree; b = f4._bsdf(m); out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    tc = nt.nodes.new('ShaderNodeTexCoord'); tx = nt.nodes.new('ShaderNodeTexImage')
    tx.image = bpy.data.images.load(path, check_existing=True); tx.interpolation = 'Cubic'
    if scale:
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / scale, 1 / scale, 1)
        nt.links.new(tc.outputs['UV'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], tx.inputs['Vector'])
    else:
        nt.links.new(tc.outputs['UV'], tx.inputs['Vector']); tx.extension = 'EXTEND'
    if tint:
        mt = nt.nodes.new('ShaderNodeMix'); mt.data_type = 'RGBA'; mt.blend_type = 'MULTIPLY'; mt.inputs['Factor'].default_value = 1.0
        nt.links.new(tx.outputs['Color'], mt.inputs['A']); mt.inputs['B'].default_value = (*tint, 1)
        nt.links.new(mt.outputs['Result'], b.inputs['Base Color'])
    else:
        nt.links.new(tx.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = spec
    if sheen: b.inputs['Sheen Weight'].default_value = sheen; b.inputs['Sheen Roughness'].default_value = 0.6
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.2
    if bump:
        bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(tx.outputs['Color'], bw.inputs['Color'])
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.003
        nt.links.new(bw.outputs['Val'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    if alpha:
        tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(tx.outputs['Alpha'], mx.inputs['Fac']); nt.links.new(tr.outputs['BSDF'], mx.inputs[1]); nt.links.new(b.outputs['BSDF'], mx.inputs[2])
        nt.links.new(mx.outputs['Shader'], out.inputs['Surface'])
    return m

def stoneware(name, col, speck=(0.18, 0.15, 0.12), rough=0.55, density=0.80):
    """Glazed speckled stoneware: satin glaze with iron speckles and a soft bump."""
    m, new = f4._newmat(name)
    if not new: return m
    nt = m.node_tree; b = f4._bsdf(m)
    tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 160; nz.inputs['Detail'].default_value = 2
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.interpolation = 'CONSTANT'
    rp.color_ramp.elements[0].color = (*col, 1); rp.color_ramp.elements[1].position = density; rp.color_ramp.elements[1].color = (*speck, 1)
    nt.links.new(nz.outputs['Fac'], rp.inputs['Fac']); nt.links.new(rp.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough; b.inputs['Coat Weight'].default_value = 0.3; b.inputs['Coat Roughness'].default_value = 0.25
    f4._bump(nt, b, 40, 0.08, 3.0)
    return m

def light_mesh_mat(name):
    """Office-chair mesh in light grey: woven grid, partly see-through."""
    m, new = f4._newmat(name)
    if not new: return m
    nt = m.node_tree; b = f4._bsdf(m); out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    b.inputs['Base Color'].default_value = (0.42, 0.45, 0.47, 1); b.inputs['Roughness'].default_value = 0.7; b.inputs['Sheen Weight'].default_value = 0.3
    tc = nt.nodes.new('ShaderNodeTexCoord'); br = nt.nodes.new('ShaderNodeTexChecker'); br.inputs['Scale'].default_value = 260
    br.inputs['Color1'].default_value = (1, 1, 1, 1); br.inputs['Color2'].default_value = (0.6, 0.6, 0.6, 1)
    nt.links.new(tc.outputs['Object'], br.inputs['Vector'])
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(br.outputs['Color'], mix.inputs['Fac']); nt.links.new(tr.outputs['BSDF'], mix.inputs[1]); nt.links.new(b.outputs['BSDF'], mix.inputs[2])
    nt.links.new(mix.outputs['Shader'], out.inputs['Surface'])
    return m

def mats():
    T = ensure()
    M = f4.mats()
    P, wood, fabric = f4.P, f4.wood, fu.fabric
    oak0, oak1 = (0.42, 0.29, 0.16), (0.60, 0.45, 0.28)
    M.update(
        oak_x=wood('f15_oak_x', oak0, oak1, 'X', 0.42, s=6.0, coat=0.12),
        oak_y=wood('f15_oak_y', oak0, oak1, 'Y', 0.42, s=6.0, coat=0.12),
        oak_z=wood('f15_oak_z', oak0, oak1, 'Z', 0.42, s=6.0, coat=0.12),
        cane=img_mat('f15_cane', T['cane.png'], 0.45, 0.0, 0.25, alpha=True, scale=0.10, coat=0.25, spec=0.4),
        rattan=img_mat('f15_rattan', T['cane.png'], 0.55, 0.0, 0.4, alpha=True, scale=0.16, coat=0.1, spec=0.3, tint=(0.62, 0.46, 0.28)),
        boucle=fabric('f15_boucle_oat', (0.50, 0.44, 0.35), 160, 0.55, 0.4, 0.98),
        sofa=fabric('f15_sofa_baylinen', (0.25, 0.32, 0.37), 380, 0.3, 0.5, 0.92, weave=260),
        bedlinen=fabric('f15_bed_oatlinen', (0.62, 0.56, 0.46), 500, 0.25, 0.45, 0.92, weave=380),
        duvet=fabric('f15_duvet_chalk', (0.86, 0.85, 0.81), 300, 0.35, 0.35, 0.95, weave=420),
        sheet=fabric('f15_sheet_white', (0.92, 0.92, 0.90), 600, 0.2, 0.3, 0.9),
        pillow=fabric('f15_pillow_white', (0.90, 0.90, 0.87), 500, 0.25, 0.35, 0.92),
        mattress=fabric('f15_mattress', (0.90, 0.90, 0.88), 900, 0.15, 0.2, 0.9),
        wsteel=P('f15_white_powdercoat', (0.80, 0.80, 0.77), 0.38, spec=0.4),
        wplastic=P('f15_white_plastic', (0.78, 0.78, 0.76), 0.35),
        chairfab=P('f15_chair_fabric', (0.20, 0.25, 0.29), 0.9, sheen=0.4, bump=(500, 0.3)),
        lmesh=light_mesh_mat('f15_mesh_light'),
        stone=stoneware('f15_stoneware_chalk', (0.80, 0.78, 0.72)),
        shade=f4.shade_mat('f15_linen_shade', (0.86, 0.82, 0.74), 0.55),
        jute=img_mat('f15_rug_jute', T['jute_8x10.jpg'], 1.0, 0.2, 0.9),
        fw_navy=img_mat('f15_rug_flatweave_navy', T['flatweave_navy.jpg'], 1.0, 0.4, 0.35),
        fw_lattice=img_mat('f15_rug_flatweave_lattice', T['flatweave_lattice.jpg'], 1.0, 0.4, 0.35),
        grass=img_mat('f15_grasscloth', T['grasscloth.jpg'], 0.85, 0.25, 0.5),
        mirror=P('f15_mirror', (0.93, 0.93, 0.92), 0.02, metal=1.0),
        silver=P('f15_laptop_alu', (0.72, 0.72, 0.74), 0.3, metal=1.0, bump=(2500, 0.02)),
        felt=P('f15_felt_pad', (0.30, 0.30, 0.30), 0.95),
        cordw=P('f15_cord_linen', (0.78, 0.74, 0.66), 0.7, bump=(900, 0.3)),
    )
    # the 402/1208 builders read these keys: re-dress them in pale oak and chalk white
    M['wz'], M['wx'], M['wy'] = M['oak_z'], M['oak_x'], M['oak_y']
    M['walnut_z'], M['walnut_x'] = M['oak_z'], M['oak_x']
    M['uph'] = M['boucle']; M['linen'] = M['shade']
    return M

def recolour_togo():
    """Warm oat microfibre on the Togo modules (togo.py's 'togo_velvet'); colour only."""
    m = bpy.data.materials.get('togo_velvet')
    if not m: return
    nt = m.node_tree; b = f4._bsdf(m)
    for n in nt.nodes:
        if n.type == 'VALTORGB':
            n.color_ramp.elements[0].color = (0.40, 0.335, 0.255, 1); n.color_ramp.elements[1].color = (0.47, 0.40, 0.31, 1)
    b.inputs['Sheen Tint'].default_value = (0.95, 0.90, 0.82, 1); b.inputs['Sheen Weight'].default_value = 0.45

# ------------------------------------------------------------------ geometry helpers
root, obj, rbox, tbox, lathe, cylb, rod, tube, torus_bm, catenary = (None,) * 10
def _bind():
    global root, obj, rbox, tbox, lathe, cylb, rod, tube, torus_bm, catenary
    root, obj, rbox, tbox, lathe, cylb, rod, tube, torus_bm, catenary = (f4.root, f4.obj, f4.rbox, f4.tbox, f4.lathe, f4.cylb,
        f4.rod, f4.tube, f4.torus_bm, f4.catenary)

def uv_planar(bm, a=0, b=2, off=(0.0, 0.0)):
    """UVs in metres from two local axes (0 x, 1 y, 2 z)."""
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for l in f.loops: l[uv].uv = (l.vert.co[a] + off[0], l.vert.co[b] + off[1])
    return bm

def uv_cyl(bm, R):
    """UVs in metres around z (arc length at radius R) and along z; seam-safe."""
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        c = f.calc_center_median(); ac = math.atan2(c.y, c.x)
        for l in f.loops:
            a = math.atan2(l.vert.co.y, l.vert.co.x)
            if l.vert.co.xy.length < 1e-6: a = ac
            while a - ac > math.pi: a -= 2 * math.pi
            while a - ac < -math.pi: a += 2 * math.pi
            l[uv].uv = (a * R, l.vert.co.z)
    return bm

def rug_obj(name, f, m, h=0.010, bev=0.006):
    w, d = f['w'], f['d']; R = root(f'F15 {name}', f['x'], f['y'], f.get('rot', 0))
    bm = rbox(w, d, h, 0.0, 1, 0.0)
    top = [e for e in bm.edges if all(v.co.z > h * 0.5 for v in e.verts)]
    bmesh.ops.bevel(bm, geom=top, offset=bev, offset_type='OFFSET', segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
    uv = bm.loops.layers.uv.verify()
    for fc in bm.faces:
        for l in fc.loops: l[uv].uv = (l.vert.co.x / w + 0.5, l.vert.co.y / d + 0.5)
    return obj(f'F15 {name}', bm, m, R, smooth=False)

# ------------------------------------------------------------------ pieces
def dining_chair(f, M):
    """Pale oak dining chair: tapered legs with low stretchers, a bent cane back panel under a curved crest rail,
    and an oat boucle seat pad."""
    w, d = f['w'], f['d']; nm = f['label']; R = root(f'F15 {nm}', f['x'], f['y'], f.get('rot', 0))
    fx, fy, by = w / 2 - 0.035, -d / 2 + 0.04, d / 2 - 0.075
    sh = 0.405; tilt = math.radians(-9)
    oz, ox, oy = M['oak_z'], M['oak_x'], M['oak_y']
    for sx in (-1, 1):
        obj(f'F15 {nm} legF{sx}', tbox(0.024, 0.024, 0.036, 0.036, sh, 0.003), oz, R, loc=(sx * fx, fy, 0))
        o = obj(f'F15 {nm} legB{sx}', tbox(0.024, 0.026, 0.034, 0.036, sh + 0.01, 0.003), oz, R, loc=(sx * fx, by - 0.012, 0))
        o.rotation_euler = (math.radians(3), 0, 0)
        o = obj(f'F15 {nm} post{sx}', tbox(0.032, 0.032, 0.026, 0.026, 0.45, 0.004), oz, R, loc=(sx * fx, by, sh - 0.01))
        o.rotation_euler = (tilt, 0, 0)
        obj(f'F15 {nm} rail{sx}', rbox(0.02, by - fy - 0.02, 0.055, 0.003, 2, sh - 0.06), oy, R, loc=(sx * fx, (fy + by) / 2, 0))
        obj(f'F15 {nm} str{sx}', rbox(0.016, by - fy, 0.018, 0.003, 2, 0.14), oy, R, loc=(sx * fx, (fy + by) / 2 - 0.005, 0))
    obj(f'F15 {nm} strX', rbox(2 * fx - 0.02, 0.016, 0.018, 0.003, 2, 0.16), ox, R, loc=(0, (fy + by) / 2, 0))
    obj(f'F15 {nm} railF', rbox(2 * fx - 0.02, 0.02, 0.055, 0.003, 2, sh - 0.06), ox, R, loc=(0, fy, 0))
    obj(f'F15 {nm} railB', rbox(2 * fx - 0.02, 0.02, 0.055, 0.003, 2, sh - 0.06), ox, R, loc=(0, by, 0))
    bm = rbox(w - 0.02, d - 0.07, 0.06, 0.024, 4, sh - 0.008)
    for v in bm.verts:
        if v.co.z > sh + 0.03: v.co.z += 0.010 * (1 - (2 * v.co.x / w) ** 2) * (1 - (2 * v.co.y / d) ** 2)
    obj(f'F15 {nm} seat', bm, M['boucle'], R, loc=(0, -0.008, 0))
    s, c = math.sin(-tilt), math.cos(tilt)
    def bent(k, zc, hgt, thk, mat, bev, inset=0.0, cane=False):
        bm = rbox(2 * fx - inset, thk, hgt, bev, 3, -hgt / 2)
        if cane:
            bm.free(); bm = bmesh.new()   # a single curved sheet (alpha cane), thin, with UVs in metres
            nx_, nz_ = 12, 6; rows = []
            for j in range(nz_ + 1):
                zz = -hgt / 2 + hgt * j / nz_; row = []
                for i in range(nx_ + 1):
                    xx = -(2 * fx - inset) / 2 + (2 * fx - inset) * i / nx_; row.append(bm.verts.new((xx, 0.0, zz)))
                rows.append(row)
            for j in range(nz_):
                for i in range(nx_): bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
            uv_planar(bm, 0, 2)
        for v in bm.verts: v.co.y -= 0.35 * v.co.x ** 2
        o = obj(f'F15 {nm} back{k}', bm, mat, R, loc=(0, by + zc * s + 0.004, sh - 0.01 + zc * c), rot=(tilt, 0, 0))
        if cane: fu.solidify(o, 0.003, 0)
        return o
    bent(0, 0.135, 0.022, 0.020, ox, 0.005)                    # lower back rail
    bent(1, 0.265, 0.21, 0.0, M['cane'], 0, inset=0.012, cane=True)
    bent(2, 0.40, 0.05, 0.024, ox, 0.008)                      # crest rail
    for sx in (-1, 1):                                         # cane frame sides inside the posts
        o = obj(f'F15 {nm} caneframe{sx}', rbox(0.012, 0.016, 0.24, 0.003, 1, -0.12), ox, R,
                loc=(sx * (fx - 0.022), by + 0.265 * s + 0.004 - 0.35 * (fx - 0.022) ** 2, sh - 0.01 + 0.265 * c), rot=(tilt, 0, 0))

def nightstand(f, M, k):
    """Pale oak nightstand: tapered legs, a drawer with a cane front in an oak frame, open shelf below."""
    w, d, hh = f['w'], f['d'], f.get('h', 0.6); R = root(f'F15 Nightstand{k}', f['x'], f['y'], f.get('rot', 0))
    lh = 0.16; oz, ox = M['oak_z'], M['oak_x']
    for sx in (-1, 1):
        for sy in (-1, 1):
            o = obj(f'F15 ns{k} leg{sx}{sy}', tbox(0.022, 0.022, 0.032, 0.032, lh + 0.01, 0.003), oz, R, loc=(sx * (w / 2 - 0.035), sy * (d / 2 - 0.035), 0))
            o.rotation_euler = (sy * math.radians(-3), sx * math.radians(3), 0)
    t = 0.018
    obj(f'F15 ns{k} top', rbox(w, d, t, 0.005, 2, hh - t), ox, R)
    obj(f'F15 ns{k} bottom', rbox(w, d, t, 0.003, 2, lh), ox, R)
    for sx in (-1, 1): obj(f'F15 ns{k} side{sx}', rbox(t, d, hh - lh - 2 * t, 0.002, 1, lh + t), oz, R, loc=(sx * (w / 2 - t / 2), 0, 0))
    obj(f'F15 ns{k} back', rbox(w - 2 * t, 0.008, hh - lh - 2 * t, 0, 1, lh + t), oz, R, loc=(0, d / 2 - 0.004, 0))
    obj(f'F15 ns{k} shelf', rbox(w - 2 * t, d - 0.02, 0.014, 0.002, 1, hh - 0.20), ox, R)
    dz0 = hh - 0.185; dw = w - 2 * t - 0.004; dh = 0.16
    fr = 0.022
    for sz in (0, 1): obj(f'F15 ns{k} dfr{sz}', rbox(dw, 0.018, fr, 0.003, 2, dz0 + sz * (dh - fr)), ox, R, loc=(0, -d / 2 + 0.012, 0))
    for sx in (-1, 1): obj(f'F15 ns{k} dfs{sx}', rbox(fr, 0.018, dh - 2 * fr, 0.002, 1, dz0 + fr), oz, R, loc=(sx * (dw / 2 - fr / 2), -d / 2 + 0.012, 0))
    obj(f'F15 ns{k} dback', rbox(dw - 2 * fr, 0.006, dh - 2 * fr, 0, 1, dz0 + fr), M['oak_x'], R, loc=(0, -d / 2 + 0.024, 0))
    bm = bmesh.new(); vs = [bm.verts.new((sx * (dw / 2 - fr + 0.002), 0, dz0 + fr - 0.002 + sz * (dh - 2 * fr + 0.004))) for sx, sz in ((-1, 0), (1, 0), (1, 1), (-1, 1))]
    bm.faces.new(vs); uv_planar(bm, 0, 2)
    obj(f'F15 ns{k} cane', bm, M['cane'], R, loc=(0, -d / 2 + 0.014, 0), smooth=False)
    obj(f'F15 ns{k} knob', lathe([(0, 0), (0.012, 0), (0.014, 0.010), (0.007, 0.022), (0, 0.022)], 16), ox, R,
        loc=(0, -d / 2 + 0.003, dz0 + dh / 2), rot=(math.pi / 2, 0, 0))

def table_lamp(f, M, k):
    """Ribbed chalk-stoneware gourd lamp with an oat linen drum shade; build.py's warm light stays inside."""
    x, y, z = f['x'], f['y'], f.get('z', 0.6); R = root(f'F15 Lamp{k}', x, y, 0)
    prof = [(0, 0), (0.055, 0), (0.07, 0.012), (0.095, 0.06), (0.10, 0.11), (0.088, 0.17), (0.055, 0.215), (0.03, 0.235), (0.026, 0.25), (0, 0.25)]
    bm = lathe(prof, 48)
    for v in bm.verts:
        rr = math.hypot(v.co.x, v.co.y)
        if rr > 0.04:
            a = math.atan2(v.co.y, v.co.x); s = 1 + 0.035 * max(0.0, math.cos(a * 16)) ** 0.5 * min(1, (rr - 0.04) / 0.04)
            v.co.x *= s; v.co.y *= s
    obj(f'F15 lamp{k} base', bm, M['stone'], R, loc=(0, 0, z))
    obj(f'F15 lamp{k} felt', cylb(0.05, 0.003, 24, z - 0.002), M['felt'], R)
    obj(f'F15 lamp{k} neck', cylb(0.02, 0.03, 20, z + 0.248), M['brass'], R)
    obj(f'F15 lamp{k} stem', cylb(0.006, 0.07, 12, z + 0.275), M['brass'], R)
    r, zb, hgt = 0.165, z + 0.30, 0.22
    obj(f'F15 lamp{k} shade', lathe([(r, zb), (r * 0.94, zb + hgt), (r * 0.94 - 0.003, zb + hgt), (r - 0.003, zb)], 56, closed=True), M['shade'], R)
    for zz, rr in ((zb + 0.002, r - 0.004), (zb + hgt - 0.002, r * 0.94 - 0.004)):
        obj(f'F15 lamp{k} ring{zz:.2f}', torus_bm(rr, 0.002, 56, 6), M['brass'], R, loc=(0, 0, zz))
    obj(f'F15 lamp{k} bulb', lathe([(0, z + 0.33), (0.028, z + 0.35), (0.03, z + 0.38), (0.012, z + 0.41), (0, z + 0.41)], 16), M['bulb'], R)
    tube(f'F15 lamp{k} cord', [(0, 0.03, z + 0.01), (0.02, 0.12, z + 0.004), (0.03, 0.17, z - 0.02), (0.04, 0.18, 0.3), (0.06, 0.18, 0.01)], 0.0025, M['cordw'], R, kind='NURBS')

def mirror(f, M):
    """Arched floor mirror in a slim bent-oak frame, leaning 5 degrees on the wall (glass faces local -y)."""
    w, hh = f['w'], f.get('h', 1.75); R = root('F15 Leaning mirror', f['x'], f['y'], f.get('rot', 0))
    tilt = math.radians(5); L = root('F15 mirror lean', 0, 0, 0); L.parent = R
    L.location = (0, -0.01 - hh * math.sin(tilt) + 0.01, 0); L.rotation_euler = (-tilt, 0, 0)   # foot out from the wall, top touching it
    r = w / 2; zs = hh - r
    def outline(rr, n=40):
        pts = [(-rr, 0.0), (rr, 0.0), (rr, zs)]
        for i in range(1, n): a = math.pi * i / n; pts.append((rr * math.cos(a), zs + rr * math.sin(a)))
        pts.append((-rr, zs)); return pts
    fw = 0.028
    def ring(ro, ri, y0, y1, name, m):
        bm = bmesh.new(); A = outline(ro); B = outline(ri)
        B = [(max(-ri, min(ri, x)), max(z, fw * 0.6)) for x, z in B]
        va = [bm.verts.new((x, y0, z)) for x, z in A]; vb = [bm.verts.new((x, y0, z)) for x, z in B]
        n = len(va)
        for i in range(n):
            j = (i + 1) % n; bm.faces.new((va[i], va[j], vb[j], vb[i]))
        geom = bmesh.ops.extrude_face_region(bm, geom=list(bm.faces))
        bmesh.ops.translate(bm, verts=[e for e in geom['geom'] if isinstance(e, bmesh.types.BMVert)], vec=(0, y1 - y0, 0))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle(0) > 0.8], offset=0.004, segments=2, affect='EDGES', clamp_overlap=True)
        return obj(name, bm, m, L, smooth=True)
    ring(r, r - fw, -0.016, 0.016, 'F15 mirror frame', M['oak_x'])
    bm = bmesh.new(); vs = [bm.verts.new((x, -0.004, z)) for x, z in outline(r - fw + 0.004)]
    bm.faces.new(vs); obj('F15 mirror glass', bm, M['mirror'], L, smooth=False)
    obj('F15 mirror back', rbox(w - 0.01, 0.008, hh - 0.01, 0.002, 1, 0.005), M['felt'], L, loc=(0, 0.012, 0))
    for sx in (-1, 1): obj(f'F15 mirror foot{sx}', rbox(0.04, 0.03, 0.006, 0.002, 1, -0.003), M['felt'], L, loc=(sx * (r - 0.05), 0, 0))

def rattan_pendant(f, M, walls):
    """Woven rattan dome pendant (open cane weave, the bulb glows through), linen-covered cord to a ceiling swag hook,
    across the ceiling to the south wall and down to a plug-in socket with an inline switch."""
    x, y, z = f['x'], f['y'], f.get('z', 1.6); R = root('F15 Plug-in pendant', x, y, 0)
    r = 0.24; zt = z + 0.13; zb = z - 0.10
    prof = []
    for i in range(17):
        t = i / 16; a = t * math.pi / 2 * 0.92
        prof.append((r * math.sin(a) + 0.03 * (1 - t) * 0, zt - (zt - zb) * (1 - math.cos(a)) / (1 - math.cos(math.pi / 2 * 0.92))))
    prof = [(max(0.035, p[0]), p[1]) for p in prof]
    bm = lathe(prof, 64); uv_cyl(bm, r)
    o = obj('F15 pendant dome', bm, M['rattan'], R); fu.solidify(o, 0.004, 0)
    obj('F15 pendant rim', torus_bm(prof[-1][0], 0.006, 64, 8), M['oak_x'], R, loc=(0, 0, zb))
    obj('F15 pendant crown', torus_bm(0.037, 0.006, 24, 8), M['oak_x'], R, loc=(0, 0, zt))
    obj('F15 pendant cap', cylb(0.04, 0.025, 24, zt), M['wsteel'], R)
    obj('F15 pendant holder', cylb(0.018, 0.06, 20, zt - 0.08), M['wsteel'], R)
    obj('F15 pendant bulb', lathe([(0, z - 0.03), (0.035, z - 0.01), (0.04, z + 0.03), (0.016, z + 0.06), (0, z + 0.06)], 20), M['bulb'], R)
    cz = H - 0.03; wy = walls['pendant_wall_y']; hx = x
    pts = [(x, y, zt + 0.02), (x, y, cz)]
    pts += catenary((x, y, cz - 0.01), (hx, wy + 0.05, cz - 0.01), 0.16, 24)[1:]
    sw = 1.10
    pts += [(hx, wy + 0.012, cz - 0.10), (hx, wy + 0.012, sw + 0.05)]
    for i, (px, py) in enumerate(((x, y), (hx, wy + 0.05))):
        obj(f'F15 pendant hook{i}', torus_bm(0.012, 0.0025, 16, 6), M['wsteel'], None, loc=(px, py, H - 0.015), rot=(math.pi / 2, 0, 0))
        obj(f'F15 pendant hookbase{i}', cylb(0.008, 0.008, 12, H - 0.008), M['wsteel'], None, loc=(px, py, 0))
    tube('F15 pendant cord', [(p[0] - x, p[1] - y, p[2]) for p in pts], 0.0035, M['cordw'], R)
    obj('F15 pendant switch', rbox(0.024, 0.016, 0.07, 0.006, 2, sw - 0.035), M['wplastic'], None, loc=(hx, wy + 0.014, 0))
    tube('F15 pendant cord2', [(0, wy + 0.012 - y, sw - 0.035), (0, wy + 0.012 - y, 0.42), (0.03, wy + 0.03 - y, 0.34), (0.08, wy + 0.01 - y, 0.31)], 0.0035, M['cordw'], R, kind='NURBS')
    obj('F15 pendant socket', rbox(0.07, 0.006, 0.115, 0.0015, 1, 0.255), M['socket'], None, loc=(hx + 0.08, wy + 0.003, 0))
    obj('F15 pendant plug', rbox(0.035, 0.02, 0.045, 0.006, 2, 0.285), M['wplastic'], None, loc=(hx + 0.08, wy + 0.012, 0))

def floor_lamp(f, M, walls):
    """The 402 tripod floor lamp in pale oak and linen; its cord runs back to a socket on the nearest wall."""
    f4.floor_lamp(f, M)
    for n in ('FD Floor lamp cord',):
        o = bpy.data.objects.get(n)
        if o: bpy.data.objects.remove(o, do_unlink=True)
    for o in list(f4.C.objects):
        if o.name.startswith('FD Floor lamp'): o.name = 'F15' + o.name[2:]
    R = bpy.data.objects.get('F15 Floor lamp')
    x, y = f['x'], f['y']; sx, sy = walls['lamp_socket']
    a = math.radians(90 + 120 * 2 + 20); fr = 0.17
    p0 = (fr * math.cos(a), fr * math.sin(a))
    tube('F15 Floor lamp cord', [(0, 0, 1.12), (0.12 * math.cos(a), 0.12 * math.sin(a), 0.35), (p0[0] + 0.01, p0[1], 0.004),
                                 ((p0[0] + sx - x) / 2, (p0[1] + sy - y) / 2 + 0.03, 0.004), (sx - x - 0.03, sy - y, 0.004), (sx - x - 0.012, sy - y, 0.10), (sx - x - 0.012, sy - y, 0.29)],
         0.003, M['cordw'], R, kind='NURBS')
    obj('F15 Floor lamp socket', rbox(0.006, 0.07, 0.115, 0.0015, 1, 0.255), M['socket'], None, loc=(sx - 0.003, sy, 0))
    obj('F15 Floor lamp plug', rbox(0.02, 0.035, 0.045, 0.006, 2, 0.285), M['wplastic'], None, loc=(sx - 0.012, sy, 0))

def laptop_kit(f, M):
    """Living-room desk: an open laptop on a low oak stand, wireless keyboard tucked forward (decor adds the rest)."""
    w, d, hh = f['w'], f['d'], f.get('h', 0.75); R = root(f'F15 {f["label"]} kit', f['x'], f['y'], f.get('rot', 0))
    z = hh; ly = 0.05
    for sx in (-1, 1): obj(f'F15 stand leg{sx}', rbox(0.02, 0.22, 0.10, 0.003, 2, z), M['oak_z'], R, loc=(sx * 0.13, ly + 0.04, 0))
    o = obj('F15 stand top', rbox(0.30, 0.24, 0.012, 0.003, 2, -0.006), M['oak_x'], R, loc=(0, ly + 0.04, z + 0.07)); o.rotation_euler = (math.radians(12), 0, 0)
    lw, ld = 0.31, 0.215
    L = root('F15 laptop', 0, 0, 0); L.parent = R; L.location = (0, ly + 0.04, z + 0.083); L.rotation_euler = (math.radians(12), 0, 0)
    obj('F15 laptop base', rbox(lw, ld, 0.010, 0.004, 2, 0.0), M['silver'], L)
    obj('F15 laptop deck', rbox(lw - 0.03, ld * 0.55, 0.0006, 0, 1, 0.0102), M['plastic'], L, loc=(0, 0.03, 0), smooth=False)
    obj('F15 laptop pad', rbox(0.11, 0.07, 0.0006, 0, 1, 0.0102), M['silver'], L, loc=(0, -0.07, 0), smooth=False)
    S = root('F15 laptop lid', 0, 0, 0); S.parent = L; S.location = (0, ld / 2, 0.010); S.rotation_euler = (math.radians(-15), 0, 0)
    obj('F15 laptop lidshell', rbox(lw, 0.006, ld, 0.003, 2, 0.0), M['silver'], S, loc=(0, 0.003, 0))
    obj('F15 laptop screen', rbox(lw - 0.02, 0.0008, ld - 0.03, 0, 1, 0.012), M['monscr'], S, loc=(0, -0.0003, 0), smooth=False)
    obj('F15 laptop bezel', rbox(lw - 0.004, 0.0006, ld - 0.004, 0, 1, 0.002), M['plastic'], S, loc=(0, 0.0, 0), smooth=False)
    obj('F15 keyboard', rbox(0.28, 0.115, 0.008, 0.003, 2, z), M['wplastic'], R, loc=(-0.02, -0.17, 0))
    bm = bmesh.new()
    for r_ in range(4):
        for c_ in range(13):
            kb = rbox(0.017, 0.016, 0.003, 0.001, 1, z + 0.008, -0.13 + 0.0205 * c_, -0.205 + 0.021 * r_)
            me = bpy.data.meshes.new('tmp'); kb.to_mesh(me); kb.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    obj('F15 keys', bm, M['keys'], R, loc=(-0.02 + 0.007, 0.0, 0), smooth=False)
    tube('F15 laptop cable', [(0.16, ly + 0.10, z + 0.06), (0.2, ly + 0.14, z + 0.002), (0.25, d / 2 - 0.02, z + 0.002), (0.27, d / 2 + 0.02, z - 0.03), (0.3, d / 2 + 0.03, 0.3), (0.32, d / 2 + 0.03, 0.01)], 0.0025, M['wcord'], R, kind='NURBS')

def wallpaper(f, M):
    """Blue-grey grasscloth-look peel-and-stick panels on the bed wall (replaces the sage stand-in)."""
    w, hh = f['w'], f.get('h', H - 0.01); R = root('F15 Grasscloth wall', f['x'], f['y'], f.get('rot', 0))
    bm = rbox(w, 0.003, hh, 0.0, 1, 0.0)
    uv = bm.loops.layers.uv.verify()
    for fc in bm.faces:
        for l in fc.loops: l[uv].uv = (l.vert.co.x / w + 0.5, l.vert.co.z / hh)
    obj('F15 grasscloth', bm, M['grass'], R, smooth=False)

def office_chair(f, M):
    M2 = dict(M); M2.update(plastic=M['wplastic'], cfab=M['chairfab'], mesh=M['lmesh'])
    f4.office_chair(f, M2)

def desk(f, M, kit=True):
    M2 = dict(M); M2.update(bsteel=M['wsteel'])
    f4.desk(f, M2, kit=kit)

# ------------------------------------------------------------------ entry
def apply(ctx):
    C = util.coll('FurnitureDetail'); f4.C = C; f4.H = H; _bind()
    spec = ctx['spec']
    M = mats()
    recolour_togo()
    F = {}
    for fr in spec['furniture']: F.setdefault(fr.get('label'), []).append(fr)
    walls = dict(pendant_wall_y=1.099, lamp_socket=(11.99, 3.95))
    done = []
    def do(label, fn, *a, hide=None, k=None):
        fs = F.get(label)
        if not fs: return
        util.hide(*(hide or [label + '_*']))
        for fr in fs: fn(fr, M, *a) if k is None else fn(fr, M, k, *a)
        done.append(label)
    do('Glass dining table', f4.dining_table)
    for i in range(1, 5): do(f'Dining chair {i}', dining_chair)
    do('Desk 1', desk); do('Desk chair 1', office_chair)
    do('Desk 2', desk, False); do('Desk chair 2', office_chair)
    if F.get('Desk 2'): laptop_kit(F['Desk 2'][0], M)
    do('55" TV, wall-mounted', f4.tv)
    do('Plug-in pendant', rattan_pendant, walls, hide=['Plug-in pendant_cord', 'Plug-in pendant_globe'])
    do('Floor lamp', floor_lamp, walls, hide=['Floor lamp_base', 'Floor lamp_pole', 'Floor lamp_shade'])
    do('Sleeper sofa', fu.sofa); do('Super king bed', fu.bed)
    do('Nightstand (south)', nightstand, k=0); do('Nightstand (north)', nightstand, k=1)
    do('Lamp (south)', table_lamp, k=0, hide=['Lamp (south)_base', 'Lamp (south)_shade'])
    do('Lamp (north)', table_lamp, k=1, hide=['Lamp (north)_base', 'Lamp (north)_shade'])
    do('Leaning mirror', mirror)
    do('Peel-and-stick accent wall', wallpaper)
    for label, key, nm in (('Rug 8x10', 'jute', 'Jute rug 8x10'), ('Rug 5x8 (bedroom 1)', 'fw_navy', 'Flatweave rug BR1'),
                           ('Rug 5x8 (bedroom 2)', 'fw_lattice', 'Flatweave rug BR2')):
        if F.get(label): util.hide(label + '_*'); rug_obj(nm, F[label][0], M[key]); done.append(label)
    for o in list(C.objects):                      # pieces built by the 402/1208 builders keep their own prefixes; tag them
        if o.name.startswith('F12 '): o.name = 'F15 ' + o.name[4:]
    print('furniture_v1505 layer:', ', '.join(done), flush=True)

if __name__ == '__main__':
    ensure(force=True); print('wrote', TEX)
