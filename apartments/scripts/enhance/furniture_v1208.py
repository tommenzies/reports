"""Furniture detail layer for Verde #1208. Reuses the 402 builders in enhance/furniture.py (desks, office chairs,
floor lamp, pet bed, wool rug) and adds unit-specific pieces: the 55" TV on its pedestal, the island pendant with its
cord swagged to the west wall, the sleeper sofa, the super king bed with made bedding, walnut nightstands and ceramic
table lamps, and the three plants (olive tree, croton, monstera). Every piece sits inside its spec footprint and is
parented to an empty at the spec position/rotation (back toward local +y, as in build.py). Originals are hidden; the
lamp light objects from build.py are kept. Collection 'FurnitureDetail'. Leaf textures go in textures/furniture_v1208/."""
import bpy, bmesh, math, os, random
import numpy as np
from mathutils import Vector, noise
from enhance import util
from enhance import furniture as f4

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.normpath(os.path.join(HERE, '..', '..', 'textures', 'furniture_v1208'))
H = 2.67
root, obj, rbox, tbox, lathe, cylb, rod, tube, torus_bm, catenary, P, wood = (f4.root, f4.obj, f4.rbox, f4.tbox, f4.lathe, f4.cylb,
    f4.rod, f4.tube, f4.torus_bm, f4.catenary, f4.P, f4.wood)

# ------------------------------------------------------------------ shared soft-goods helpers (decor_v1208 uses these too)
def cushion_bm(w, d, h, ex=0.3, ez=0.7, pinch=0.35, nu=28, nv=14, seed=0.0, wob=0.0):
    """Soft cushion/pillow: superellipsoid, boxy in plan (ex) and rounded in section (ez), pinched toward its seams."""
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=nu, v_segments=nv, radius=1.0)
    sg = lambda c, e: math.copysign(abs(c) ** e, c)
    for v in bm.verts:
        x, y, z = v.co; lat = math.asin(max(-1, min(1, z))); lon = math.atan2(y, x)
        X = sg(math.cos(lat), ez) * sg(math.cos(lon), ex); Y = sg(math.cos(lat), ez) * sg(math.sin(lon), ex); Z = sg(math.sin(lat), ez)
        r = max(abs(X), abs(Y)); Z *= 1 - pinch * r ** 6
        if wob: Z *= 1 + wob * noise.noise(Vector((X * 2.3 + seed, Y * 2.3, Z)))
        v.co = (X * w / 2, Y * d / 2, Z * h / 2)
    return bm

def sheet_bm(W, L, ztop, drop, r=0.05, nx=40, ny=44, sides=(1, 1, 0, 1), wrinkle=0.012, seed=0.0, puff=0.015):
    """A duvet/throw sheet lying on a W x L top (centred, local x/y) whose edges fall over rounded edges by `drop`.
    sides = (left -x, right +x, head +y, foot -y): which edges hang down."""
    ex = [drop if s else 0 for s in sides]
    s0, s1 = -W / 2 - ex[0], W / 2 + ex[1]; t0, t1 = -L / 2 - ex[3], L / 2 + ex[2]
    q = math.pi * r / 2
    def fold(e):           # excess beyond the edge -> (outward, down)
        if e <= 0: return e, 0.0
        if e < q: a = e / r; return r * math.sin(a), r * (1 - math.cos(a))
        return r, r + (e - q)
    bm = bmesh.new(); rows = []
    for j in range(ny + 1):
        t = t0 + (t1 - t0) * j / ny; row = []
        for i in range(nx + 1):
            s = s0 + (s1 - s0) * i / nx
            ox, dz1 = fold(abs(s) - W / 2); oy, dz2 = fold(abs(t) - L / 2)
            x = math.copysign(W / 2 + ox, s) if abs(s) > W / 2 else s
            y = math.copysign(L / 2 + oy, t) if abs(t) > L / 2 else t
            dz = max(dz1, dz2) + 0.5 * min(dz1, dz2)
            hang = min(1.0, dz / max(drop, 1e-6))
            n1 = noise.noise(Vector((x * 6 + seed, y * 6, 0.3))); n2 = noise.noise(Vector((x * 17, y * 17 + seed, 1.7)))
            z = ztop - dz + puff * (1 - hang) * (0.6 + 0.4 * n1) + wrinkle * (0.3 + hang) * n2
            k = wrinkle * 0.8 * hang * math.sin((x if abs(t) > abs(s) else y) * 31 + seed * 3 + 2 * n1)   # vertical folds on the drop
            x += k if abs(s) > W / 2 else 0; y += k if abs(t) > L / 2 else 0
            row.append(bm.verts.new((x, y, z)))
        rows.append(row)
    uv = bm.loops.layers.uv.new('UVMap')
    for j in range(ny):
        for i in range(nx):
            f = bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
            for l, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[uv].uv = (a / nx, b / ny)
    return bm

def solidify(o, t, offset=-1.0):
    m = o.modifiers.new('so', 'SOLIDIFY'); m.thickness = t; m.offset = offset; m.use_even_offset = True; return m

