"""Kitchen detail layer: cabinet fronts with shadow gaps and pulls, French-door fridge in a wood housing,
30-inch gas range with under-cabinet hood, undermount sink and pull-down faucet, stainless dishwasher,
sage subway backsplash, under-cabinet LEDs, countertop microwave and a little counter life.
Everything sits inside the spec's kitchen boxes (k_base, k_upper, fridge_tall, range, hood, sink), which it hides."""
import bpy, bmesh, math, random
from mathutils import Matrix, Vector, Euler
from enhance import util

COL = None


# ---------------------------------------------------------------- materials
def _nodes(m):
    nt = m.node_tree
    return nt, nt.nodes, nt.nodes['Principled BSDF']


def kmat(name, col, rough=0.5, metal=0.0, emit=None, coat=0.0, aniso=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    _, _, b = _nodes(m)
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.05
    if aniso: b.inputs['Anisotropic'].default_value = aniso
    if emit:
        b.inputs['Emission Color'].default_value = (*emit[0], 1); b.inputs['Emission Strength'].default_value = emit[1]
    m.diffuse_color = (*col, 1)
    return m


def _ramp(nodes, stops, interp='LINEAR'):
    r = nodes.new('ShaderNodeValToRGB'); cr = r.color_ramp; cr.interpolation = interp
    while len(cr.elements) < len(stops): cr.elements.new(0.5)
    for e, (p, c) in zip(cr.elements, stops):
        e.position = p; e.color = (*c, 1)
    return r


def mat_tile():
    """Glossy sage-green 3x6 in subway tile, running bond, warm light grout (brick texture on world x/z)."""
    m = bpy.data.materials.get('k_tile')
    if m: return m
    m = bpy.data.materials.new('k_tile'); m.use_nodes = True
    nt, n, b = _nodes(m)
    tc = n.new('ShaderNodeTexCoord'); sep = n.new('ShaderNodeSeparateXYZ'); com = n.new('ShaderNodeCombineXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs[0])
    nt.links.new(sep.outputs['X'], com.inputs['X']); nt.links.new(sep.outputs['Z'], com.inputs['Y'])
    br = n.new('ShaderNodeTexBrick'); br.offset = 0.5; br.offset_frequency = 2
    br.inputs['Scale'].default_value = 1.0; br.inputs['Brick Width'].default_value = 0.1524
    br.inputs['Row Height'].default_value = 0.0762; br.inputs['Mortar Size'].default_value = 0.0022
    br.inputs['Mortar Smooth'].default_value = 0.35; br.inputs['Bias'].default_value = 0.0
    br.inputs['Color1'].default_value = (0.56, 0.63, 0.55, 1); br.inputs['Color2'].default_value = (0.61, 0.67, 0.59, 1)
    br.inputs['Mortar'].default_value = (0.80, 0.78, 0.73, 1)
    nt.links.new(com.outputs[0], br.inputs['Vector'])
    # gentle glaze mottling
    nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 18; nz.inputs['Detail'].default_value = 3
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    mix = n.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
    mix.inputs['Factor'].default_value = 0.12
    nt.links.new(br.outputs['Color'], mix.inputs['A']); nt.links.new(nz.outputs['Color'], mix.inputs['B'])
    nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    rr = _ramp(n, [(0.0, (0.08,) * 3), (1.0, (0.7,) * 3)])
    nt.links.new(br.outputs[1], rr.inputs[0]); nt.links.new(rr.outputs['Color'], b.inputs['Roughness'])
    bump = n.new('ShaderNodeBump'); bump.invert = True; bump.inputs['Strength'].default_value = 0.6
    bump.inputs['Distance'].default_value = 0.002
    nt.links.new(br.outputs[1], bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Coat Weight'].default_value = 0.0
    m.diffuse_color = (0.58, 0.65, 0.57, 1)
    return m


def mat_quartz():
    """Pale quartz-look counter with faint grey veining."""
    m = bpy.data.materials.get('k_quartz')
    if m: return m
    m = bpy.data.materials.new('k_quartz'); m.use_nodes = True
    nt, n, b = _nodes(m)
    tc = n.new('ShaderNodeTexCoord')
    wv = n.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'DIAGONAL'; wv.wave_profile = 'SIN'
    wv.inputs['Scale'].default_value = 0.9; wv.inputs['Distortion'].default_value = 9
    wv.inputs['Detail'].default_value = 6; wv.inputs['Detail Roughness'].default_value = 0.6
    nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
    base, vein = (0.91, 0.90, 0.87), (0.66, 0.65, 0.63)
    r = _ramp(n, [(0.0, base), (0.90, base), (0.985, vein), (1.0, vein)])
    nt.links.new(wv.outputs[1], r.inputs[0])
    nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 400; nz.inputs['Detail'].default_value = 1
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    mix = n.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 0.05
    nt.links.new(r.outputs['Color'], mix.inputs['A']); nt.links.new(nz.outputs['Color'], mix.inputs['B'])
    nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.16
    m.diffuse_color = (*base, 1)
    return m


def mat_wood(name='k_wood', c0=(0.68, 0.57, 0.44), c1=(0.55, 0.44, 0.32), scale=26, vertical=True):
    """Fine vertical-grain wood matching build.py's 'cab' tones."""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt, n, b = _nodes(m)
    tc = n.new('ShaderNodeTexCoord'); mp = n.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1, 1, 0.07) if vertical else (0.07, 1, 1)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    wv = n.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'X' if vertical else 'Z'
    wv.wave_profile = 'SAW'
    wv.inputs['Scale'].default_value = scale; wv.inputs['Distortion'].default_value = 7
    wv.inputs['Detail'].default_value = 3; wv.inputs['Detail Scale'].default_value = 1.5
    nt.links.new(mp.outputs['Vector'], wv.inputs['Vector'])
    r = _ramp(n, [(0.0, c0), (0.55, c0), (1.0, c1)])
    nt.links.new(wv.outputs[1], r.inputs[0])
    nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3; nz.inputs['Detail'].default_value = 2
    nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    mix = n.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 0.15
    nt.links.new(r.outputs['Color'], mix.inputs['A']); nt.links.new(nz.outputs['Color'], mix.inputs['B'])
    nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.42; b.inputs['Coat Weight'].default_value = 0.15
    m.diffuse_color = (*c0, 1)
    return m


def mat_towel():
    m = bpy.data.materials.get('k_towel')
    if m: return m
    m = bpy.data.materials.new('k_towel'); m.use_nodes = True
    nt, n, b = _nodes(m)
    tc = n.new('ShaderNodeTexCoord')
    wv = n.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'X'; wv.wave_profile = 'SAW'
    wv.inputs['Scale'].default_value = 7.0; wv.inputs['Distortion'].default_value = 0
    nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
    cream, navy = (0.86, 0.84, 0.78), (0.10, 0.17, 0.32)
    r = _ramp(n, [(0.0, cream), (0.62, navy), (0.70, cream), (0.80, navy), (0.86, cream)], 'CONSTANT')
    nt.links.new(wv.outputs[1], r.inputs[0]); nt.links.new(r.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.95; b.inputs['Sheen Weight'].default_value = 0.4
    m.diffuse_color = (*cream, 1)
    return m


def materials():
    M = {}
    M['wood'] = mat_wood()
    M['white'] = bpy.data.materials.get('cab_white') or kmat('k_white', (0.88, 0.88, 0.86), 0.35)
    M['gap'] = kmat('k_gap', (0.035, 0.032, 0.03), 0.8)
    M['quartz'] = mat_quartz()
    M['tile'] = mat_tile()
    M['steel'] = kmat('k_steel', (0.80, 0.80, 0.81), 0.24, 1.0, aniso=0.4)
    M['steel_dk'] = kmat('k_steel_dark', (0.45, 0.45, 0.46), 0.35, 1.0)
    M['alu'] = kmat('k_alu', (0.55, 0.55, 0.55), 0.45, 1.0)
    M['iron'] = kmat('k_castiron', (0.02, 0.02, 0.02), 0.55, 0.4)
    M['enamel'] = kmat('k_enamel', (0.012, 0.012, 0.013), 0.18)
    M['glass_dk'] = kmat('k_glass_dark', (0.004, 0.004, 0.005), 0.03, coat=1.0)
    M['pull'] = kmat('k_pull', (0.02, 0.02, 0.02), 0.38, 0.6)
    M['black'] = kmat('k_plastic_black', (0.015, 0.015, 0.015), 0.45)
    M['led'] = kmat('k_led', (1, 0.9, 0.75), 0.5, emit=((1.0, 0.84, 0.62), 12.0))
    M['hoodlight'] = kmat('k_hood_light', (1, 0.9, 0.75), 0.5, emit=((1.0, 0.86, 0.66), 20.0))
    M['display'] = kmat('k_display', (0.01, 0.01, 0.01), 0.2, emit=((0.55, 0.85, 1.0), 3.0))
    M['porcelain'] = bpy.data.materials.get('porcelain') or kmat('k_porcelain', (0.95, 0.95, 0.95), 0.15)
    M['stoneware'] = kmat('k_stoneware', (0.78, 0.74, 0.66), 0.4)
    M['terracotta'] = bpy.data.materials.get('terracotta') or kmat('k_terracotta', (0.55, 0.30, 0.20), 0.7)
    M['soil'] = kmat('k_soil', (0.06, 0.04, 0.03), 0.95)
    M['basil'] = kmat('k_basil', (0.10, 0.30, 0.05), 0.45)
    M['thyme'] = kmat('k_thyme', (0.10, 0.20, 0.07), 0.6)
    M['stem'] = kmat('k_stem', (0.20, 0.30, 0.10), 0.6)
    M['orange'] = kmat('k_orange', (0.85, 0.33, 0.03), 0.45)
    M['lemon'] = kmat('k_lemon', (0.88, 0.72, 0.08), 0.42)
    M['apple'] = kmat('k_apple', (0.50, 0.05, 0.04), 0.28)
    M['apple_g'] = kmat('k_apple_green', (0.45, 0.62, 0.16), 0.32)
    M['board'] = mat_wood('k_board', (0.50, 0.33, 0.18), (0.36, 0.22, 0.11), 18)
    M['board2'] = mat_wood('k_board2', (0.30, 0.19, 0.11), (0.20, 0.12, 0.07), 14)
    M['block'] = mat_wood('k_knifeblock', (0.42, 0.28, 0.16), (0.30, 0.19, 0.10), 16)
    M['spoon'] = kmat('k_spoon_wood', (0.62, 0.45, 0.28), 0.6)
    M['kettle'] = kmat('k_kettle', (0.86, 0.83, 0.76), 0.22, coat=0.6)
    M['towel'] = mat_towel()
    return M


# ---------------------------------------------------------------- geometry helpers
class MB:
    """Accumulate primitives into one bmesh, then emit one object with one material."""
    def __init__(s): s.bm = bmesh.new()

    def _smooth(s, verts, on):
        for f in {f for v in verts for f in v.link_faces}:
            f.smooth = on and len(f.verts) <= 4

    def box(s, x0, x1, y0, y1, z0, z1):
        m = Matrix.Translation(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)) @ Matrix.Diagonal((x1 - x0, y1 - y0, z1 - z0, 1))
        bmesh.ops.create_cube(s.bm, size=1, matrix=m); return s

    def obox(s, c, size, rot=(0, 0, 0)):
        m = Matrix.Translation(c) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Diagonal((*size, 1))
        bmesh.ops.create_cube(s.bm, size=1, matrix=m); return s

    def cyl(s, c, r, h, axis='z', segs=20, r2=None, rot=None, smooth=True):
        R = {'z': Matrix(), 'x': Matrix.Rotation(math.pi / 2, 4, 'Y'), 'y': Matrix.Rotation(math.pi / 2, 4, 'X')}[axis]
        if rot is not None: R = Euler(rot).to_matrix().to_4x4()
        v = bmesh.ops.create_cone(s.bm, cap_ends=True, segments=segs, radius1=r, radius2=r if r2 is None else r2,
                                  depth=h, matrix=Matrix.Translation(c) @ R)['verts']
        s._smooth(v, smooth); return s

    def sphere(s, c, r, scale=(1, 1, 1), subd=2, rot=(0, 0, 0)):
        m = Matrix.Translation(c) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Diagonal((*scale, 1))
        v = bmesh.ops.create_icosphere(s.bm, subdivisions=subd, radius=r, matrix=m)['verts']
        for f in {f for vv in v for f in vv.link_faces}: f.smooth = True
        return s

    def lathe(s, c, prof, segs=32):
        """Revolve a (r, dz) profile around a vertical axis at c."""
        rings = []
        for r, dz in prof:
            if r < 1e-6: rings.append([s.bm.verts.new((c[0], c[1], c[2] + dz))])
            else: rings.append([s.bm.verts.new((c[0] + r * math.cos(2 * math.pi * k / segs), c[1] + r * math.sin(2 * math.pi * k / segs), c[2] + dz)) for k in range(segs)])
        for a, b in zip(rings, rings[1:]):
            for k in range(segs):
                if len(a) == 1 and len(b) == 1: continue
                if len(a) == 1: f = s.bm.faces.new((a[0], b[k], b[(k + 1) % segs]))
                elif len(b) == 1: f = s.bm.faces.new((a[k], a[(k + 1) % segs], b[0]))
                else: f = s.bm.faces.new((a[k], a[(k + 1) % segs], b[(k + 1) % segs], b[k]))
                f.smooth = True
        return s

    def prism(s, pts, z0, z1, matrix=None):
        vs = [s.bm.verts.new((x, y, z0)) for x, y in pts]
        f = s.bm.faces.new(vs)
        bmesh.ops.recalc_face_normals(s.bm, faces=[f])
        if f.normal.z > 0: f.normal_flip()
        r = bmesh.ops.extrude_face_region(s.bm, geom=[f])
        top = [e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)]
        bmesh.ops.translate(s.bm, verts=top, vec=(0, 0, z1 - z0))
        allv = vs + top
        if matrix is not None: bmesh.ops.transform(s.bm, matrix=matrix, verts=allv)
        return s

    def done(s, name, mat, bevel=0.0, seg=2):
        bmesh.ops.recalc_face_normals(s.bm, faces=s.bm.faces)
        me = bpy.data.meshes.new(name); s.bm.to_mesh(me); s.bm.free()
        o = bpy.data.objects.new(name, me); o.data.materials.append(mat); COL.objects.link(o)
        if bevel:
            bv = o.modifiers.new('bevel', 'BEVEL'); bv.width = bevel; bv.segments = seg
            bv.limit_method = 'ANGLE'; bv.angle_limit = math.radians(40)
        return o


def rrect(cx, cy, w, d, r, n=6):
    pts = []
    for (sx, sy, a0) in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        ox, oy = cx + sx * (w / 2 - r), cy + sy * (d / 2 - r)
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n); pts.append((ox + r * math.cos(a), oy + r * math.sin(a)))
    return pts


