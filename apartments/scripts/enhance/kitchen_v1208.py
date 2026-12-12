"""Verde #1208 kitchen, rebuilt from the KITCHEN / LIVING_ROOM panoramas.

L-shaped run on the west wall (x 1.22-1.83, y 5.70-9.55) with a short south return (y 5.70-6.31) that ends at a tall
wood-panelled integrated fridge. Light horizontal-grain wood veneer base fronts with long slim stainless bar pulls,
flat white handle-less uppers to the 2.34 m dropped ceiling, white quartz worktop, pale grey-green 2x8 glass tile laid
in a straight stack, large undermount sink with a pull-down faucet, a panel-ready dishwasher, a 70 cm stainless electric
range (black glass top, front knobs and oven thermometer, Bertazzoni-like) under a stainless microwave-hood, a linear
LED slot in the dropped ceiling and warm under-cabinet light. A little counter life, and a bowl and two cookbooks on
the Batten island. Positions come from the spec boxes (k_base_w/_s, k_top_*, k_*_upper, k_*_splash, fridge_tall,
range, hood_mw, sink), which are hidden."""
import bpy, bmesh, math, random
from mathutils import Matrix, Vector, Euler
from enhance import util
from enhance import kitchen as k402

COL = None
G = 0.003          # shadow gap between fronts
T = 0.019          # front thickness