def fabric(name, col, scale=420, strength=0.25, sheen=0.5, rough=0.9, weave=0.0):
    """Upholstery/linen: soft sheen, fine noise bump and optional weave bands."""
    m, new = f4._newmat(name)
    if not new: return m
    nt = m.node_tree; b = f4._bsdf(m)
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Sheen Weight'].default_value = sheen; b.inputs['Sheen Roughness'].default_value = 0.5
    b.inputs['Specular IOR Level'].default_value = 0.3
    extra = None
    if weave:
        tc = nt.nodes.new('ShaderNodeTexCoord'); w1 = nt.nodes.new('ShaderNodeTexWave'); w2 = nt.nodes.new('ShaderNodeTexWave')
        for w, dr in ((w1, 'X'), (w2, 'Y')):
            w.wave_type = 'BANDS'; w.bands_direction = dr; w.inputs['Scale'].default_value = weave; w.inputs['Distortion'].default_value = 1.0
            nt.links.new(tc.outputs['Object'], w.inputs['Vector'])
        mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MULTIPLY'
        nt.links.new(w1.outputs['Fac'], mx.inputs[0]); nt.links.new(w2.outputs['Fac'], mx.inputs[1]); extra = mx.outputs[0]
        # tiny colour variation following the weave
        hsv = nt.nodes.new('ShaderNodeMixRGB'); hsv.blend_type = 'MULTIPLY'; hsv.inputs['Fac'].default_value = 0.12
        hsv.inputs['Color1'].default_value = (*col, 1); nt.links.new(mx.outputs[0], hsv.inputs['Color2']); nt.links.new(hsv.outputs['Color'], b.inputs['Base Color'])
    f4._bump(nt, b, scale, strength, 5.0, extra=extra)
    return m

def leaf_mat(name, path, rough=0.45, trans=0.25, coat=0.0):
    """Alpha-masked leaf texture with a little translucency."""
    m, new = f4._newmat(name)
    if not new: return m
    nt = m.node_tree; b = f4._bsdf(m); out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(path, check_existing=True); tx.extension = 'CLIP'
    nt.links.new(tx.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.25
    tl = nt.nodes.new('ShaderNodeBsdfTranslucent'); nt.links.new(tx.outputs['Color'], tl.inputs['Color'])
    m1 = nt.nodes.new('ShaderNodeMixShader'); m1.inputs['Fac'].default_value = trans
    nt.links.new(b.outputs['BSDF'], m1.inputs[1]); nt.links.new(tl.outputs['BSDF'], m1.inputs[2])
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); m2 = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(tx.outputs['Alpha'], m2.inputs['Fac']); nt.links.new(tr.outputs['BSDF'], m2.inputs[1]); nt.links.new(m1.outputs['Shader'], m2.inputs[2])
    nt.links.new(m2.outputs['Shader'], out.inputs['Surface'])
    return m

# ------------------------------------------------------------------ leaf textures (PIL, RGBA)
def _srgb(a): return np.where(a <= 0.0031308, a * 12.92, 1.055 * np.power(np.clip(a, 0, 1), 1 / 2.4) - 0.055)

def make_monstera(path, W=512, Hh=600, seed=5):
    """Monstera deliciosa leaf: heart-shaped blade with pinnate splits and a row of holes; u across, v base->tip."""
    from PIL import Image
    rng = np.random.default_rng(seed)
    v = np.linspace(0, 1, Hh)[:, None]; u = np.linspace(-1, 1, W)[None, :]
    # blade outline: rounded heart, petiole at v=0.08, widest at v~0.42, tip at v=1
    half = 0.98 * np.sin(np.pi * np.clip((v - 0.0) / 1.0, 0, 1) ** 0.75) ** 0.8
    blade = np.abs(u) < half
    notch = (v < 0.10 + 0.25 * np.abs(u) * 0) & (np.abs(u) < 0.10 * (1 - v / 0.10) + 0.0)
    blade &= ~notch
    blade &= ~((v < 0.12) & (np.abs(u) < 0.06))
    mask = blade.astype(np.float32)
    # splits from the margin toward the midrib, curving toward the tip
    for side in (-1, 1):
        for k in range(8):
            v0 = 0.16 + k * 0.095 + rng.uniform(-0.01, 0.01)
            if v0 > 0.86: break
            vv = v0 + 0.22 * np.abs(u)                   # the split line rises toward the margin
            start = 0.22 + 0.05 * rng.random()
            d = np.abs(v - vv) * Hh / W * 2
            cut = (d < 0.012 + 0.018 * (np.abs(u) - start)) & (np.abs(u) > start) & (np.sign(u) == side)
            mask[cut] = 0
            # a hole between the midrib and the split
            hv, hu = v0 + 0.05, side * (0.12 + 0.03 * rng.random())
            hole = ((u - hu) / 0.035) ** 2 + ((v - hv - 0.22 * abs(hu)) / 0.022) ** 2 < 1
            if k < 6: mask[hole] = 0
    from PIL import ImageFilter
    mask = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0)), np.float32) / 255
    base = np.array([0.025, 0.11, 0.03]); light = np.array([0.08, 0.22, 0.06])
    mid = np.exp(-(u / 0.018) ** 2)
    veins = np.zeros_like(mid)
    for k in range(16):
        vv = 0.10 + k * 0.055 + 0.22 * np.abs(u); veins = np.maximum(veins, np.exp(-((v - vv) * Hh / 3.0) ** 2) * (np.abs(u) > 0.03))
    t = np.clip(mid + 0.45 * veins, 0, 1)
    mot = 0.85 + 0.3 * np.asarray(Image.fromarray((rng.random((24, 20)) * 255).astype(np.uint8)).resize((W, Hh), Image.BICUBIC), np.float32) / 255
    col = (base * (1 - t[..., None]) + light * t[..., None]) * mot[..., None]
    rgba = np.concatenate([_srgb(col), mask[..., None]], -1)
    Image.fromarray((np.clip(rgba, 0, 1) * 255).astype(np.uint8)[::-1], 'RGBA').save(path)