def tube(name, pts, r, mat, res=3):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = r; cu.bevel_resolution = res; cu.use_fill_caps = True
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts): p.co = (*q, 1)
    o = bpy.data.objects.new(name, cu); o.data.materials.append(mat); COL.objects.link(o)
    return o


def arc(c, r, a0, a1, n, plane='yz', x=0.0):
    out = []
    for k in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * k / n)
        if plane == 'yz': out.append((x, c[0] + r * math.cos(a), c[1] + r * math.sin(a)))
        else: out.append((c[0] + r * math.cos(a), x, c[1] + r * math.sin(a)))
    return out


def area_light(name, loc, sx, sy, w, col=(1.0, 0.86, 0.66)):
    ld = bpy.data.lights.new(name, 'AREA'); ld.shape = 'RECTANGLE'; ld.size = sx; ld.size_y = sy
    ld.energy = w; ld.color = col
    o = bpy.data.objects.new(name, ld); o.location = loc; COL.objects.link(o); return o


# ---------------------------------------------------------------- the build
def apply(ctx):
    global COL
    COL = util.coll('Kitchen')
    M = materials()
    B = {b['name']: b for b in ctx['spec']['boxes']}

    def ext(n):
        b = B[n]; z = b.get('z', 0)
        return b['x'] - b['w'] / 2, b['x'] + b['w'] / 2, b['y'] - b['d'] / 2, b['y'] + b['d'] / 2, z, z + b['h']

    X0, X1, YW, YB, _, _ = ext('k_base')            # run 9.016-12.488, back wall y 2.15
    _, _, _, _, ZT, ZC = ext('k_top')               # counter 0.88-0.915
    _, _, _, UYF, UZ0, UZ1 = ext('k_upper')         # uppers front 2.549, z 1.45-2.30
    FX0, FX1, _, _, _, FZ1 = ext('fridge_tall')
    RX0, RX1, _, _, _, _ = ext('range')
    RCX = (RX0 + RX1) / 2
    SCX = B['sink']['x']; SCY = 2.50
    util.hide('k_base', 'k_toe', 'k_top', 'k_upper', 'k_splash', 'fridge_tall', 'range', 'hood', 'sink')

    YF = YB - 0.0035          # door face 2.873
    YD = YF - 0.019           # door back
    YCT = YF + 0.018          # counter front edge
    G = 0.004                 # shadow gap between fronts
    YT = YW + 0.008           # tile face
    END = 0.019               # end-panel thickness

    wood_fr, white_fr, pulls, gaps, steel = MB(), MB(), MB(), MB(), MB()

    def pull_h(xc, z, L, y=YF, off=0.032, r=0.0055):
        pulls.cyl((xc, y + off, z), r, L, 'x', 12)
        for sx in (-1, 1): pulls.cyl((xc + sx * (L / 2 - 0.012), y + off / 2, z), 0.0042, off, 'y', 10)

    def pull_v(x, zc, L, y=YF, off=0.032, r=0.0055):
        pulls.cyl((x, y + off, zc), r, L, 'z', 12)
        for sz in (-1, 1): pulls.cyl((x, y + off / 2, zc + sz * (L / 2 - 0.012)), 0.0042, off, 'y', 10)

    # ---------------- base cabinets
    S_DW = (X0, X0 + 0.60); S_SINK = (X0 + 0.60, X0 + 1.45); S_DR = (X0 + 1.45, RX0); S_R = (RX1, X1 - END)
    FZ0, FZT = 0.104, 0.877
    # dark carcass behind the fronts (only seen through the gaps)
    gaps.box(S_SINK[1], S_DR[1], YW, YD - 0.0005, 0.10, ZT)
    gaps.box(S_R[0], S_R[1], YW, YD - 0.0005, 0.10, ZT)
    gaps.box(S_SINK[0], S_SINK[1], YW, YD - 0.0005, 0.10, 0.66)       # low top: the basin hangs in here
    gaps.box(S_DW[0], S_DW[1], YW, YD - 0.0005, 0.10, ZT)              # dishwasher tub
    wood_fr.box(X1 - END, X1, YW, YF, 0.0, ZT)                          # east end panel
    # sink base: false drawer front + two doors
    a, b = S_SINK; m = (a + b) / 2
    wood_fr.box(a + G / 2, b - G / 2, YD, YF, 0.72, FZT); pull_h(m, 0.80, 0.30)
    wood_fr.box(a + G / 2, m - G / 2, YD, YF, FZ0, 0.716); wood_fr.box(m + G / 2, b - G / 2, YD, YF, FZ0, 0.716)
    pull_v(m - 0.04, 0.60, 0.16); pull_v(m + 0.04, 0.60, 0.16)
    # three-drawer stack
    a, b = S_DR; m = (a + b) / 2
    for z0, z1 in ((FZ0, 0.392), (0.396, 0.684), (0.688, FZT)):
        wood_fr.box(a + G / 2, b - G / 2, YD, YF, z0, z1)
        pull_h(m, z1 - 0.055 if z1 - z0 > 0.2 else (z0 + z1) / 2, 0.22)
    # right of the range: drawer over door
    a, b = S_R; m = (a + b) / 2
    wood_fr.box(a + G / 2, b - G / 2, YD, YF, 0.688, FZT); pull_h(m, 0.7825, 0.22)
    wood_fr.box(a + G / 2, b - G / 2, YD, YF, FZ0, 0.684); pull_v(a + 0.045, 0.57, 0.16)
    # toe kick
    MB().box(X0 + 0.002, X1 - END, YW, YF - 0.065, 0.0, 0.10).done('Kitchen_toe_kick', M['gap'])

    # ---------------- dishwasher (stainless, 60 cm)
    a, b = S_DW
    steel.box(a + 0.004, b - G / 2, YD, YF, FZ0, 0.835)                     # door
    MB().box(a + 0.004, b - G / 2, YD + 0.002, YF - 0.001, 0.838, FZT).done('Kitchen_dw_controls', M['enamel'], 0.002)
    MB().box(b - 0.07, b - 0.055, YF - 0.0005, YF + 0.0004, 0.852, 0.862).done('Kitchen_dw_led', M['display'])
    dh = MB(); dh.cyl(((a + b) / 2, YF + 0.04, 0.79), 0.008, 0.44, 'x', 16)
    for sx in (-1, 1): dh.cyl(((a + b) / 2 + sx * 0.208, YF + 0.02, 0.79), 0.006, 0.04, 'y', 10)
    dh.done('Kitchen_dw_handle', M['steel'])
    wood_fr.box(FX1 - 0.002, a + 0.004, YW, YF, 0.0, ZT)                     # filler strip to the fridge housing

    # ---------------- counter with undermount sink cut-out
    BW, BD, BR = 0.62, 0.42, 0.035
    cut = MB().prism(rrect(SCX, SCY, BW, BD, BR, 6), ZT - 0.02, ZC + 0.02).done('Kitchen_sink_cutter', M['gap'])
    ctr = MB().box(X0, RX0 - 0.002, YW, YCT, ZT, ZC).done('Kitchen_counter_L', M['quartz'])
    bo = ctr.modifiers.new('sink', 'BOOLEAN'); bo.object = cut; bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'
    with bpy.context.temp_override(object=ctr, active_object=ctr, selected_objects=[ctr]):
        bpy.ops.object.modifier_apply(modifier='sink')
    bpy.data.objects.remove(cut)
    bv = ctr.modifiers.new('bevel', 'BEVEL'); bv.width = 0.003; bv.segments = 2; bv.limit_method = 'ANGLE'
    MB().box(RX1 + 0.002, X1, YW, YCT, ZT, ZC).done('Kitchen_counter_R', M['quartz'], 0.003)

    # basin: flange under the counter, steep walls, slightly sloped floor to a centre drain
    bm = bmesh.new(); zt = ZT - 0.001; zb = zt - 0.20
    rings = [(rrect(SCX, SCY, BW + 0.04, BD + 0.04, BR + 0.02), zt), (rrect(SCX, SCY, BW + 0.004, BD + 0.004, BR), zt),
             (rrect(SCX, SCY, BW - 0.004, BD - 0.004, BR), zb + 0.03), (rrect(SCX, SCY, BW - 0.03, BD - 0.03, BR - 0.01), zb)]
    vr = [[bm.verts.new((x, y, z)) for x, y in pts] for pts, z in rings]
    n = len(vr[0])
    for A, Bv in zip(vr, vr[1:]):
        for k in range(n): bm.faces.new((A[k], A[(k + 1) % n], Bv[(k + 1) % n], Bv[k])).smooth = True
    cv = bm.verts.new((SCX, SCY, zb - 0.006))
    for k in range(n): bm.faces.new((vr[-1][k], vr[-1][(k + 1) % n], cv))
    me = bpy.data.meshes.new('Kitchen_sink_basin'); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new('Kitchen_sink_basin', me); ob.data.materials.append(M['steel']); COL.objects.link(ob)
    MB().cyl((SCX, SCY, zb - 0.004), 0.045, 0.006, segs=32).done('Kitchen_sink_drain', M['steel_dk'])
    MB().cyl((SCX, SCY, zb - 0.0005), 0.032, 0.004, segs=32).done('Kitchen_sink_drain_hole', M['gap'])

    # ---------------- backsplash tile (up to the uppers; to the hood over the range)
    HZ0 = 1.60
    MB().box(X0, RX0, YW, YT, ZC, UZ0).box(RX0, RX1, YW, YT, ZC, HZ0).box(RX1, X1, YW, YT, ZC, UZ0).done('Kitchen_backsplash', M['tile'])

    # ---------------- upper cabinets
    UYD = UYF - 0.019; UF0, UF1 = UZ0 + 0.002, UZ1 - 0.002
    for xa, xb, za, ga, gb in ((X0, RX0, UZ0, 0, 0.016), (RX1, X1 - 0.018, UZ0, 0.016, 0), (RX0, RX1, 1.76, 0, 0)):
        gaps.box(xa + ga, xb - gb, YW, UYD - 0.0005, za + 0.016, UZ1 - 0.016)
        white_fr.box(xa, xb, YW, UYD, za, za + 0.016).box(xa, xb, YW, UYD, UZ1 - 0.016, UZ1)   # bottom, top
    white_fr.box(X1 - 0.018, X1, YW, UYF, UZ0, UZ1)                                              # end panel
    white_fr.box(RX0 - 0.016, RX0, YW, UYD, UZ0, UZ1).box(RX1, RX1 + 0.016, YW, UYD, UZ0, UZ1)     # sides flanking the hood
    nd = 5; dw = (RX0 - X0) / nd
    for k in range(nd):
        a, b = X0 + k * dw, X0 + (k + 1) * dw
        white_fr.box(a + G / 2, b - G / 2, UYD, UYF, UF0, UF1)
        px = b - 0.035 if k % 2 == 0 and k < nd - 1 else a + 0.035
        pull_v(px, UF0 + 0.11, 0.16, y=UYF)
    a, b = RX1, X1 - 0.018
    white_fr.box(a + G / 2, b - G / 2, UYD, UYF, UF0, UF1); pull_v(a + 0.035, UF0 + 0.11, 0.16, y=UYF)
    m = RCX
    white_fr.box(RX0 + G / 2, m - G / 2, UYD, UYF, 1.762, UF1); white_fr.box(m + G / 2, RX1 - G / 2, UYD, UYF, 1.762, UF1)
    pull_v(m - 0.035, 1.87, 0.14, y=UYF); pull_v(m + 0.035, 1.87, 0.14, y=UYF)
    # under-cabinet LED strip + its light
    led = MB()
    for xa, xb in ((X0 + 0.03, RX0 - 0.03), (RX1 + 0.03, X1 - 0.05)):
        led.box(xa, xb, UYF - 0.075, UYF - 0.06, UZ0 - 0.004, UZ0)
        area_light(f'Kitchen_led_L{int(xa*10)}', ((xa + xb) / 2, UYF - 0.10, UZ0 - 0.006), xb - xa, 0.03, 9.0 * (xb - xa))
    led.done('Kitchen_led_strip', M['led'])

    # ---------------- fridge housing + French-door fridge
    PW = 0.018
    wood_fr.box(FX0, FX0 + PW, YW, YF + 0.003, 0.0, FZ1)
    wood_fr.box(FX1 - PW, FX1 - 0.002, YW, YF + 0.003, 0.0, FZ1)
    cx0, cx1 = FX0 + PW, FX1 - PW
    gaps.box(cx0, cx1, YW, YD - 0.0005, 1.78, FZ1 - 0.02)
    wood_fr.box(cx0, cx1, YW, YD, 1.785, 1.80).box(cx0, cx1, YW, YF, FZ1 - 0.02, FZ1)
    cm = (cx0 + cx1) / 2
    wood_fr.box(cx0 + 0.002, cm - G / 2, YD, YF, 1.802, FZ1 - 0.022); wood_fr.box(cm + G / 2, cx1 - 0.002, YD, YF, 1.802, FZ1 - 0.022)
    pull_v(cm - 0.035, 1.88, 0.14); pull_v(cm + 0.035, 1.88, 0.14)
    fx0, fx1 = cx0 + 0.004, cx1 - 0.004; fcx = (fx0 + fx1) / 2; FD = YF + 0.003
    gaps.box(fx0, fx1, YW + 0.03, FD - 0.025, 0.0, 1.775)                         # case seen through the seams
    steel.box(fx0, fx1, FD - 0.025, FD, 0.085, 0.775)                              # freezer drawer
    steel.box(fx0, fcx - 0.0025, FD - 0.025, FD, 0.781, 1.775)                     # French doors
    steel.box(fcx + 0.0025, fx1, FD - 0.025, FD, 0.781, 1.775)
    gr = MB().box(fx0 + 0.01, fx1 - 0.01, FD - 0.04, FD - 0.03, 0.012, 0.078)
    for k in range(5): gr.box(fx0 + 0.02, fx1 - 0.02, FD - 0.031, FD - 0.026, 0.020 + k * 0.012, 0.025 + k * 0.012)
    gr.done('Kitchen_fridge_grille', M['black'])
    disp = MB().box(fx0 + 0.07, fx0 + 0.25, FD, FD + 0.003, 1.12, 1.42).done('Kitchen_fridge_dispenser', M['glass_dk'], 0.002)
    MB().box(fx0 + 0.13, fx0 + 0.19, FD + 0.003, FD + 0.0035, 1.385, 1.405).done('Kitchen_fridge_display', M['display'])
    hd = MB()
    for x in (fcx - 0.045, fcx + 0.045):
        hd.cyl((x, FD + 0.045, 1.28), 0.0115, 0.70, 'z', 16)
        for z in (0.955, 1.605): hd.cyl((x, FD + 0.0225, z), 0.008, 0.045, 'y', 12)
    hd.cyl((fcx, FD + 0.045, 0.715), 0.0115, 0.56, 'x', 16)
    for x in (fcx - 0.26, fcx + 0.26): hd.cyl((x, FD + 0.0225, 0.715), 0.008, 0.045, 'y', 12)
    hd.done('Kitchen_fridge_handles', M['steel'])

    # ---------------- 30-inch gas range
    rng = MB()
    rng.box(RX0 + 0.004, RX1 - 0.004, YW + 0.01, YF - 0.012, 0.03, 0.90)               # body
    rng.box(RX0 + 0.004, RX1 - 0.004, YF - 0.012, YF + 0.012, 0.79, 0.90)              # control panel
    rng.box(RX0 + 0.006, RX1 - 0.006, YF - 0.012, YF + 0.014, 0.18, 0.784)             # oven door
    rng.box(RX0 + 0.006, RX1 - 0.006, YF - 0.012, YF + 0.012, 0.035, 0.172)            # storage drawer
    rng.done('Kitchen_range_body', M['steel'], 0.003)
    MB().box(RX0 + 0.002, RX1 - 0.002, YW + 0.002, YF + 0.006, 0.90, ZC).done('Kitchen_range_cooktop', M['enamel'], 0.002)
    MB().box(RX0 + 0.03, RX1 - 0.03, YW + 0.02, YF - 0.04, 0.0, 0.035).done('Kitchen_range_toe', M['black'])
    MB().box(RCX - 0.30, RCX + 0.30, YF + 0.014, YF + 0.0148, 0.33, 0.70).done('Kitchen_range_window_frame', M['enamel'])
    MB().box(RCX - 0.26, RCX + 0.26, YF + 0.0148, YF + 0.0156, 0.37, 0.66).done('Kitchen_range_window', M['glass_dk'])
    kn, rh = MB(), MB()
    for dx in (-0.30, -0.205, 0.0, 0.205, 0.30):
        kn.cyl((RCX + dx, YF + 0.027, 0.845), 0.020, 0.030, 'y', 24).cyl((RCX + dx, YF + 0.0135, 0.845), 0.025, 0.003, 'y', 24)
        kn.box(RCX + dx - 0.0015, RCX + dx + 0.0015, YF + 0.042, YF + 0.0425, 0.85, 0.862)
    kn.done('Kitchen_range_knobs', M['steel_dk'])
    MB().box(RCX - 0.045, RCX + 0.045, YF + 0.012, YF + 0.0128, 0.80, 0.815).done('Kitchen_range_badge', M['display'])
    rh.cyl((RCX, YF + 0.055, 0.745), 0.012, 0.66, 'x', 20)
    for dx in (-0.29, 0.29): rh.cyl((RCX + dx, YF + 0.034, 0.745), 0.0085, 0.042, 'y', 12)
    rh.cyl((RCX, YF + 0.038, 0.135), 0.008, 0.40, 'x', 16)
    for dx in (-0.18, 0.18): rh.cyl((RCX + dx, YF + 0.025, 0.135), 0.006, 0.026, 'y', 10)
    rh.done('Kitchen_range_handles', M['steel'])
    # burners
    BY = (2.35, 2.69); burners = [(RCX - 0.19, BY[0], 0.045), (RCX + 0.19, BY[0], 0.045), (RCX - 0.19, BY[1], 0.045), (RCX + 0.19, BY[1], 0.056)]
    ring, cap = MB(), MB()
    for x, y, rb in burners:
        ring.cyl((x, y, ZC + 0.007), rb + 0.012, 0.014, segs=32)
        cap.cyl((x, y, ZC + 0.019), rb, 0.010, segs=32, r2=rb - 0.004)
    ring.done('Kitchen_range_burner_heads', M['alu']); cap.done('Kitchen_range_burner_caps', M['enamel'])
    # continuous cast-iron grates (two halves)
    gt = MB(); gz0, gz1 = ZC + 0.033, ZC + 0.047; bw = 0.011
    gy0, gy1 = YW + 0.035, YF - 0.008
    for xa, xb in ((RX0 + 0.014, RCX - 0.003), (RCX + 0.003, RX1 - 0.014)):
        gt.box(xa, xb, gy0, gy0 + bw, gz0, gz1).box(xa, xb, gy1 - bw, gy1, gz0, gz1)
        gt.box(xa, xa + bw, gy0, gy1, gz0, gz1).box(xb - bw, xb, gy0, gy1, gz0, gz1)
        ym = (BY[0] + BY[1]) / 2; gt.box(xa, xb, ym - bw / 2, ym + bw / 2, gz0, gz1)
        for fx in (xa, xb - 0.02):
            for fy in (gy0, gy1 - 0.02, ym - 0.01): gt.box(fx, fx + 0.02, fy, fy + 0.02, ZC, gz0)
    for x, y, rb in burners:
        for k in range(6):
            a = math.radians(30 + 60 * k); r0, r1 = rb + 0.016, 0.16
            c = (x + (r0 + r1) / 2 * math.cos(a), y + (r0 + r1) / 2 * math.sin(a), (gz0 + gz1) / 2)
            gt.obox(c, (r1 - r0, bw, gz1 - gz0), (0, 0, a))
    # trim the radial fingers that overshoot the grate frame
    gtob = gt.done('Kitchen_range_grates', M['iron'])
    clip = MB().box(RX0 + 0.014, RX1 - 0.014, gy0, gy1, ZC - 0.01, gz1 + 0.01).done('Kitchen_grate_clip', M['gap'])
    bo = gtob.modifiers.new('clip', 'BOOLEAN'); bo.object = clip; bo.operation = 'INTERSECT'; bo.solver = 'FLOAT'
    with bpy.context.temp_override(object=gtob, active_object=gtob, selected_objects=[gtob]):
        bpy.ops.object.modifier_apply(modifier='clip')
    bpy.data.objects.remove(clip)

    # ---------------- under-cabinet hood
    HY1 = 2.60
    MB().box(RX0 + 0.002, RX1 - 0.002, YW, HY1, HZ0, 1.76).done('Kitchen_hood_body', M['steel'], 0.004)
    fl, sl = MB(), MB()
    for xa, xb in ((RCX - 0.36, RCX - 0.01), (RCX + 0.01, RCX + 0.36)):
        fl.box(xa, xb, 2.19, 2.52, HZ0 - 0.002, HZ0)
        k = 0; x = xa + 0.012
        while x < xb - 0.012:
            sl.box(x, x + 0.012, 2.20, 2.51, HZ0 - 0.006, HZ0 - 0.002); x += 0.022
    fl.done('Kitchen_hood_filter_frame', M['gap']); sl.done('Kitchen_hood_baffles', M['steel_dk'])
    hl = MB()
    for dx in (-0.25, 0.25): hl.cyl((RCX + dx, 2.56, HZ0 - 0.002), 0.026, 0.004, segs=24)
    hl.done('Kitchen_hood_lights', M['hoodlight'])
    bt = MB()
    for k in range(4): bt.cyl((RCX + 0.20 + k * 0.035, HY1 + 0.002, HZ0 + 0.03), 0.0065, 0.004, 'y', 16)
    bt.done('Kitchen_hood_buttons', M['steel_dk'])
    ld = bpy.data.lights.new('Kitchen_hood_spot', 'SPOT'); ld.energy = 12; ld.spot_size = math.radians(130)
    ld.spot_blend = 0.8; ld.shadow_soft_size = 0.06; ld.color = (1.0, 0.86, 0.66)
    so = bpy.data.objects.new('Kitchen_hood_spot', ld); so.location = (RCX, 2.50, HZ0 - 0.01); COL.objects.link(so)

    # emit the accumulated parts
    wood_fr.done('Kitchen_wood_fronts', M['wood'], 0.0018)
    white_fr.done('Kitchen_upper_fronts', M['white'], 0.0018)
    pulls.done('Kitchen_pulls', M['pull'])
    gaps.done('Kitchen_carcass', M['gap'])
    steel.done('Kitchen_appliance_fronts', M['steel'], 0.004, 3)

    faucet_and_soap(M, SCX, YT, ZC)
    counter_life(M, X0, RX0, RX1, X1, YT, ZC, RCX, YF)