# ---------------------------------------------------------------- materials
def veneer(name, axis, c0=(0.39, 0.295, 0.195), c1=(0.58, 0.455, 0.32)):
    """Pale horizontal-grain wood veneer (rift oak / ash look): fine streaks + soft bands, grain along world `axis`.
    A per-vertex attribute 'rnd' (constant per front) shifts pattern and tone per panel."""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; n = nt.nodes; b = n['Principled BSDF']; L = nt.links.new
    tc = n.new('ShaderNodeTexCoord')
    at = n.new('ShaderNodeAttribute'); at.attribute_name = 'rnd'
    off = n.new('ShaderNodeVectorMath'); off.operation = 'MULTIPLY'; off.inputs[1].default_value = (3.7, 5.3, 11.9)
    L(at.outputs['Fac'], off.inputs[0])
    add = n.new('ShaderNodeVectorMath'); add.operation = 'ADD'
    L(tc.outputs['Object'], add.inputs[0]); L(off.outputs['Vector'], add.inputs[1])
    st = {'X': (1, 0, 0), 'Y': (0, 1, 0), 'Z': (0, 0, 1)}[axis]

    def noise(along, across, detail, rough=0.6):
        q = n.new('ShaderNodeMapping'); q.inputs['Scale'].default_value = tuple(along if s else across for s in st)
        L(add.outputs['Vector'], q.inputs['Vector'])
        t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = 1.0; t.inputs['Detail'].default_value = detail
        t.inputs['Roughness'].default_value = rough
        L(q.outputs['Vector'], t.inputs['Vector']); return t.outputs['Fac']
    f1, f2, f3 = noise(1.0, 110.0, 8, 0.68), noise(0.5, 22.0, 3), noise(0.7, 5.0, 2)

    def madd(a, k, c):
        x = n.new('ShaderNodeMath'); x.operation = 'MULTIPLY_ADD'; x.inputs[1].default_value = k
        L(a, x.inputs[0])
        if isinstance(c, float): x.inputs[2].default_value = c
        else: L(c, x.inputs[2])
        return x.outputs[0]
    s = madd(f3, 0.25, madd(f2, 0.33, madd(f1, 0.55, 0.0)))
    r = k402._ramp(n, [(0.42, c0), (0.66, c1)])
    L(s, r.inputs[0])
    val = n.new('ShaderNodeMath'); val.operation = 'MULTIPLY_ADD'; val.inputs[1].default_value = 0.14; val.inputs[2].default_value = 0.92
    L(at.outputs['Fac'], val.inputs[0])
    hsv = n.new('ShaderNodeHueSaturation'); L(val.outputs[0], hsv.inputs['Value']); L(r.outputs['Color'], hsv.inputs['Color'])
    L(hsv.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.46; b.inputs['Specular IOR Level'].default_value = 0.45
    bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.06; bp.inputs['Distance'].default_value = 0.0005
    L(f1, bp.inputs['Height']); L(bp.outputs['Normal'], b.inputs['Normal'])
    m.diffuse_color = (*c1, 1)
    return m


def mat_tile():
    """Pale grey-green glossy 2x8 in glass-look tile, straight stack, light grey grout. Brick texture on (x+y, z):
    one material serves both walls (x is constant on the west wall, y on the south wall)."""
    m = bpy.data.materials.get('k1208_tile')
    if m: return m
    m = bpy.data.materials.new('k1208_tile'); m.use_nodes = True
    nt = m.node_tree; n = nt.nodes; b = n['Principled BSDF']; L = nt.links.new
    tc = n.new('ShaderNodeTexCoord'); sep = n.new('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sep.inputs[0])
    u = n.new('ShaderNodeMath'); u.operation = 'ADD'; L(sep.outputs['X'], u.inputs[0]); L(sep.outputs['Y'], u.inputs[1])
    v = n.new('ShaderNodeMath'); v.operation = 'SUBTRACT'; L(sep.outputs['Z'], v.inputs[0]); v.inputs[1].default_value = 0.9165
    com = n.new('ShaderNodeCombineXYZ'); L(u.outputs[0], com.inputs['X']); L(v.outputs[0], com.inputs['Y'])
    br = n.new('ShaderNodeTexBrick'); br.offset = 0.0; br.offset_frequency = 1; br.squash = 1.0; br.squash_frequency = 1
    br.inputs['Scale'].default_value = 1.0; br.inputs['Brick Width'].default_value = 0.2
    br.inputs['Row Height'].default_value = 0.0505; br.inputs['Mortar Size'].default_value = 0.0032
    br.inputs['Mortar Smooth'].default_value = 0.25; br.inputs['Bias'].default_value = 0.0
    br.inputs['Color1'].default_value = (0.52, 0.575, 0.51, 1); br.inputs['Color2'].default_value = (0.585, 0.625, 0.56, 1)
    br.inputs['Mortar'].default_value = (0.36, 0.36, 0.34, 1)
    L(com.outputs[0], br.inputs['Vector'])
    nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 30; nz.inputs['Detail'].default_value = 2
    L(tc.outputs['Object'], nz.inputs['Vector'])
    mix = n.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 0.08
    L(br.outputs['Color'], mix.inputs['A']); L(nz.outputs['Color'], mix.inputs['B'])
    L(mix.outputs['Result'], b.inputs['Base Color'])
    rr = k402._ramp(n, [(0.0, (0.07,) * 3), (1.0, (0.75,) * 3)])
    L(br.outputs['Fac'], rr.inputs[0]); L(rr.outputs['Color'], b.inputs['Roughness'])
    bp = n.new('ShaderNodeBump'); bp.invert = True; bp.inputs['Strength'].default_value = 0.5; bp.inputs['Distance'].default_value = 0.0015
    L(br.outputs['Fac'], bp.inputs['Height']); L(bp.outputs['Normal'], b.inputs['Normal'])
    m.diffuse_color = (0.63, 0.67, 0.63, 1)
    return m


def materials():
    M = k402.materials()
    km = k402.kmat
    M['wood_y'] = veneer('k1208_wood_y', 'Y')      # faces with normal along x: grain runs along y
    M['wood_x'] = veneer('k1208_wood_x', 'X')
    M['white'] = km('k1208_white', (0.80, 0.79, 0.76), 0.38)
    M['tile'] = mat_tile()
    M['chrome'] = km('k1208_chrome', (0.92, 0.92, 0.92), 0.06, 1.0)
    M['pull'] = M['steel']
    M['led'] = km('k1208_led', (1, 0.9, 0.75), 0.5, emit=((1.0, 0.80, 0.56), 16.0))
    M['ledsoft'] = km('k1208_led_soft', (1, 0.9, 0.75), 0.5, emit=((1.0, 0.82, 0.60), 6.0))
    M['ring'] = km('k1208_cooktop_print', (0.42, 0.42, 0.42), 0.35)
    M['dial'] = km('k1208_dial', (0.90, 0.89, 0.86), 0.2)
    M['plate'] = km('k1208_outlet', (0.88, 0.88, 0.86), 0.3)
    M['glaze'] = km('k1208_glaze', (0.80, 0.77, 0.70), 0.3, coat=0.4)
    M['glaze_in'] = km('k1208_glaze_sage', (0.44, 0.50, 0.42), 0.22, coat=0.5)
    M['bookA'] = km('k1208_book_rust', (0.50, 0.20, 0.10), 0.7)
    M['bookB'] = km('k1208_book_cream', (0.80, 0.76, 0.66), 0.7)
    M['pages'] = km('k1208_pages', (0.85, 0.83, 0.77), 0.9)
    M['leaf'] = km('k1208_pothos', (0.09, 0.26, 0.06), 0.4)
    M['pot'] = km('k1208_pot', (0.86, 0.85, 0.82), 0.35)
    M['sink'] = km('k1208_sink_steel', (0.56, 0.555, 0.55), 0.28, 1.0, aniso=0.3)
    M['board'] = veneer('k1208_board', 'Z', (0.36, 0.22, 0.11), (0.55, 0.37, 0.20))
    M['board2'] = veneer('k1208_board2', 'Z', (0.20, 0.12, 0.07), (0.33, 0.21, 0.12))
    return M


# ---------------------------------------------------------------- geometry helpers
class MB(k402.MB):
    """k402.MB plus a per-vertex 'rnd' attribute (one value per box) for per-panel grain/tone variation."""
    def __init__(s):
        super().__init__(); s.rl = s.bm.verts.layers.float.new('rnd')

    def rbox(s, x0, x1, y0, y1, z0, z1, r=0.0):
        m = Matrix.Translation(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)) @ Matrix.Diagonal((x1 - x0, y1 - y0, z1 - z0, 1))
        for v in bmesh.ops.create_cube(s.bm, size=1, matrix=m)['verts']: v[s.rl] = r
        return s

    def ring(s, c, r0, r1, segs=48):
        """Flat annulus facing up."""
        a = [s.bm.verts.new((c[0] + r0 * math.cos(2 * math.pi * k / segs), c[1] + r0 * math.sin(2 * math.pi * k / segs), c[2])) for k in range(segs)]
        b = [s.bm.verts.new((c[0] + r1 * math.cos(2 * math.pi * k / segs), c[1] + r1 * math.sin(2 * math.pi * k / segs), c[2])) for k in range(segs)]
        for k in range(segs): s.bm.faces.new((a[k], b[k], b[(k + 1) % segs], a[(k + 1) % segs]))
        return s


def area_light(name, loc, sx, sy, w, col=(1.0, 0.82, 0.60)):
    ld = bpy.data.lights.new(name, 'AREA'); ld.shape = 'RECTANGLE'; ld.size = sx; ld.size_y = sy
    ld.energy = w; ld.color = col
    o = bpy.data.objects.new(name, ld); o.location = loc; COL.objects.link(o); return o


class Face:
    """A cabinet front plane: 'W' = west run (faces +x at x=base, runs along y), 'S' = south run (faces +y at y=base)."""
    def __init__(s, plane, base): s.p, s.b = plane, base

    def front(s, mb, t0, t1, z0, z1, rnd, th=T):
        if s.p == 'W': mb.rbox(s.b - th, s.b, t0, t1, z0, z1, rnd)
        else: mb.rbox(t0, t1, s.b - th, s.b, z0, z1, rnd)

    def pull(s, mb, t, z, L, vertical=False, r=0.0058, off=0.032):
        """Slim round stainless bar on two standoffs."""
        if s.p == 'W':
            x = s.b + off
            if vertical:
                mb.cyl((x, t, z), r, L, 'z', 14)
                for sz in (-1, 1): mb.cyl((s.b + off / 2, t, z + sz * (L / 2 - 0.02)), 0.0045, off, 'x', 10)
            else:
                mb.cyl((x, t, z), r, L, 'y', 14)
                for st in (-1, 1): mb.cyl((s.b + off / 2, t + st * (L / 2 - 0.02), z), 0.0045, off, 'x', 10)
        else:
            y = s.b + off
            if vertical:
                mb.cyl((t, y, z), r, L, 'z', 14)
                for sz in (-1, 1): mb.cyl((t, s.b + off / 2, z + sz * (L / 2 - 0.02)), 0.0045, off, 'y', 10)
            else:
                mb.cyl((t, y, z), r, L, 'x', 14)
                for st in (-1, 1): mb.cyl((t + st * (L / 2 - 0.02), s.b + off / 2, z), 0.0045, off, 'y', 10)


def plen(w): return max(0.20, min(0.30, round(0.45 * w, 2)))


# ---------------------------------------------------------------- the build
def apply(ctx):
    global COL
    COL = util.coll('Kitchen'); k402.COL = COL
    M = materials()
    B = {b['name']: b for b in ctx['spec']['boxes']}
    rnd = random.Random(1208)

    def ext(nm):
        b = B[nm]; z = b.get('z', 0)
        return b['x'] - b['w'] / 2, b['x'] + b['w'] / 2, b['y'] - b['d'] / 2, b['y'] + b['d'] / 2, z, z + b['h']

    WX0, XF, Y0, YN, _, ZB = ext('k_base_w')        # 1.22-1.8265, y 5.70-9.551, carcass top 0.88
    _, SX1, _, YF, _, _ = ext('k_base_s')           # south return to x 2.6925, front y 6.3085
    _, TXF, _, _, ZT, ZC = ext('k_top_w')           # counter 0.88-0.915, front edge x 1.846
    _, _, _, TYF, _, _ = ext('k_top_s')             # south counter front edge y 6.327
    UX0, UXF, _, UY1, UZ0, UZ1 = ext('k_w_upper')   # west uppers x 1.2195-1.5505, y -8.3645, z 1.45-2.34
    _, _, _, UYF, _, _ = ext('k_s_upper')           # south uppers front y 6.0275
    _, _, _, NY1, _, _ = ext('k_n_upper')
    _, _, _, _, RZ0, _ = ext('k_rz_upper')          # short upper over the microwave from z 1.87
    FX0, FX1, _, _, _, FZ1 = ext('fridge_tall')     # 2.6925-3.4495
    RX0, RXF, RY0, RY1, _, RZ1 = ext('range')       # front x 1.85, y 8.3645-9.0655, top 0.92
    HX0, HXF, _, _, HZ0, HZ1 = ext('hood_mw')       # x 1.2195-1.6065, z 1.45-1.85
    SCY = B['sink']['y']
    ZU1 = UZ1 - 0.002                               # uppers stop 2 mm under the dropped ceiling (2.34)
    NY1 = min(NY1, 9.48)                            # the dropped ceiling ends at y 9.48: end the uppers flush with it
    XW = 1.217; YW = 5.702                          # wall planes behind the run
    util.hide('k_base_w', 'k_toe_w', 'k_top_w', 'k_base_s', 'k_toe_s', 'k_top_s', 'k_n_upper', 'k_rz_upper', 'k_w_upper',
              'k_s_upper', 'k_w_splash', 'k_s_splash', 'fridge_tall', 'range', 'hood_mw', 'sink')

    wy, wx, white, pulls, dark, steel = MB(), MB(), MB(), MB(), MB(), MB()
    FW, FS = Face('W', XF), Face('S', YF)
    FZ0, FZT = 0.102, ZB - 0.003                    # base fronts 0.102-0.877

    def r(): return rnd.random()

    def drawer_door(F, mb, a, b):
        m = (a + b) / 2; L = plen(b - a)
        F.front(mb, a + G / 2, b - G / 2, 0.677, FZT, r()); F.pull(pulls, m, (0.677 + FZT) / 2, L)
        F.front(mb, a + G / 2, b - G / 2, FZ0, 0.673, r()); F.pull(pulls, m, 0.673 - 0.06, L)

    def door(F, mb, a, b):
        F.front(mb, a + G / 2, b - G / 2, FZ0, FZT, r()); F.pull(pulls, (a + b) / 2, FZT - 0.06, plen(b - a))

    # ---------------- base run, west wall (fronts face +x at XF)
    S_C1 = (YF, 6.779); S_SINK = (6.779, 7.679); S_DW = (7.679, 8.289); S_FILL = (8.289, RY0 - 0.002)
    S_N = (RY1 + 0.002, YN - T)
    drawer_door(FW, wy, YF + 0.002, S_C1[1])
    m = sum(S_SINK) / 2; door(FW, wy, S_SINK[0], m); door(FW, wy, m, S_SINK[1])
    FW.front(wy, S_DW[0] + G / 2, S_DW[1] - G / 2, FZ0, FZT, r())                      # panel-ready dishwasher
    FW.pull(pulls, sum(S_DW) / 2, FZT - 0.06, 0.30)
    FW.front(wy, S_FILL[0] + G / 2, S_FILL[1], FZ0, FZT, r())                           # filler beside the range
    drawer_door(FW, wy, S_N[0], S_N[1])
    wx.rbox(WX0, XF, YN - T, YN, 0.0, ZB, r())                                          # north end panel
    # carcass seen through the gaps (low over the sink so the basin can hang in)
    dark.box(WX0, XF - T - 0.0005, Y0, S_SINK[0], 0.10, ZB).box(WX0, XF - T - 0.0005, S_SINK[1], RY0, 0.10, ZB)
    dark.box(WX0, XF - T - 0.0005, S_SINK[0], S_SINK[1], 0.10, 0.66)
    dark.box(WX0, XF - T - 0.0005, RY1, YN - T, 0.10, ZB)
    dark.box(WX0, XF - 0.065, Y0, RY0, 0.0, 0.10).box(WX0, XF - 0.065, RY1, YN - T, 0.0, 0.10)     # toe kicks
    # ---------------- south return (fronts face +y at YF)
    FS.front(wx, XF + 0.002, 2.042 - G / 2, FZ0, FZT, r())                              # blind-corner panel
    a, b = 2.042, SX1; m = (a + b) / 2
    for z0, z1, pz in ((FZ0, 0.383, 0.383 - 0.08), (0.387, 0.671, 0.671 - 0.08), (0.675, FZT, (0.675 + FZT) / 2)):
        FS.front(wx, a + G / 2, b - G / 2, z0, z1, r()); FS.pull(pulls, m, pz, plen(b - a))
    dark.box(XF - T, SX1, Y0, YF - T - 0.0005, 0.10, ZB).box(XF - 0.065, SX1, Y0, YF - 0.065, 0.0, 0.10)

    # ---------------- worktop (white quartz) with the undermount sink cut-out
    BWX, BDY, BR = 0.43, 0.70, 0.022
    SCX = TXF - 0.085 - BWX / 2                     # basin front edge 8.5 cm behind the counter edge
    cut = k402.MB().prism(k402.rrect(SCX, SCY, BWX, BDY, BR, 5), ZT - 0.02, ZC + 0.02).done('Kitchen_sink_cutter', M['gap'])
    pts = [(WX0, Y0), (SX1, Y0), (SX1, TYF), (TXF, TYF), (TXF, RY0 - 0.002), (WX0, RY0 - 0.002)]
    ctr = k402.MB().prism(pts, ZT, ZC).done('Kitchen_counter_L', M['quartz'])
    bo = ctr.modifiers.new('sink', 'BOOLEAN'); bo.object = cut; bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'
    with bpy.context.temp_override(object=ctr, active_object=ctr, selected_objects=[ctr]):
        bpy.ops.object.modifier_apply(modifier='sink')
    bpy.data.objects.remove(cut)
    bv = ctr.modifiers.new('bevel', 'BEVEL'); bv.width = 0.002; bv.segments = 2; bv.limit_method = 'ANGLE'
    k402.MB().box(WX0, TXF, RY1 + 0.002, YN + 0.01, ZT, ZC).done('Kitchen_counter_N', M['quartz'], 0.002)
    # basin: flange under the counter, near-vertical walls, flat floor dished to a centre drain
    bm = bmesh.new(); zt = ZT - 0.001; zb = zt - 0.22
    rings = [(k402.rrect(SCX, SCY, BWX + 0.04, BDY + 0.04, BR + 0.02), zt), (k402.rrect(SCX, SCY, BWX + 0.004, BDY + 0.004, BR), zt),
             (k402.rrect(SCX, SCY, BWX - 0.002, BDY - 0.002, BR), zb + 0.02), (k402.rrect(SCX, SCY, BWX - 0.03, BDY - 0.03, BR), zb)]
    vr = [[bm.verts.new((x, y, z)) for x, y in p] for p, z in rings]
    nn = len(vr[0])
    for A, Bv in zip(vr, vr[1:]):
        for k in range(nn): bm.faces.new((A[k], A[(k + 1) % nn], Bv[(k + 1) % nn], Bv[k])).smooth = True
    cv = bm.verts.new((SCX, SCY + 0.12, zb - 0.006))
    for k in range(nn): bm.faces.new((vr[-1][k], vr[-1][(k + 1) % nn], cv))
    me = bpy.data.meshes.new('Kitchen_sink_basin'); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new('Kitchen_sink_basin', me); ob.data.materials.append(M['sink']); COL.objects.link(ob)
    MB().cyl((SCX, SCY + 0.12, zb - 0.004), 0.045, 0.006, segs=32).done('Kitchen_sink_drain', M['steel_dk'])
    MB().cyl((SCX, SCY + 0.12, zb - 0.0005), 0.032, 0.004, segs=32).done('Kitchen_sink_drain_hole', M['gap'])

    # ---------------- backsplash: straight-stack tile, counter to uppers (and behind the range to the microwave)
    XT, YT = XW + 0.011, YW + 0.011                 # tile faces 1.228 / 5.713
    MB().box(XW, XT, Y0, YN, ZC, UZ0).box(XT, SX1, YW, YT, ZC, UZ0).done('Kitchen_backsplash', M['tile'])
    outlets(M, XT, YT, [('W', 6.56, 1), ('W', 7.90, 2), ('W', 9.31, 1), ('S', 1.78, 1), ('S', 2.46, 1)])

    # ---------------- upper cabinets: flat white, handle-less, up to the dropped ceiling
    UW, US = Face('W', UXF), Face('S', UYF)
    BT = 0.016                                       # bottom panel
    white.box(UX0, UXF - T, Y0, UY1, UZ0, UZ0 + BT).box(UXF - T, SX1, Y0, UYF - T, UZ0, UZ0 + BT)
    dark.box(UX0, UXF - T - 0.0005, Y0, UY1, UZ0 + BT, ZU1).box(UXF - T, SX1, Y0, UYF - T - 0.0005, UZ0 + BT, ZU1)
    UW.front(white, UYF, UYF + 0.05, UZ0, ZU1, 0)                                   # corner filler, west side
    nd = 5; dw = (UY1 - 0.002 - (UYF + 0.05)) / nd
    for k in range(nd):
        a = UYF + 0.05 + k * dw; UW.front(white, a + G / 2, a + dw - G / 2, UZ0, ZU1, 0)
    US.front(white, UXF, UXF + 0.08, UZ0, ZU1, 0)                                   # corner filler, south side
    nd = 3; dw = (SX1 - 0.002 - (UXF + 0.08)) / nd
    for k in range(nd):
        a = UXF + 0.08 + k * dw; US.front(white, a + G / 2, a + dw - G / 2, UZ0, ZU1, 0)
    # over the microwave
    white.box(UX0, UXF - T, RY0, RY1, RZ0, RZ0 + BT); dark.box(UX0, UXF - T - 0.0005, RY0, RY1, RZ0 + BT, ZU1)
    UW.front(white, RY0 + G / 2, RY1 - G / 2, RZ0, ZU1, 0)
    # north of the range, ending flush with the soffit edge
    white.box(UX0, UXF - T, RY1, NY1 - T, UZ0, UZ0 + BT); dark.box(UX0, UXF - T - 0.0005, RY1, NY1 - T, UZ0 + BT, ZU1)
    UW.front(white, RY1 + G / 2, NY1 - T - G / 2, UZ0, ZU1, 0)
    white.box(UX0, UXF, NY1 - T, NY1, UZ0, ZU1)                                     # end panel

    # ---------------- light: LED slot in the dropped ceiling + warm under-cabinet strips
    led, soft = MB(), MB()
    CW = 0.22                                        # slot set out from the upper fronts
    cx, cy = UXF + CW, UYF + CW
    led.box(cx - 0.012, cx + 0.012, cy + 0.05, 9.40, UZ1 - 0.003, UZ1 - 0.0005)     # west run
    led.box(cx + 0.06, FX0 - 0.06, cy - 0.012, cy + 0.012, UZ1 - 0.003, UZ1 - 0.0005)  # south run (gap at the corner)
    area_light('Kitchen_cove_W', (cx, (cy + 0.05 + 9.40) / 2, UZ1 - 0.006), 0.03, 9.40 - cy - 0.05, 90.0)
    area_light('Kitchen_cove_S', ((cx + FX0) / 2, cy, UZ1 - 0.006), FX0 - cx - 0.12, 0.03, 22.0)
    for nm, (x0, x1, y0, y1) in (('W', (UXF - 0.075, UXF - 0.06, UYF + 0.05, UY1 - 0.03)), ('S', (UXF + 0.05, SX1 - 0.03, UYF - 0.075, UYF - 0.06)),
                                ('N', (UXF - 0.075, UXF - 0.06, RY1 + 0.03, NY1 - 0.04))):
        soft.box(x0, x1, y0, y1, UZ0 - 0.004, UZ0)
        sx, sy = max(x1 - x0, 0.03), max(y1 - y0, 0.03)
        area_light(f'Kitchen_undercab_{nm}', ((x0 + x1) / 2 + (0.03 if nm != 'S' else 0), (y0 + y1) / 2 + (0.03 if nm == 'S' else 0), UZ0 - 0.006),
                   sx, sy, 22.0 * max(sx, sy))
    # surface-mounted linear LED bar on two small plates, mid-kitchen, parallel to the west run (both panos show it)
    bx, by0, by1 = 2.90, 6.85, 8.05
    bar = MB().box(bx - 0.018, bx + 0.018, by0, by1, UZ1 - 0.052, UZ1 - 0.022)
    for yb in (by0 + 0.30, by1 - 0.30): bar.box(bx - 0.04, bx + 0.04, yb - 0.06, yb + 0.06, UZ1 - 0.008, UZ1).box(bx - 0.006, bx + 0.006, yb - 0.006, yb + 0.006, UZ1 - 0.024, UZ1 - 0.008)
    bar.done('Kitchen_ceiling_bar', M['white'], 0.002)
    led.box(bx - 0.014, bx + 0.014, by0 + 0.004, by1 - 0.004, UZ1 - 0.0535, UZ1 - 0.0515)
    area_light('Kitchen_ceiling_bar_L', (bx, (by0 + by1) / 2, UZ1 - 0.056), 0.03, by1 - by0, 45.0)
    led.done('Kitchen_cove_led', M['led']); soft.done('Kitchen_undercab_led', M['led'])

    # ---------------- tall integrated fridge in a wood housing
    FYF = YF + 0.010                                 # housing doors stand 1 cm proud of the base fronts
    wy.rbox(FX0, FX0 + 0.018, Y0, FYF - T - 0.0005, 0.0, FZ1, r())                   # side panels (grain along y)
    wy.rbox(FX1 - 0.018, FX1, Y0, FYF - T - 0.0005, 0.0, FZ1, r())
    dark.box(FX0 + 0.018, FX1 - 0.018, Y0, FYF - T - 0.0005, 0.10, FZ1)
    dark.box(FX0 + 0.018, FX1 - 0.018, Y0, FYF - 0.06, 0.0, 0.10)
    FF = Face('S', FYF); f0, f1 = FX0 + 0.002, FX1 - 0.002; fm = (f0 + f1) / 2
    FF.front(wx, f0, f1, 0.102, 0.806, r()); FF.pull(pulls, fm, 0.806 - 0.065, 0.34)  # freezer drawer
    FF.front(wx, f0, f1, 0.810, 2.118, r()); FF.pull(pulls, f0 + 0.058, 1.10, 0.34, vertical=True)   # fridge door
    FF.front(wx, f0, fm - G / 2, 2.122, ZU1, r()); FF.front(wx, fm + G / 2, f1, 2.122, ZU1, r())      # two push-open top doors

    range_(M, RXF, RY0, RY1, RZ1, XT)
    microwave(M, HX0, HXF, RY0, RY1, HZ0, HZ1)

    wy.done('Kitchen_wood_fronts_W', M['wood_y'], 0.0015)
    wx.done('Kitchen_wood_fronts_S', M['wood_x'], 0.0015)
    white.done('Kitchen_upper_fronts', M['white'], 0.0015)
    pulls.done('Kitchen_pulls', M['pull'])
    dark.done('Kitchen_carcass', M['gap'])

    faucet(M, XT, SCX, SCY, ZC)
    counter_life(M, XT, YT, ZC, XF, SX1, RY0, rnd)
    island_styling(M)


# ---------------------------------------------------------------- pieces
def outlets(M, XT, YT, where):
    pl, rc = MB(), MB()
    for side, t, gang in where:
        w = 0.07 if gang == 1 else 0.115; z = 1.12
        if side == 'W':
            pl.box(XT, XT + 0.006, t - w / 2, t + w / 2, z - 0.058, z + 0.058)
            for g in range(gang):
                c = t + (g - (gang - 1) / 2) * 0.046
                rc.box(XT + 0.006, XT + 0.009, c - 0.017, c + 0.017, z - 0.034, z + 0.034)
        else:
            pl.box(t - w / 2, t + w / 2, YT, YT + 0.006, z - 0.058, z + 0.058)
            for g in range(gang):
                c = t + (g - (gang - 1) / 2) * 0.046
                rc.box(c - 0.017, c + 0.017, YT + 0.006, YT + 0.009, z - 0.034, z + 0.034)
    pl.done('Kitchen_outlet_plates', M['plate'], 0.0015); rc.done('Kitchen_outlet_faces', M['dial'], 0.001)


def range_(M, XF, Y0, Y1, ZTOP, XT):
    """70 cm freestanding electric range, front facing +x at XF: stainless body, black glass top in a steel frame,
    low back guard with vents, 2 knobs - thermometer - 4 knobs, full-width tubular oven handle on square brackets."""
    W = Y1 - Y0; D = XF - XT - 0.004
    def bx(mb, a0, a1, d0, d1, z0, z1): mb.box(XF - d1, XF - d0, Y0 + a0, Y0 + a1, z0, z1); return mb
    st, blk, dk, gl = MB(), MB(), MB(), MB()
    bx(st, 0.003, W - 0.003, 0.02, D, 0.09, 0.895)                     # carcass
    bx(st, 0.003, W - 0.003, -0.004, 0.02, 0.765, 0.895)               # control panel
    bx(st, 0.006, W - 0.006, -0.024, -0.004, 0.115, 0.758)             # oven door
    bx(st, 0.006, W - 0.006, -0.004, 0.02, 0.025, 0.11)                # kick panel
    bx(blk, 0.03, W - 0.03, 0.03, D - 0.05, 0.0, 0.03)                 # recessed plinth
    bx(st, -0.001, W + 0.001, -0.006, D, 0.895, 0.912)                 # cooktop frame
    bx(st, 0.0, W, D - 0.05, D, 0.905, 0.937)                          # back guard
    st.done('Kitchen_range_body', M['steel'], 0.002)
    blk.done('Kitchen_range_plinth', M['black'])
    bx(gl, 0.022, W - 0.022, 0.014, D - 0.062, 0.908, ZTOP - 0.002)     # black ceramic glass
    bx(gl, 0.055, W - 0.055, -0.0255, -0.024, 0.20, 0.60)               # oven window
    gl.done('Kitchen_range_glass', M['glass_dk'], 0.0015)
    for a0 in (0.06, W - 0.06 - 0.17):                                 # vent slots in the back guard
        for k in range(9): bx(dk, a0 + k * 0.019, a0 + k * 0.019 + 0.011, D - 0.0505, D - 0.049, 0.917, 0.926)
    for k in range(2): bx(dk, 0.065, W - 0.065, -0.0262, -0.0255, 0.33 + 0.12 * k, 0.333 + 0.12 * k)   # rack lines behind the glass
    dk.done('Kitchen_range_slots', M['gap'])
    pr = MB(); zr = ZTOP - 0.0015
    for a, d, rr in ((0.19, 0.17, 0.090), (0.19, 0.43, 0.078), (0.51, 0.18, 0.074), (0.51, 0.42, 0.098)):
        pr.ring((XF - d, Y0 + a, zr), rr - 0.0025, rr, 48)
        pr.ring((XF - d, Y0 + a, zr), rr * 0.62 - 0.002, rr * 0.62, 40)
    pr.done('Kitchen_range_zones', M['ring'])
    kn, hd = MB(), MB(); zk = 0.832
    for a in (0.075, 0.16, 0.415, 0.49, 0.565, 0.64):
        y = Y0 + a
        kn.cyl((XF + 0.004 + 0.0015, y, zk), 0.027, 0.003, 'x', 28)                 # bezel
        kn.cyl((XF + 0.004 + 0.016, y, zk), 0.021, 0.028, 'x', 28)                  # skirt
        kn.box(XF + 0.03, XF + 0.043, y - 0.0045, y + 0.0045, zk - 0.017, zk + 0.017)  # grip bar
    kn.done('Kitchen_range_knobs', M['steel'], 0.002)
    yg = Y0 + 0.29
    MB().cyl((XF + 0.008, yg, zk + 0.004), 0.037, 0.008, 'x', 40).done('Kitchen_range_gauge_bezel', M['steel'])
    MB().cyl((XF + 0.0125, yg, zk + 0.004), 0.031, 0.002, 'x', 40).done('Kitchen_range_gauge_dial', M['dial'])
    MB().box(XF + 0.0135, XF + 0.0145, yg - 0.001, yg + 0.022, zk + 0.004 - 0.001, zk + 0.004 + 0.001).done('Kitchen_range_gauge_needle', M['black'])
    hd.cyl((XF + 0.068, (Y0 + Y1) / 2, 0.712), 0.0125, W - 0.10, 'y', 24)          # oven handle
    for a in (0.06, W - 0.06):
        hd.box(XF + 0.024, XF + 0.08, Y0 + a - 0.012, Y0 + a + 0.012, 0.698, 0.726)
    hd.done('Kitchen_range_handle', M['steel'], 0.003)


def microwave(M, X0, XF, Y0, Y1, Z0, Z1):
    """Over-the-range microwave-hood: dark body, stainless top band with badge, full-width black glass door,
    vent grille and two lamps underneath (plus a soft spot on the cooktop)."""
    MB().box(X0, XF - 0.016, Y0 + 0.002, Y1 - 0.002, Z0 + 0.002, Z1).done('Kitchen_mw_body', M['black'], 0.002)
    MB().box(XF - 0.016, XF, Y0 + 0.002, Y1 - 0.002, Z1 - 0.088, Z1).done('Kitchen_mw_band', M['steel'], 0.002)
    MB().box(XF - 0.016, XF, Y0 + 0.003, Y1 - 0.003, Z0 + 0.002, Z1 - 0.090).done('Kitchen_mw_door', M['glass_dk'], 0.002)
    MB().cyl((XF + 0.0005, (Y0 + Y1) / 2 + 0.06, Z1 - 0.045), 0.012, 0.001, 'x', 24).done('Kitchen_mw_badge', M['steel_dk'])
    g = MB()
    for k in range(10): g.box(XF - 0.10, XF - 0.03, Y0 + 0.12 + k * 0.045, Y0 + 0.14 + k * 0.045, Z0 + 0.0005, Z0 + 0.002)
    g.done('Kitchen_mw_grille', M['gap'])
    lm = MB()
    for y in (Y0 + 0.13, Y1 - 0.13): lm.cyl((X0 + 0.20, y, Z0 + 0.001), 0.022, 0.002, segs=20)
    lm.done('Kitchen_mw_lamps', M['ledsoft'])
    ld = bpy.data.lights.new('Kitchen_mw_spot', 'SPOT'); ld.energy = 9; ld.spot_size = math.radians(120)
    ld.spot_blend = 0.9; ld.shadow_soft_size = 0.05; ld.color = (1.0, 0.84, 0.64)
    so = bpy.data.objects.new('Kitchen_mw_spot', ld); so.location = (X0 + 0.20, (Y0 + Y1) / 2, Z0 - 0.01); COL.objects.link(so)


def faucet(M, XT, SCX, SCY, ZC):
    """Tall chrome pull-down faucet behind the sink (spout reaching +x), side lever, soap pump, air-switch button."""
    fx, fy = XT + 0.05, SCY + 0.07
    f = MB()
    f.cyl((fx, fy, ZC + 0.006), 0.030, 0.012, segs=32).cyl((fx, fy, ZC + 0.11), 0.020, 0.20, segs=32)
    f.cyl((fx, fy + 0.034, ZC + 0.135), 0.0075, 0.04, 'y', 16)                       # lever hub
    f.cyl((fx, fy + 0.05, ZC + 0.175), 0.005, 0.08, segs=12)                         # lever, standing up
    R = 0.105; zt = ZC + 0.33; hx = fx + 2 * R
    f.cyl((hx, fy, zt - 0.135), 0.0165, 0.11, segs=24)                               # spray head
    f.cyl((hx, fy, zt - 0.191), 0.0135, 0.003, segs=24)
    f.done('Kitchen_faucet_body', M['chrome'])
    neck = [(fx, fy, ZC + 0.20), (fx, fy, zt)] + k402.arc((fx + R, zt), R, 180, 0, 20, plane='xz', x=fy)[1:] + [(hx, fy, zt - 0.08)]
    k402.tube('Kitchen_faucet_neck', neck, 0.0128, M['chrome'])
    s = MB(); sy = fy + 0.20
    s.cyl((fx, sy, ZC + 0.006), 0.019, 0.012, segs=24).cyl((fx, sy, ZC + 0.04), 0.013, 0.06, segs=24).cyl((fx, sy, ZC + 0.073), 0.017, 0.008, segs=24)
    s.done('Kitchen_soap_pump', M['chrome'])
    k402.tube('Kitchen_soap_nozzle', [(fx, sy, ZC + 0.078), (fx + 0.02, sy, ZC + 0.083), (fx + 0.045, sy, ZC + 0.079), (fx + 0.055, sy, ZC + 0.07)], 0.0045, M['chrome'])
    MB().cyl((fx + 0.02, fy - 0.20, ZC + 0.006), 0.017, 0.012, segs=24).done('Kitchen_air_switch', M['chrome'], 0.003)


def counter_life(M, XT, YT, ZC, XF, SX1, RY0, rnd):
    # --- espresso machine on the south return, facing the kitchen (+y)
    ex0, ex1 = SX1 - 0.40, SX1 - 0.13; ey0, ey1 = YT + 0.02, YT + 0.33; ecx = (ex0 + ex1) / 2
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

    # --- small pothos in a white pot in the deep corner
    px, py = XT + 0.17, YT + 0.17
    MB().lathe((px, py, ZC), [(0, 0), (0.058, 0), (0.066, 0.012), (0.072, 0.12), (0.077, 0.124), (0.077, 0.132), (0.07, 0.132),
                              (0.066, 0.124), (0, 0.118)], 32).done('Kitchen_plant_pot', M['pot'])
    MB().cyl((px, py, ZC + 0.121), 0.066, 0.004, segs=24).done('Kitchen_plant_soil', M['soil'])
    lv, stm = MB(), MB()
    for k in range(34):
        a = rnd.uniform(0, 2 * math.pi); rr = rnd.uniform(0.0, 0.11); z = ZC + 0.13 + rnd.uniform(0.02, 0.17) - 0.5 * max(0, rr - 0.07)
        if k > 26:                                    # a few trailing over the rim toward the room
            a = rnd.uniform(0.0, 1.4); rr = rnd.uniform(0.09, 0.15); z = ZC + rnd.uniform(0.05, 0.12)
        c = (px + rr * math.cos(a), py + rr * math.sin(a), z)
        lv.sphere(c, rnd.uniform(0.026, 0.036), (1.0, 0.62, 0.14), 1, (rnd.uniform(-0.7, 0.7), rnd.uniform(-0.5, 0.5), a + rnd.uniform(-0.6, 0.6)))
        mid = ((px + c[0]) / 2, (py + c[1]) / 2, (ZC + 0.125 + c[2]) / 2); d = Vector(c) - Vector((px, py, ZC + 0.125))
        if d.length > 0.02:
            stm.cyl(mid, 0.0018, d.length, rot=Vector((0, 0, 1)).rotation_difference(d).to_euler(), segs=5)
    lv.done('Kitchen_plant_leaves', M['leaf']); stm.done('Kitchen_plant_stems', M['stem'])

    # --- fruit bowl between the corner and the sink
    fx, fy = XF - 0.29, 6.56
    MB().lathe((fx, fy, ZC), [(0, 0), (0.05, 0), (0.058, 0.008), (0.10, 0.032), (0.135, 0.068), (0.13, 0.072),
                              (0.095, 0.04), (0.05, 0.016), (0, 0.013)], 40).done('Kitchen_fruit_bowl', M['stoneware'])
    fr = [(0.0, 0.0, 0.040, 'orange', (1, 1, 0.95)), (0.055, 0.035, 0.038, 'lemon', (1.3, 1, 1)), (-0.055, 0.03, 0.036, 'apple', (1, 1, 0.9)),
          (-0.03, -0.06, 0.033, 'lemon', (1.3, 1, 1)), (0.05, -0.05, 0.034, 'apple_g', (1, 1, 0.9)), (0.01, 0.01, 0.036, 'orange', (1, 1, 0.95))]
    for i, (dx, dy, rr, mat, sc) in enumerate(fr):
        dist = math.hypot(dx, dy); z = ZC + 0.013 + rr * sc[2] + 0.55 * dist * dist / 0.02 * 0.06
        if i == 5: z = ZC + 0.013 + 0.075 + rr
        MB().sphere((fx + dx, fy + dy, z), rr, sc, 3, (0, 0, rnd.uniform(0, 3))).done(f'Kitchen_fruit{i}', M[mat])
        if mat in ('apple', 'apple_g'):
            MB().cyl((fx + dx, fy + dy, z + rr * sc[2] + 0.004), 0.002, 0.014, segs=6, rot=(0.3, 0.2, 0)).done(f'Kitchen_fruit_stem{i}', M['stem'])

    # --- cutting boards leaning on the backsplash between the sink and the range
    for name, w, h, t, y, dx, mat in (('Kitchen_board', 0.30, 0.44, 0.018, 7.93, 0.0, 'board'),
                                      ('Kitchen_board_small', 0.22, 0.32, 0.016, 8.02, 0.024, 'board2')):
        phi = 0.16
        cxb = XT + dx + (h / 2) * math.sin(phi) + (t / 2) * math.cos(phi); cz = ZC + (h / 2) * math.cos(phi) + (t / 2) * math.sin(phi)
        basis = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))       # local x->y, y->z, z->x
        mtx = Matrix.Translation((cxb, y, cz)) @ Matrix.Rotation(-phi, 4, 'Y') @ basis
        MB().prism(k402.rrect(0, 0, w, h, 0.03), -t / 2, t / 2, mtx).done(name, M[mat], 0.004)

    # --- utensil crock beside the range
    cx, cy = XT + 0.13, RY0 - 0.085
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