def make_croton(path, W=256, Hh=640, seed=11):
    """Croton (codiaeum) leaf: long oval blade, green with yellow-to-red veins and blotches; u across, v base->tip."""
    from PIL import Image, ImageFilter
    rng = np.random.default_rng(seed)
    v = np.linspace(0, 1, Hh)[:, None]; u = np.linspace(-1, 1, W)[None, :]
    half = 0.95 * np.sin(np.pi * np.clip(v, 0, 1) ** 0.85) ** 0.9 * (v > 0.03)
    mask = (np.abs(u) < half).astype(np.float32)
    mask = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0)), np.float32) / 255
    g = np.array([0.03, 0.11, 0.03]); yel = np.array([0.80, 0.55, 0.06]); red = np.array([0.55, 0.08, 0.04])
    mid = np.exp(-(u / 0.05) ** 2)
    vein = np.zeros_like(mid)
    for k in range(14):
        v0 = 0.06 + k * 0.07; vein = np.maximum(vein, np.exp(-((v - v0 - 0.25 * np.abs(u)) * Hh / 4.0) ** 2))
    bl = np.asarray(Image.fromarray((rng.random((30, 10)) * 255).astype(np.uint8)).resize((W, Hh), Image.BICUBIC), np.float32) / 255
    t = np.clip(mid + 0.8 * vein * (np.abs(u) < 0.8) + 1.6 * np.clip(bl - 0.6, 0, 1), 0, 1)
    warm = yel * (1 - v[..., None] ** 0.7) + red * v[..., None] ** 0.7
    col = g * (1 - t[..., None]) + warm * t[..., None]
    rgba = np.concatenate([_srgb(col), mask[..., None]], -1)
    Image.fromarray((np.clip(rgba, 0, 1) * 255).astype(np.uint8)[::-1], 'RGBA').save(path)

def tex(name, fn):
    p = os.path.join(TEX, name)
    if not os.path.exists(p): os.makedirs(TEX, exist_ok=True); fn(p)
    return p

# ------------------------------------------------------------------ materials
def mats():
    M = f4.mats()
    M.update(
        sofa=fabric('f12_sofa_weave', (0.47, 0.37, 0.27), 380, 0.3, 0.5, 0.92, weave=260),
        bedlinen=fabric('f12_bed_linen', (0.70, 0.66, 0.58), 500, 0.25, 0.45, 0.92, weave=380),
        duvet=fabric('f12_duvet', (0.84, 0.82, 0.77), 300, 0.35, 0.35, 0.95),
        sheet=fabric('f12_sheet', (0.93, 0.92, 0.89), 600, 0.2, 0.3, 0.9),
        pillow=fabric('f12_pillow', (0.92, 0.91, 0.88), 500, 0.25, 0.35, 0.92),
        mattress=fabric('f12_mattress', (0.90, 0.90, 0.88), 900, 0.15, 0.2, 0.9),
        walnut_z=wood('f12_walnut_z', (0.13, 0.07, 0.035), (0.26, 0.15, 0.08), 'Z', 0.45, coat=0.15),
        walnut_x=wood('f12_walnut_x', (0.13, 0.07, 0.035), (0.26, 0.15, 0.08), 'X', 0.45, coat=0.15),
        lampglaze=P('f12_lamp_glaze', (0.62, 0.66, 0.60), 0.18, coat=0.5, bump=(140, 0.08)),
        soil=P('f12_soil', (0.07, 0.05, 0.035), 0.95, bump=(300, 0.5)),
        bark=P('f12_olive_bark', (0.22, 0.19, 0.15), 0.85, bump=(160, 0.6)),
        stem=P('f12_stem_green', (0.10, 0.20, 0.06), 0.5),
        olive=P('f12_olive_leaf', (0.20, 0.26, 0.15), 0.55, sheen=0.4, spec=0.4),
        olive_u=P('f12_olive_leaf_under', (0.42, 0.45, 0.38), 0.6, sheen=0.6),
        potc=P('f12_pot_concrete', (0.62, 0.60, 0.56), 0.8, bump=(90, 0.3)),
        potw=P('f12_pot_white', (0.90, 0.89, 0.86), 0.25, coat=0.4),
        pott=P('f12_pot_terracotta', (0.52, 0.28, 0.18), 0.75, bump=(200, 0.2)),
        monstera=leaf_mat('f12_monstera', tex('monstera.png', make_monstera), 0.35, 0.2, coat=0.3),
        croton=leaf_mat('f12_croton', tex('croton.png', make_croton), 0.3, 0.2, coat=0.4),
        tvback=P('f12_tv_back', (0.03, 0.03, 0.033), 0.5),
    )
    return M