def faucet_and_soap(M, SCX, YT, ZC):
    fy = YT + 0.06
    f = MB()
    f.cyl((SCX, fy, ZC + 0.01), 0.029, 0.02, segs=32).cyl((SCX, fy, ZC + 0.12), 0.021, 0.20, segs=32)
    f.cyl((SCX + 0.040, fy, ZC + 0.12), 0.006, 0.05, rot=(0, math.radians(70), 0))      # side lever
    f.cyl((SCX, fy + 0.27, ZC + 0.335 - 0.06), 0.0175, 0.11, segs=24)                   # pull-down spray head
    f.cyl((SCX, fy + 0.27, ZC + 0.335 - 0.116), 0.014, 0.003, segs=24)
    f.done('Kitchen_faucet_body', M['steel'])
    neck = [(SCX, fy, ZC + 0.21), (SCX, fy, ZC + 0.33)] + arc((fy + 0.135, ZC + 0.33), 0.135, 180, 0, 18, x=SCX)[1:] + [(SCX, fy + 0.27, ZC + 0.30)]
    tube('Kitchen_faucet_neck', neck, 0.0135, M['steel'])
    # deck-mounted soap pump
    sx = SCX + 0.20; s = MB()
    s.cyl((sx, fy, ZC + 0.006), 0.019, 0.012, segs=24).cyl((sx, fy, ZC + 0.045), 0.012, 0.07, segs=24)
    s.cyl((sx, fy, ZC + 0.083), 0.017, 0.008, segs=24)
    s.done('Kitchen_soap_pump', M['steel'])
    tube('Kitchen_soap_nozzle', [(sx, fy, ZC + 0.087), (sx, fy + 0.02, ZC + 0.092), (sx, fy + 0.045, ZC + 0.088), (sx, fy + 0.055, ZC + 0.078)], 0.0045, M['steel'])