def island_styling(M):
    """Sparse styling on the Batten island (not altered): a big glazed bowl and two stacked cookbooks."""
    top = bpy.data.objects.get('Batten island_top')
    if top:
        bb = [top.matrix_world @ Vector(c) for c in top.bound_box]
        x0, x1 = min(v.x for v in bb), max(v.x for v in bb); y0, y1 = min(v.y for v in bb), max(v.y for v in bb)
        zt = max(v.z for v in bb)
    else:
        x0, x1, y0, y1, zt = 2.894, 3.808, 8.458, 10.592, 0.914
    cx = (x0 + x1) / 2
    # large shallow stoneware bowl, sage glaze inside
    bx, by = cx + 0.04, y0 + 0.62
    prof_out = [(0, 0), (0.07, 0), (0.075, 0.012), (0.12, 0.03), (0.165, 0.065), (0.19, 0.105), (0.193, 0.11)]
    prof_in = [(0.193, 0.11), (0.183, 0.11), (0.158, 0.07), (0.11, 0.04), (0.06, 0.026), (0, 0.024)]
    MB().lathe((bx, by, zt), prof_out, 48).done('Kitchen_island_bowl', M['glaze'])
    MB().lathe((bx, by, zt), prof_in, 48).done('Kitchen_island_bowl_glaze', M['glaze_in'])
    # two cookbooks, slightly askew
    kx, ky = cx - 0.08, y1 - 0.58
    for i, (w, d, h, rz, mat) in enumerate(((0.27, 0.21, 0.032, 0.16, 'bookA'), (0.245, 0.19, 0.026, -0.05, 'bookB'))):
        z = zt + (0 if i == 0 else 0.032)
        mtx = Matrix.Translation((kx + 0.01 * i, ky + 0.005 * i, z + h / 2)) @ Matrix.Rotation(rz + math.pi / 2, 4, 'Z')
        cv = MB().obox((0, 0, -h / 2 + 0.0015), (w, d, 0.003)).obox((0, 0, h / 2 - 0.0015), (w, d, 0.003))
        cv.obox((-w / 2 + 0.002, 0, 0), (0.004, d, h))                                   # spine
        cv.done(f'Kitchen_cookbook{i}', M[mat], 0.001).matrix_world = mtx
        MB().obox((0.002, 0, 0), (w - 0.01, d - 0.008, h - 0.005)).done(f'Kitchen_cookbook{i}_pages', M['pages']).matrix_world = mtx