# ------------------------------------------------------------------ pieces
def tv(f, M):
    """55" TV on a slim centre pedestal standing on the media console (screen faces local -y, as in build.py)."""
    w = f['w']; z = f.get('z', 0.62); hh = w * 0.5625; s0 = f.get('stand', 0.5); R = root('F12 55in TV', f['x'], f['y'], f.get('rot', 0))
    fy = -0.004
    obj('F12 TV panel', rbox(w, 0.006, hh, 0.002, 2, z), M['bezel'], R, loc=(0, fy + 0.003, 0))
    obj('F12 TV screen', rbox(w - 0.012, 0.0008, hh - 0.012, 0, 1, z + 0.006), M['tvscr'], R, loc=(0, fy - 0.0002, 0), smooth=False)
    obj('F12 TV body', rbox(w * 0.8, 0.03, hh * 0.6, 0.01, 3, z + 0.05), M['tvback'], R, loc=(0, fy + 0.02, 0))
    obj('F12 TV chin', rbox(w, 0.01, 0.012, 0.003, 1, z - 0.006), M['bezel'], R, loc=(0, fy + 0.004, 0))
    obj('F12 TV foot', rbox(0.36, 0.22, 0.012, 0.004, 2, s0), M['bsteel'], R, loc=(0, fy + 0.03, 0))
    obj('F12 TV neck', rbox(0.06, 0.03, z + 0.12 - s0, 0.006, 2, s0 + 0.01), M['bsteel'], R, loc=(0, fy + 0.04, 0))
    obj('F12 TV led', rbox(0.006, 0.002, 0.003, 0, 1, z - 0.004), M['bulb'], R, loc=(0.18, fy - 0.002, 0), smooth=False)
    tube('F12 TV cable', [(0.0, fy + 0.05, z + 0.1), (0.0, fy + 0.06, s0 + 0.05), (0.05, fy + 0.12, s0 + 0.004), (0.1, 0.17, s0 + 0.004), (0.12, 0.2, s0 - 0.05)], 0.003, M['cord'], R, kind='NURBS')

def pendant(f, M):
    """Linen drum pendant over the island; fabric cord to a ceiling swag hook, across to the west wall, down behind the bookcase to a socket."""
    x, y, z = f['x'], f['y'], f.get('z', 1.75); R = root('F12 Plug-in pendant', x, y, 0)
    r, h = 0.23, 0.24; zb = z - 0.10
    obj('F12 pendant shade', lathe([(r, zb), (r, zb + h), (r - 0.003, zb + h), (r - 0.003, zb)], 64, closed=True), M['linen'], R)
    for zz in (zb + 0.002, zb + h - 0.002): obj(f'F12 pendant ring{zz:.2f}', torus_bm(r - 0.004, 0.0025, 64, 6), M['brass'], R, loc=(0, 0, zz))
    obj('F12 pendant diffuser', cylb(r - 0.006, 0.002, 48, zb + 0.012), M['diff'], R)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.3
        rod(f'F12 pendant spider{k}', (0, 0, zb + h - 0.03), ((r - 0.006) * math.cos(a), (r - 0.006) * math.sin(a), zb + h - 0.004), 0.002, 0.002, M['brass'], R, 6)
    obj('F12 pendant holder', cylb(0.018, 0.06, 20, zb + h - 0.06), M['brass'], R)
    obj('F12 pendant bulb', lathe([(0, z - 0.06), (0.03, z - 0.04), (0.032, z - 0.01), (0.014, z + 0.02), (0, z + 0.02)], 20), M['bulb'], R)
    cz = H - 0.03; wx = 1.24; dy = 9.80
    pts = [(x, y, zb + h), (x, y, cz)]
    hooks = [(x, y), (wx + 0.04, dy)]
    pts += catenary((x, y, cz - 0.01), (wx + 0.04, dy, cz - 0.01), 0.14, 24)[1:]
    pts += [(wx, dy, cz - 0.10), (wx, dy, 0.40), (wx, dy + 0.04, 0.33)]
    for i, (hx, hy) in enumerate(hooks):
        obj(f'F12 pendant hook{i}', torus_bm(0.012, 0.0025, 16, 6), M['brass'], None, loc=(hx, hy, H - 0.015), rot=(math.pi / 2, 0, 0))
        obj(f'F12 pendant hookbase{i}', cylb(0.008, 0.008, 12, H - 0.008), M['brass'], None, loc=(hx, hy, 0))
    o = tube('F12 pendant cord', [(p[0] - x, p[1] - y, p[2]) for p in pts], 0.0035, M['cord'], R)
    obj('F12 pendant socket', rbox(0.006, 0.07, 0.115, 0.0015, 1, 0.255), M['socket'], None, loc=(1.218, dy + 0.06, 0))
    obj('F12 pendant plug', rbox(0.02, 0.035, 0.045, 0.006, 2, 0.285), M['cord'], None, loc=(1.228, dy + 0.06, 0))