def counter_life(M, X0, RX0, RX1, X1, YT, ZC, RCX, YF):
    rnd = random.Random(402)

    # --- countertop microwave, left of the sink (dishwasher below)
    mx0, mx1, my0, my1, mz0, mz1 = X0 + 0.04, X0 + 0.54, YT + 0.03, YT + 0.40, ZC + 0.012, ZC + 0.305
    MB().box(mx0, mx1, my0, my1, mz0, mz1).done('Kitchen_microwave_body', M['steel'], 0.006)
    MB().box(mx0 + 0.005, mx1 - 0.12, my1, my1 + 0.006, mz0 + 0.005, mz1 - 0.005).done('Kitchen_microwave_door', M['enamel'], 0.002)
    MB().box(mx0 + 0.03, mx1 - 0.16, my1 + 0.006, my1 + 0.007, mz0 + 0.04, mz1 - 0.04).done('Kitchen_microwave_window', M['glass_dk'])
    MB().box(mx1 - 0.115, mx1 - 0.005, my1, my1 + 0.006, mz0 + 0.005, mz1 - 0.005).done('Kitchen_microwave_panel', M['glass_dk'], 0.002)
    MB().box(mx1 - 0.10, mx1 - 0.02, my1 + 0.006, my1 + 0.0068, mz1 - 0.05, mz1 - 0.025).done('Kitchen_microwave_display', M['display'])
    kp = MB()
    for r in range(4):
        for c in range(3):
            x = mx1 - 0.095 + c * 0.028; z = mz1 - 0.085 - r * 0.026
            kp.box(x, x + 0.02, my1 + 0.006, my1 + 0.008, z, z + 0.016)
    kp.box(mx1 - 0.095, mx1 - 0.019, my1 + 0.006, my1 + 0.009, mz0 + 0.03, mz0 + 0.06)
    kp.done('Kitchen_microwave_keys', M['steel_dk'])
    ft = MB()
    for x in (mx0 + 0.04, mx1 - 0.04):
        for y in (my0 + 0.04, my1 - 0.04): ft.cyl((x, y, ZC + 0.006), 0.012, 0.012, segs=12)
    ft.done('Kitchen_microwave_feet', M['black'])

    # --- herbs in small pots behind the sink
    for i, (hx, kind, potm) in enumerate(((X0 + 0.73, 'basil', 'terracotta'), (X0 + 0.845, 'thyme', 'porcelain'))):
        hy = YT + 0.05; p = MB()
        p.lathe((hx, hy, ZC), [(0, 0), (0.034, 0), (0.044, 0.075), (0.048, 0.077), (0.048, 0.088), (0.042, 0.088), (0.040, 0.08), (0, 0.075)], 28)
        p.done(f'Kitchen_herb_pot{i}', M[potm])
        MB().cyl((hx, hy, ZC + 0.079), 0.039, 0.004, segs=24).done(f'Kitchen_herb_soil{i}', M['soil'])
        lv, st = MB(), MB()
        if kind == 'basil':
            for k in range(26):
                a = rnd.uniform(0, 2 * math.pi); rr = rnd.uniform(0.0, 0.05); z = ZC + rnd.uniform(0.11, 0.21)
                lv.sphere((hx + rr * math.cos(a), hy + rr * math.sin(a), z), rnd.uniform(0.016, 0.024), (1.0, 0.55, 0.16), 1,
                          (rnd.uniform(-0.6, 0.6), rnd.uniform(-0.6, 0.6), a))
            for k in range(5):
                a = rnd.uniform(0, 6.28); st.cyl((hx + 0.01 * math.cos(a), hy + 0.01 * math.sin(a), ZC + 0.12), 0.003, 0.09, segs=6,
                                                  rot=(rnd.uniform(-0.2, 0.2), rnd.uniform(-0.2, 0.2), 0))
        else:
            for k in range(70):
                a = rnd.uniform(0, 2 * math.pi); rr = rnd.uniform(0.0, 0.045); z = ZC + rnd.uniform(0.09, 0.20 - rr)
                lv.sphere((hx + rr * math.cos(a), hy + rr * math.sin(a), z), rnd.uniform(0.006, 0.010), (1, 1, 1.6), 1)
            for k in range(14):
                a = rnd.uniform(0, 6.28); r0 = rnd.uniform(0, 0.03)
                st.cyl((hx + r0 * math.cos(a), hy + r0 * math.sin(a), ZC + 0.13), 0.0018, 0.11, segs=5,
                       rot=(rnd.uniform(-0.35, 0.35), rnd.uniform(-0.35, 0.35), 0))
        lv.done(f'Kitchen_herb_leaves{i}', M[kind]); st.done(f'Kitchen_herb_stems{i}', M['stem'])

    # --- prep zone between sink and range: boards, knife block, crock, fruit bowl
    zx0 = X0 + 1.45
    for name, w, h, t, x, dy, mat in (('Kitchen_board', 0.30, 0.44, 0.018, zx0 + 0.27, 0.0, 'board'),
                                      ('Kitchen_board_small', 0.22, 0.32, 0.016, zx0 + 0.36, 0.024, 'board2')):
        phi = 0.17
        cy = YT + dy + (h / 2) * math.sin(phi) + (t / 2) * math.cos(phi); cz = ZC + (h / 2) * math.cos(phi) + (t / 2) * math.sin(phi)
        mtx = Matrix.Translation((x, cy, cz)) @ Matrix.Rotation(phi, 4, 'X') @ Matrix.Rotation(math.pi / 2, 4, 'X')
        o = MB().prism(rrect(0, 0, w, h, 0.03), -t / 2, t / 2, mtx).done(name, M[mat], 0.004)
    # knife block (leans back), with handles
    th = 0.32; bx, by = zx0 + 0.07, YT + 0.13; bsz = (0.10, 0.15, 0.22)
    cz = ZC + bsz[2] / 2 * math.cos(th) + bsz[1] / 2 * math.sin(th)
    R = Matrix.Rotation(th, 3, 'X'); c = Vector((bx, by, cz))
    MB().obox(c, bsz, (th, 0, 0)).done('Kitchen_knife_block', M['block'], 0.006)
    kh = MB()
    for lx, ly in ((-0.025, -0.035), (0.0, -0.035), (0.025, -0.035), (-0.0125, 0.02), (0.0125, 0.02)):
        p = c + R @ Vector((lx, ly, bsz[2] / 2 + 0.055)); kh.obox(p, (0.016, 0.026, 0.11), (th, 0, 0))
    kh.done('Kitchen_knife_handles', M['black'], 0.004)
    # utensil crock by the range
    cx, cy = RX0 - 0.075, YT + 0.08
    MB().lathe((cx, cy, ZC), [(0, 0.0), (0.05, 0.0), (0.056, 0.01), (0.056, 0.15), (0.050, 0.15), (0.050, 0.02), (0, 0.02)], 32).done('Kitchen_crock', M['stoneware'])
    ut = [(0.012, 0.01, -0.22, 0.10, 0.31, 'spoon'), (-0.015, 0.0, 0.16, 0.18, 0.30, 'spoon'), (0.0, -0.015, 0.05, -0.22, 0.33, 'black'),
          (-0.01, 0.018, -0.08, 0.06, 0.34, 'steel')]
    for i, (dx, dy, ax, ay, L, mat) in enumerate(ut):
        rot = Euler((ax, ay, 0)); d = rot.to_matrix() @ Vector((0, 0, 1))
        base = Vector((cx + dx, cy + dy, ZC + 0.02)); u = MB()
        u.cyl(base + d * (L * 0.45), 0.0055, L * 0.9, rot=(ax, ay, 0), segs=10)
        tip = base + d * L
        if i == 2: u.obox(tip, (0.065, 0.006, 0.08), (ax, ay, 0.3))
        elif i == 3: u.sphere(tip - d * 0.01, 0.032, (1, 1, 0.45), 2, (ax, ay, 0))
        else: u.sphere(tip, 0.024, (0.8, 0.3, 1.5), 2, (ax, ay, 0.5 * i))
        u.done(f'Kitchen_utensil{i}', M[mat])
    # fruit bowl
    fx, fy = zx0 + 0.25, YT + 0.48
    MB().lathe((fx, fy, ZC), [(0, 0), (0.05, 0), (0.058, 0.008), (0.10, 0.032), (0.135, 0.068), (0.13, 0.072),
                              (0.095, 0.04), (0.05, 0.016), (0, 0.013)], 40).done('Kitchen_fruit_bowl', M['stoneware'])
    fr = [(0.0, 0.0, 0.040, 'orange', (1, 1, 0.95)), (0.055, 0.035, 0.038, 'orange', (1, 1, 0.95)), (-0.055, 0.03, 0.036, 'apple', (1, 1, 0.9)),
          (-0.03, -0.06, 0.033, 'lemon', (1.3, 1, 1)), (0.05, -0.05, 0.034, 'apple_g', (1, 1, 0.9)), (0.01, 0.01, 0.036, 'apple', (1, 1, 0.9))]
    for i, (dx, dy, r, mat, sc) in enumerate(fr):
        dist = math.hypot(dx, dy); z = ZC + 0.013 + r * sc[2] + 0.55 * dist * dist / 0.02 * 0.06
        if i == 5: z = ZC + 0.013 + 0.075 + r
        o = MB().sphere((fx + dx, fy + dy, z), r, sc, 3, (0, 0, rnd.uniform(0, 3))).done(f'Kitchen_fruit{i}', M[mat])
        if mat in ('apple', 'apple_g'):
            MB().cyl((fx + dx, fy + dy, z + r * sc[2] + 0.004), 0.002, 0.014, segs=6, rot=(0.3, 0.2, 0)).done(f'Kitchen_fruit_stem{i}', M['stem'])

    # --- kettle and espresso machine to the right of the range
    kx, ky = RX1 + 0.13, YT + 0.13
    MB().cyl((kx, ky, ZC + 0.011), 0.088, 0.022, segs=40).done('Kitchen_kettle_base', M['black'])
    MB().lathe((kx, ky, ZC), [(0, 0.022), (0.076, 0.022), (0.08, 0.03), (0.077, 0.15), (0.068, 0.21), (0.055, 0.222), (0.03, 0.228), (0, 0.229)], 40).done('Kitchen_kettle_body', M['kettle'])
    MB().sphere((kx, ky, ZC + 0.236), 0.013, (1, 1, 0.7), 2).done('Kitchen_kettle_knob', M['black'])
    tube('Kitchen_kettle_handle', [(kx + 0.06, ky, ZC + 0.205), (kx + 0.105, ky, ZC + 0.20), (kx + 0.125, ky, ZC + 0.17), (kx + 0.125, ky, ZC + 0.09),
                                   (kx + 0.11, ky, ZC + 0.06), (kx + 0.077, ky, ZC + 0.055)], 0.011, M['black'])
    MB().cyl((kx - 0.09, ky, ZC + 0.19), 0.021, 0.05, r2=0.011, rot=(0, math.radians(-55), 0), segs=20).done('Kitchen_kettle_spout', M['kettle'])
    # espresso machine
    ex0, ex1 = X1 - 0.30, X1 - 0.03; ey0, ey1 = YT + 0.02, YT + 0.33; ecx = (ex0 + ex1) / 2
    MB().box(ex0, ex1, ey0, ey1 - 0.04, ZC + 0.01, ZC + 0.37).box(ex0, ex1, ey1 - 0.04, ey1, ZC + 0.20, ZC + 0.37).done('Kitchen_espresso_body', M['steel'], 0.008)
    MB().box(ex0 + 0.03, ex1 - 0.03, ey1 - 0.09, ey1 + 0.01, ZC + 0.01, ZC + 0.035).done('Kitchen_espresso_tray', M['black'], 0.003)
    gt = MB().box(ex0 + 0.035, ex1 - 0.035, ey1 - 0.085, ey1 + 0.005, ZC + 0.035, ZC + 0.038)
    gt.cyl((ecx - 0.02, ey1 + 0.005, ZC + 0.155), 0.034, 0.03, segs=28).cyl((ecx - 0.02, ey1 + 0.005, ZC + 0.130), 0.036, 0.022, segs=28)
    gt.cyl((ex1 - 0.035, ey1 + 0.005, ZC + 0.19), 0.006, 0.12, rot=(0.25, 0, 0), segs=10)
    gt.done('Kitchen_espresso_group', M['steel_dk'])
    MB().cyl((ecx - 0.02, ey1 + 0.07, ZC + 0.128), 0.011, 0.13, 'y', 16).done('Kitchen_espresso_portafilter', M['black'])
    MB().cyl((ecx + 0.06, ey1 + 0.001, ZC + 0.30), 0.026, 0.006, 'y', 28).done('Kitchen_espresso_gauge', M['porcelain'])
    MB().cyl((ecx + 0.06, ey1 + 0.0005, ZC + 0.30), 0.03, 0.006, 'y', 28).done('Kitchen_espresso_gauge_rim', M['steel_dk'])
    cups = MB()
    for dx in (-0.06, 0.0):
        cups.lathe((ecx + dx, (ey0 + ey1) / 2, ZC + 0.37), [(0, 0), (0.022, 0), (0.03, 0.05), (0.027, 0.05), (0.02, 0.006), (0, 0.006)], 24)
    cups.done('Kitchen_espresso_cups', M['porcelain'])

    # --- dish towel folded over the oven handle
    hy, hz, hr = YF + 0.055, 0.745, 0.012 + 0.003
    prof = [(hy - 0.022, 0.52), (hy - 0.021, 0.60), (hy - 0.019, 0.68), (hy - 0.016, hz - 0.004)]
    prof += [(hy + hr * math.cos(math.radians(a)), hz + hr * math.sin(math.radians(a))) for a in range(170, -1, -20)]
    prof += [(hy + hr + 0.002, 0.70), (hy + hr + 0.006, 0.60), (hy + hr + 0.009, 0.50), (hy + hr + 0.011, 0.42)]
    tx0, tx1, nx = RCX - 0.20, RCX + 0.02, 12
    bm = bmesh.new(); grid = []
    for i in range(nx + 1):
        u = i / nx; x = tx0 + (tx1 - tx0) * u; row = []
        for (y, z) in prof:
            sag = max(0.0, hz - z) / 0.33
            row.append(bm.verts.new((x, y + 0.006 * sag * math.sin(u * 2 * math.pi * 1.5 + 0.7) * (1 if y > hy else 0.4), z - 0.008 * sag * (u - 0.5) ** 2)))
        grid.append(row)
    for i in range(nx):
        for j in range(len(prof) - 1):
            bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1])).smooth = True
    me = bpy.data.meshes.new('Kitchen_towel'); bm.to_mesh(me); bm.free()
    to = bpy.data.objects.new('Kitchen_towel', me); to.data.materials.append(M['towel']); COL.objects.link(to)
    so = to.modifiers.new('thick', 'SOLIDIFY'); so.thickness = 0.003; so.offset = 0