def sofa(f, M):
    """Sleeper sofa: woven upholstery, slim track arms, two box seat cushions and two loose back cushions, walnut legs."""
    w, d = f['w'], f['d']; R = root('F12 Sleeper sofa', f['x'], f['y'], f.get('rot', 0)); m = M['sofa']
    lh = 0.13; aw = 0.15
    for sx in (-1, 1):
        for sy in (-1, 1):
            o = obj(f'F12 sofa leg{sx}{sy}', tbox(0.026, 0.026, 0.042, 0.042, lh, 0.003), M['walnut_z'], R, loc=(sx * (w / 2 - 0.07), sy * (d / 2 - 0.07), 0))
            o.rotation_euler = (sy * math.radians(5), -sx * math.radians(5), 0); o.location.z = 0.0
    obj('F12 sofa base', rbox(w - 0.01, d - 0.02, 0.22, 0.025, 3, lh), m, R)
    for sx in (-1, 1):
        obj(f'F12 sofa arm{sx}', rbox(aw, d, 0.50, 0.045, 4, lh), m, R, loc=(sx * (w / 2 - aw / 2), 0, 0))
    obj('F12 sofa back', rbox(w - 2 * aw + 0.02, 0.17, 0.46, 0.04, 4, lh + 0.18), m, R, loc=(0, d / 2 - 0.085, 0))
    cw = (w - 2 * aw) / 2; sd = d - 0.17 - 0.01
    for k, sx in enumerate((-1, 1)):
        o = obj(f'F12 sofa seat{k}', cushion_bm(cw - 0.01, sd, 0.15, 0.12, 0.35, 0.12, seed=k, wob=0.03), m, R, loc=(sx * cw / 2, -d / 2 + sd / 2 + 0.005, lh + 0.22 + 0.072))
        o = obj(f'F12 sofa backc{k}', cushion_bm(cw - 0.02, 0.44, 0.19, 0.18, 0.5, 0.3, seed=k + 3, wob=0.05), m, R,
                loc=(sx * cw / 2, d / 2 - 0.17 - 0.08, lh + 0.22 + 0.15 + 0.21))
        o.rotation_euler = (math.radians(79), 0, 0)
    # fold-out mechanism hint: a dark gap line under the seat front
    obj('F12 sofa gap', rbox(w - 2 * aw, 0.004, 0.008, 0, 1, lh + 0.215), M['plastic'], R, loc=(0, -d / 2 + 0.005, 0), smooth=False)

def bed(f, M):
    """Super king: linen-upholstered platform with a channel-tufted headboard, mattress, duvet with a turned-down sheet, pillows."""
    w, d = f['w'], f['d']; R = root('F12 Super king bed', f['x'], f['y'], f.get('rot', 0)); L = M['bedlinen']
    hbT = 0.09; hbH = 1.15; rail = 0.30; fw, fd = w - 0.02, d - hbT - 0.01
    yc = -d / 2 + fd / 2   # frame centre (frame from foot to headboard face)
    obj('F12 bed frame', rbox(fw, fd, rail - 0.06, 0.03, 3, 0.06), L, R, loc=(0, yc, 0))
    obj('F12 bed plinth', rbox(fw - 0.12, fd - 0.12, 0.06, 0.003, 1, 0.0), M['plastic'], R, loc=(0, yc, 0))
    # headboard: a frame plus vertical channels
    yh = d / 2 - hbT / 2
    obj('F12 bed headframe', rbox(w, hbT * 0.6, hbH, 0.02, 3, 0.0), L, R, loc=(0, yh + hbT * 0.2, 0))
    nch = 9; cw = (w - 0.04) / nch
    for k in range(nch):
        o = obj(f'F12 bed channel{k}', cushion_bm(cw - 0.004, hbH - 0.36, 0.085, 0.45, 0.55, 0.0, 16, 12), L, R,
                loc=(-w / 2 + 0.02 + cw * (k + 0.5), yh - 0.01, rail + (hbH - 0.36) / 2 + 0.03))
        o.rotation_euler = (math.pi / 2, 0, 0)
        o.scale = (1, 1, 1)
    # mattress
    mw, ml, mz = 1.82, fd - 0.06, rail
    obj('F12 bed mattress', rbox(mw, ml, 0.24, 0.05, 4, mz), M['mattress'], R, loc=(0, yc - 0.01, 0))
    mt = mz + 0.24
    # fitted sheet edge peeking out under the duvet at the head
    # duvet: lies on the mattress from 0.55 m below the headboard to the foot, hangs over both sides and the foot
    dl = ml - 0.62; dy = yc - ml / 2 + dl / 2
    o = obj('F12 bed duvet', sheet_bm(mw, dl, mt + 0.045, 0.26, 0.07, 46, 40, (1, 1, 0, 1), 0.010, 1.3, 0.025), M['duvet'], R, loc=(0, dy, 0))
    solidify(o, 0.035)
    # turned-down top: sheet folded over the duvet edge
    o = obj('F12 bed turndown', sheet_bm(mw + 0.02, 0.30, mt + 0.075, 0.25, 0.06, 46, 8, (1, 1, 0, 0), 0.006, 2.1, 0.01), M['sheet'], R,
            loc=(0, dy + dl / 2 - 0.12, 0))
    solidify(o, 0.012)
    o = obj('F12 bed sheettop', sheet_bm(mw, 0.62, mt + 0.008, 0.2, 0.05, 40, 8, (1, 1, 0, 0), 0.004, 3.3, 0.004), M['sheet'], R,
            loc=(0, yc + ml / 2 - 0.30, 0))
    solidify(o, 0.006)
    # sleeping pillows leaning on the headboard (parented to an empty so decor can make room for euro shams)
    pe = root('F12 bed pillows', 0, 0, 0); pe.parent = R
    for k, sx in enumerate((-1, 1)):
        o = obj(f'F12 bed pillow{k}', cushion_bm(0.86, 0.50, 0.17, 0.28, 0.6, 0.45, seed=k * 2.2, wob=0.06), M['pillow'], pe,
                loc=(sx * 0.45, d / 2 - hbT - 0.24, mt + 0.25))
        o.rotation_euler = (math.radians(50), 0, math.radians(sx * 2))

def nightstand(f, M, k):
    w, d, hh = f['w'], f['d'], f.get('h', 0.6); R = root(f'F12 Nightstand{k}', f['x'], f['y'], f.get('rot', 0))
    lh = 0.17; wz, wx = M['walnut_z'], M['walnut_x']
    for sx in (-1, 1):
        for sy in (-1, 1):
            o = obj(f'F12 ns{k} leg{sx}{sy}', tbox(0.022, 0.022, 0.032, 0.032, lh + 0.01, 0.003), wz, R, loc=(sx * (w / 2 - 0.035), sy * (d / 2 - 0.035), 0))
    t = 0.018
    obj(f'F12 ns{k} top', rbox(w, d, t, 0.004, 2, hh - t), wx, R)
    obj(f'F12 ns{k} bottom', rbox(w, d, t, 0.003, 2, lh), wx, R)
    for sx in (-1, 1): obj(f'F12 ns{k} side{sx}', rbox(t, d, hh - lh - 2 * t, 0.002, 1, lh + t), wz, R, loc=(sx * (w / 2 - t / 2), 0, 0))
    obj(f'F12 ns{k} back', rbox(w - 2 * t, 0.008, hh - lh - 2 * t, 0, 1, lh + t), wz, R, loc=(0, d / 2 - 0.004, 0))
    obj(f'F12 ns{k} shelf', rbox(w - 2 * t, d - 0.02, 0.014, 0.002, 1, hh - 0.20), wx, R)
    dz0 = hh - 0.185
    obj(f'F12 ns{k} drawer', rbox(w - 2 * t - 0.004, 0.018, 0.16, 0.003, 2, dz0), wx, R, loc=(0, -d / 2 + 0.012, 0))
    obj(f'F12 ns{k} knob', lathe([(0, 0), (0.012, 0), (0.014, 0.008), (0.006, 0.02), (0, 0.02)], 16), M['brass'], R,
        loc=(0, -d / 2 + 0.003, dz0 + 0.08), rot=(math.pi / 2, 0, 0))

def table_lamp(f, M, k):
    x, y, z = f['x'], f['y'], f.get('z', 0.6); R = root(f'F12 Lamp{k}', x, y, 0)
    obj(f'F12 lamp{k} base', lathe([(0, 0), (0.06, 0), (0.085, 0.03), (0.098, 0.09), (0.09, 0.15), (0.06, 0.20), (0.03, 0.235), (0.024, 0.26), (0, 0.26)], 40),
        M['lampglaze'], R, loc=(0, 0, z))
    obj(f'F12 lamp{k} cap', cylb(0.026, 0.02, 20, z + 0.26), M['brass'], R)
    obj(f'F12 lamp{k} stem', cylb(0.006, 0.09, 12, z + 0.28), M['brass'], R)
    r, zb, hgt = 0.165, z + 0.30, 0.22
    obj(f'F12 lamp{k} shade', lathe([(r, zb), (r * 0.92, zb + hgt), (r * 0.92 - 0.003, zb + hgt), (r - 0.003, zb)], 56, closed=True), M['linen'], R)
    obj(f'F12 lamp{k} bulb', lathe([(0, z + 0.33), (0.028, z + 0.35), (0.03, z + 0.38), (0.012, z + 0.41), (0, z + 0.41)], 16), M['bulb'], R)
    tube(f'F12 lamp{k} cord', [(0, -0.03, z + 0.01), (0.0, -0.12, z + 0.004), (0.03, -0.185, z - 0.02), (0.04, -0.19, 0.3), (0.06, -0.19, 0.01)], 0.0025, M['cord'], R, kind='NURBS')

# ------------------------------------------------------------------ plants
def pot(name, R, r, h, m, z0=0.0, soil=True, M=None, ribs=0):
    prof = [(0, z0), (r * 0.78, z0), (r * 0.82, z0 + 0.01), (r, z0 + h * 0.9), (r * 1.02, z0 + h), (r * 0.94, z0 + h), (r * 0.9, z0 + h * 0.75), (0, z0 + h * 0.75)]
    bm = lathe(prof, 48)
    if ribs:
        for v in bm.verts:
            a = math.atan2(v.co.y, v.co.x); rr = math.hypot(v.co.x, v.co.y)
            if rr > r * 0.85 and v.co.z > z0 + 0.012: s = 1 + 0.025 * math.cos(a * ribs); v.co.x *= s; v.co.y *= s
    obj(f'{name} pot', bm, m, R)
    if soil: obj(f'{name} soil', cylb(r * 0.92, 0.01, 32, z0 + h * 0.86), M['soil'], R)

def _leaf_quad(bm, uv, origin, fwd, side, L, W, cup=0.25, droop=0.25, nu=5, nv=7, twist=0.0):
    """Add a bent leaf card to bm: base at origin, blade along fwd (unit), width along side (unit); UV u across, v base->tip."""
    up = fwd.cross(side).normalized(); rows = []
    for j in range(nv + 1):
        t = j / nv; row = []
        for i in range(nu + 1):
            s = i / nu * 2 - 1
            p = origin + fwd * (t * L) + side * (s * W / 2 * math.cos(twist * t)) + up * (s * W / 2 * math.sin(twist * t))
            p = p + up * (cup * W * s * s - droop * L * t * t)
            row.append(bm.verts.new(p))
        rows.append(row)
    for j in range(nv):
        for i in range(nu):
            fc = bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
            for l, (a, b) in zip(fc.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[uv].uv = (a / nu, b / nv)

def monstera(f, M):
    x, y, z0, hh = f['x'], f['y'], f.get('z', 1.0), f.get('h', 0.7); R = root('F12 Monstera', x, y, 0); rnd = random.Random(7)
    pr = 0.12
    pot('F12 Monstera', R, pr, 0.22, M['potw'], z0, M=M, ribs=0)
    obj('F12 Monstera saucer', cylb(pr * 0.95, 0.012, 32, z0), M['walnut_x'], R)
    zs = z0 + 0.20
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); stems = []
    # leaves fan out mostly into the hall (-x) and along the wall (+-y), not into the wall (+x)
    leaves = [(-170, 0.36, 0.29), (150, 0.33, 0.27), (-140, 0.42, 0.26), (120, 0.28, 0.24), (175, 0.24, 0.22), (-110, 0.31, 0.25),
              (95, 0.20, 0.20), (-95, 0.22, 0.21), (160, 0.45, 0.23)]
    for k, (az, ht, size) in enumerate(leaves):
        a = math.radians(az + rnd.uniform(-8, 8)); reach = 0.12 + 0.20 * size / 0.3; out_ = Vector((math.cos(a), math.sin(a), 0))
        base = Vector((0.02 * math.cos(a), 0.02 * math.sin(a), zs))
        tip = Vector((reach * math.cos(a), reach * math.sin(a), zs + ht * rnd.uniform(0.85, 1.05) * hh / 0.7))
        mid = base.lerp(tip, 0.5) + Vector((0, 0, 0.06)) - out_ * 0.03
        stems.append([tuple(base), tuple(base.lerp(mid, 0.5)), tuple(mid), tuple(tip)])
        out = Vector((math.cos(a), math.sin(a), 0)); fwd = (out * 0.85 + Vector((0, 0, -0.35 - 0.2 * rnd.random()))).normalized()
        if ht > 0.4: fwd = (out * 0.8 + Vector((0, 0, 0.05))).normalized()
        side = Vector((0, 0, 1)).cross(out).normalized()
        L = size * 1.25; W = size * 1.15
        _leaf_quad(bm, uv, tip - fwd * 0.02, fwd, side, L, W, cup=-0.10, droop=0.18, nu=6, nv=8, twist=rnd.uniform(-0.3, 0.3))
    obj('F12 Monstera leaves', bm, M['monstera'], R, smooth=True)
    for k, pts in enumerate(stems): tube(f'F12 Monstera petiole{k}', pts, 0.005, M['stem'], R, kind='NURBS')

def croton(f, M):
    x, y, z0, hh = f['x'], f['y'], f.get('z', 1.8), f.get('h', 0.55); R = root('F12 Croton', x, y, 0); rnd = random.Random(3)
    pr = 0.11
    pot('F12 Croton', R, pr, 0.21, M['potw'], z0, M=M)
    zs = z0 + 0.18; bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
    for s in range(5):   # five woody stems with leaf whorls up each
        a0 = 2 * math.pi * s / 5 + 0.5; top = zs + (hh - 0.22) * rnd.uniform(0.75, 1.0)
        b = Vector((0.025 * math.cos(a0), 0.025 * math.sin(a0), zs)); t = Vector((0.06 * math.cos(a0), 0.06 * math.sin(a0), top))
        tube(f'F12 Croton stem{s}', [tuple(b), tuple(b.lerp(t, 0.5) + Vector((0.01, 0, 0))), tuple(t)], 0.006, M['bark'], R, kind='NURBS')
        n = 12
        for i in range(n):
            u = 0.15 + 0.75 * i / (n - 1); p = b.lerp(t, u); a = a0 + i * 2.4 + rnd.uniform(-0.3, 0.3)
            if math.cos(a) < -0.2: a = math.pi - a          # keep the leaves off the wall behind the bookcase (-x)
            out = Vector((math.cos(a), math.sin(a), 0)); tilt = -0.30 + 0.75 * u + rnd.uniform(-0.15, 0.15)   # lower leaves droop, top ones rise
            fwd = (out + Vector((0, 0, tilt))).normalized(); side = Vector((0, 0, 1)).cross(out).normalized()
            L = rnd.uniform(0.22, 0.30) * (1.1 - 0.35 * u); W = L * rnd.uniform(0.36, 0.46)
            _leaf_quad(bm, uv, p, fwd, side, L, W, cup=0.12, droop=0.12, nu=4, nv=6, twist=rnd.uniform(-0.6, 0.6))
    obj('F12 Croton leaves', bm, M['croton'], R, smooth=True)

def olive(f, M):
    """Olive tree: twin twisting trunks in a ribbed concrete pot, airy canopy of ~900 narrow silver-green leaves."""
    x, y, hh = f['x'], f['y'], f.get('h', 1.6); R = root('F12 Olive tree', x, y, 0); rnd = random.Random(21)
    pr = 0.17; ph = 0.40
    pot('F12 Olive', R, pr, ph, M['potc'], 0.0, M=M, ribs=24)
    obj('F12 Olive mulch', cylb(pr * 0.9, 0.012, 32, ph * 0.86 + 0.004), M['bark'], R)
    zs = ph * 0.86
    cen = Vector((-0.07, -0.05, 1.22))    # canopy centre, shifted away from the window and the wall
    trunks = []
    for s, (dx, dy, ph_) in enumerate(((0.02, 0.0, 0.0), (-0.03, 0.02, 2.0))):
        pts = []
        for k in range(7):
            t = k / 6; zz = zs + (0.95 - zs) * t
            pts.append((dx + 0.035 * math.sin(t * 5 + ph_) + (cen.x * 0.6) * t, dy + 0.03 * math.cos(t * 4 + ph_) + cen.y * 0.6 * t, zz))
        trunks.append(pts); tube(f'F12 Olive trunk{s}', pts, 0.022 - 0.004 * s, M['bark'], R, kind='NURBS', res=3)
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); nl = 0
    for b in range(12):
        tr = trunks[b % 2]; p0 = Vector(tr[-1 - rnd.randint(0, 1)])
        az = 2 * math.pi * b / 12 * 1.0 + rnd.uniform(-0.3, 0.3); el = rnd.uniform(0.2, 0.9)
        dirv = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
        Lb = rnd.uniform(0.28, 0.42)
        p1 = p0 + dirv * Lb * 0.5 + Vector((0, 0, 0.05)); p2 = p0 + dirv * Lb
        # keep the canopy off the window (x 7.84 - 0.06) and the wall behind (y 8.458 + 0.06)
        for p in (p1, p2):
            p.x = min(p.x, 7.84 - 0.08 - x); p.y = max(p.y, 8.458 + 0.08 - y)
        tube(f'F12 Olive branch{b}', [tuple(p0), tuple(p1), tuple(p2)], 0.008, M['bark'], R, kind='NURBS')
        for tw in range(6):   # twigs off the branch, carrying the leaves
            q0 = p0.lerp(p2, 0.35 + 0.13 * tw); az2 = az + rnd.uniform(-1.2, 1.2); el2 = rnd.uniform(-0.3, 0.6)
            d2 = Vector((math.cos(az2) * math.cos(el2), math.sin(az2) * math.cos(el2), math.sin(el2))); Lt = rnd.uniform(0.14, 0.24)
            q1 = q0 + d2 * Lt; q1.x = min(q1.x, 7.84 - 0.06 - x); q1.y = max(q1.y, 8.458 + 0.06 - y)
            tube(f'F12 Olive twig{b}_{tw}', [tuple(q0), tuple(q1)], 0.003, M['bark'], R)
            for i in range(20):
                u = 0.1 + 0.9 * i / 19; p = q0.lerp(q1, u); a = rnd.uniform(0, 2 * math.pi)
                side_ = (d2.cross(Vector((math.cos(a), math.sin(a), 0.3)))).normalized()
                fwd = (side_ * 0.8 + d2 * 0.5 + Vector((0, 0, rnd.uniform(-0.4, 0.2)))).normalized()
                sd = fwd.cross(Vector((0, 0, 1))); sd = sd.normalized() if sd.length > 1e-4 else Vector((1, 0, 0))
                L = rnd.uniform(0.055, 0.085); W = L * 0.2
                _leaf_quad(bm, uv, p, fwd, sd, L, W, cup=0.3, droop=0.2, nu=2, nv=3, twist=rnd.uniform(-0.8, 0.8)); nl += 1
    o = obj('F12 Olive leaves', bm, [M['olive']], R, smooth=True)
    return nl

# ------------------------------------------------------------------ entry
def apply(ctx):
    C = util.coll('FurnitureDetail'); f4.C = C; f4.H = H
    M = mats()
    fur = ctx['spec']['furniture']; F = {}
    for fr in fur: F.setdefault(fr.get('label'), []).append(fr)
    done = []
    def do(label, fn, *a, hide=None):
        fs = F.get(label)
        if not fs: return
        util.hide(*(hide or [label + '_*']))
        for k, fr in enumerate(fs): fn(fr, M, *a) if len(fs) == 1 else fn(fr, M, k, *a)
        done.append(label)
    do('Desk 1', f4.desk); do('Office chair 1', f4.office_chair)
    do('Desk 2', f4.desk); do('Office chair 2', f4.office_chair)
    do('55in TV', tv)
    do('Plug-in pendant', pendant, hide=['Plug-in pendant_cord', 'Plug-in pendant_globe'])
    do('Floor lamp', f4.floor_lamp, hide=['Floor lamp_base', 'Floor lamp_pole', 'Floor lamp_shade'])
    do('Pet bed', f4.pet_bed); do('Wool rug 8x5 ft', f4.rug)
    do('Sleeper sofa', sofa); do('Super king bed', bed)
    do('Nightstand', nightstand); do('Lamp', table_lamp, hide=['Lamp_base*', 'Lamp_shade*'])
    do('Olive tree', olive); do('Croton', croton); do('Monstera', monstera)
    print('furniture_v1208 layer:', ', '.join(done), flush=True)
