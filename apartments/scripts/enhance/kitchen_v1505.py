"""Verde #1505 kitchen, rebuilt from the KITCHEN / WASHER_DRYER_CLOSET panoramas.

One run on the south wall (x 6.676-9.576, back wall y 0.848) in the same Verde finishes as #1208: pale horizontal-grain
wood veneer base fronts with slim stainless bar pulls, flat white handle-less uppers up to a dropped soffit at 2.35 m
with a warm LED slot, white quartz worktop, cream 2x6 in glossy tile in a straight stack, undermount sink with a chrome
pull-down faucet, a panel-ready dishwasher, a 76 cm stainless range (black glass top, 2 knobs - thermometer - 4 knobs)
under a stainless over-range microwave. On the west wall (x 5.987, y 1.495-3.102) a tall veneer unit faces east:
pantry (two tall doors over three drawers) beside a panel-ready integrated fridge (top doors, door, freezer drawer),
with a white bulkhead above. A surface-mounted linear LED bar on the ceiling. Stacked white washer/dryer in the W/D
closet and an air handler in the mech closet. Light "Bay light" styling: stoneware crock with utensils, leaning oak
board, bowl of lemons, striped linen tea towel on the oven handle, small trailing pothos.
Positions come from the spec boxes (k_base, k_top, k_upper, k_splash, fridge_tall, range, hood_mw, sink, wd,
mech_unit), which are hidden. Panorama calibration: camera ~(8.54, 2.40), eye 1.43."""
import bpy, bmesh, math, random
from mathutils import Matrix, Vector, Euler
from enhance import util
from enhance import kitchen as k402
from enhance import kitchen_v1208 as k1208

COL = None
G = 0.003          # shadow gap between fronts
T = 0.019          # front thickness
ZS = 2.35          # dropped soffit over the run and the tall unit (both panoramas put the cabinet tops at ~2.34-2.37)
ZU1 = ZS - 0.002     # cabinet tops


# ---------------------------------------------------------------- materials
def mat_tile():
    """Cream glossy 2x6 in tile, straight stack (joints aligned both ways), warm beige grout, per-tile tone variation
    and a soft hand-made wave in the glaze. Brick texture on (x, z) of the south wall."""
    m = bpy.data.materials.get('k1505_tile')
    if m: return m
    m = bpy.data.materials.new('k1505_tile'); m.use_nodes = True
    nt = m.node_tree; n = nt.nodes; b = n['Principled BSDF']; L = nt.links.new
    tc = n.new('ShaderNodeTexCoord'); sep = n.new('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sep.inputs[0])
    v = n.new('ShaderNodeMath'); v.operation = 'SUBTRACT'; L(sep.outputs['Z'], v.inputs[0]); v.inputs[1].default_value = 0.9165
    com = n.new('ShaderNodeCombineXYZ'); L(sep.outputs['X'], com.inputs['X']); L(v.outputs[0], com.inputs['Y'])
    br = n.new('ShaderNodeTexBrick'); br.offset = 0.0; br.offset_frequency = 1; br.squash = 1.0; br.squash_frequency = 1
    br.inputs['Scale'].default_value = 1.0; br.inputs['Brick Width'].default_value = 0.1524
    br.inputs['Row Height'].default_value = 0.0508; br.inputs['Mortar Size'].default_value = 0.0032
    br.inputs['Mortar Smooth'].default_value = 0.3; br.inputs['Bias'].default_value = 0.0
    br.inputs['Color1'].default_value = (0.75, 0.72, 0.65, 1); br.inputs['Color2'].default_value = (0.82, 0.795, 0.735, 1)
    br.inputs['Mortar'].default_value = (0.47, 0.44, 0.39, 1)
    L(com.outputs[0], br.inputs['Vector'])
    nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 22; nz.inputs['Detail'].default_value = 2
    L(tc.outputs['Object'], nz.inputs['Vector'])
    mix = n.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 0.10
    L(br.outputs['Color'], mix.inputs['A']); L(nz.outputs['Color'], mix.inputs['B'])
    L(mix.outputs['Result'], b.inputs['Base Color'])
    rr = k402._ramp(n, [(0.0, (0.06,) * 3), (1.0, (0.8,) * 3)])
    L(br.outputs['Fac'], rr.inputs[0]); L(rr.outputs['Color'], b.inputs['Roughness'])
    # grout recess + gentle glaze undulation
    wav = n.new('ShaderNodeTexNoise'); wav.inputs['Scale'].default_value = 9; wav.inputs['Detail'].default_value = 1
    L(tc.outputs['Object'], wav.inputs['Vector'])
    hsum = n.new('ShaderNodeMath'); hsum.operation = 'MULTIPLY_ADD'; hsum.inputs[1].default_value = 0.25
    L(wav.outputs['Fac'], hsum.inputs[0]); L(br.outputs['Fac'], hsum.inputs[2])
    bp = n.new('ShaderNodeBump'); bp.invert = True; bp.inputs['Strength'].default_value = 0.45; bp.inputs['Distance'].default_value = 0.0015
    L(hsum.outputs[0], bp.inputs['Height']); L(bp.outputs['Normal'], b.inputs['Normal'])
    m.diffuse_color = (0.80, 0.78, 0.72, 1)
    return m


def mat_quartz():
    """Warm white quartz, almost plain: a fine speckle and a faint cloud."""
    m = bpy.data.materials.get('k1505_quartz')
    if m: return m
    m = bpy.data.materials.new('k1505_quartz'); m.use_nodes = True
    nt = m.node_tree; n = nt.nodes; b = n['Principled BSDF']; L = nt.links.new
    tc = n.new('ShaderNodeTexCoord')
    n1 = n.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 3.0; n1.inputs['Detail'].default_value = 3
    n2 = n.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 600; n2.inputs['Detail'].default_value = 0
    L(tc.outputs['Object'], n1.inputs['Vector']); L(tc.outputs['Object'], n2.inputs['Vector'])
    r = k402._ramp(n, [(0.35, (0.80, 0.785, 0.745)), (0.65, (0.85, 0.835, 0.80))])
    L(n1.outputs['Fac'], r.inputs[0])
    mix = n.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 0.06
    L(r.outputs['Color'], mix.inputs['A']); L(n2.outputs['Color'], mix.inputs['B'])
    L(mix.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.22
    m.diffuse_color = (0.83, 0.82, 0.78, 1)
    return m


def mat_linen():
    """Oat linen tea towel with two narrow navy stripes near each end (stripes along local x of the cloth)."""
    m = bpy.data.materials.get('k1505_towel')
    if m: return m
    m = bpy.data.materials.new('k1505_towel'); m.use_nodes = True
    nt = m.node_tree; n = nt.nodes; b = n['Principled BSDF']; L = nt.links.new
    at = n.new('ShaderNodeAttribute'); at.attribute_name = 'v'          # 0..1 along the cloth length
    oat, navy = (0.50, 0.43, 0.33), (0.05, 0.08, 0.17)
    r = k402._ramp(n, [(0.0, oat), (0.10, navy), (0.125, oat), (0.15, navy), (0.165, oat),
                       (0.835, navy), (0.85, oat), (0.875, navy), (0.90, oat)], 'CONSTANT')
    L(at.outputs['Fac'], r.inputs[0])
    tc = n.new('ShaderNodeTexCoord'); wv = n.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Z'
    wv.inputs['Scale'].default_value = 900; wv.inputs['Distortion'].default_value = 2
    L(tc.outputs['Object'], wv.inputs['Vector'])
    mix = n.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 0.12
    L(r.outputs['Color'], mix.inputs['A']); L(wv.outputs['Color'], mix.inputs['B'])
    L(mix.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.92; b.inputs['Sheen Weight'].default_value = 0.5
    m.diffuse_color = (*oat, 1)
    return m


def mat_pothos():
    """Golden pothos: glossy mid green with soft yellow-green marbling."""
    m = bpy.data.materials.get('k1505_pothos')
    if m: return m
    m = bpy.data.materials.new('k1505_pothos'); m.use_nodes = True
    nt = m.node_tree; n = nt.nodes; b = n['Principled BSDF']; L = nt.links.new
    tc = n.new('ShaderNodeTexCoord'); nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 60
    nz.inputs['Detail'].default_value = 4; nz.inputs['Distortion'].default_value = 1.5
    L(tc.outputs['Object'], nz.inputs['Vector'])
    r = k402._ramp(n, [(0.45, (0.07, 0.20, 0.035)), (0.62, (0.11, 0.26, 0.05)), (0.72, (0.42, 0.46, 0.14))])
    L(nz.outputs['Fac'], r.inputs[0]); L(r.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.32; b.inputs['Subsurface Weight'].default_value = 0.0
    m.diffuse_color = (0.09, 0.24, 0.05, 1)
    return m


def materials():
    M = k402.materials()
    km = k402.kmat
    c0, c1 = (0.43, 0.345, 0.245), (0.62, 0.51, 0.375)            # pale rift-oak veneer, a touch lighter than #1208
    M['wood_x'] = k1208.veneer('k1505_wood_x', 'X', c0, c1)        # fronts facing +y: grain along x
    M['wood_y'] = k1208.veneer('k1505_wood_y', 'Y', c0, c1)        # fronts facing +x: grain along y
    M['white'] = km('k1505_white', (0.80, 0.79, 0.76), 0.40)
    M['wall'] = bpy.data.materials.get('wall') or km('k1505_wall', (0.86, 0.86, 0.84), 0.8)
    M['tile'] = mat_tile()
    M['quartz'] = mat_quartz()
    M['chrome'] = km('k1505_chrome', (0.92, 0.92, 0.92), 0.06, 1.0)
    M['pull'] = M['steel']
    M['sink'] = km('k1505_sink_steel', (0.56, 0.555, 0.55), 0.28, 1.0, aniso=0.3)
    M['led'] = km('k1505_led', (1, 0.9, 0.75), 0.5, emit=((1.0, 0.80, 0.56), 16.0))
    M['diffuser'] = km('k1505_diffuser', (0.92, 0.92, 0.90), 0.5)
    M['ring'] = km('k1505_cooktop_print', (0.035, 0.035, 0.035), 0.5)
    M['dial'] = km('k1505_dial', (0.90, 0.89, 0.86), 0.2)
    M['plate'] = km('k1505_outlet', (0.88, 0.88, 0.86), 0.3)
    M['oak'] = k1208.veneer('k1505_board', 'Z', (0.42, 0.29, 0.16), (0.62, 0.46, 0.29))
    M['crock'] = km('k1505_crock', (0.66, 0.62, 0.54), 0.55)                 # oat stoneware, matte
    M['crock_rim'] = km('k1505_crock_rim', (0.36, 0.30, 0.24), 0.7)           # raw clay foot/rim
    M['bowl'] = km('k1505_bowl', (0.40, 0.47, 0.52), 0.30, coat=0.4)          # Bay blue-grey glaze
    M['bowl_out'] = km('k1505_bowl_out', (0.72, 0.68, 0.60), 0.6)             # unglazed sand outside
    M['lemon'] = km('k1505_lemon', (0.80, 0.60, 0.05), 0.38, coat=0.3)
    M['leaf_g'] = km('k1505_lemon_leaf', (0.06, 0.16, 0.04), 0.4)
    M['towel'] = mat_linen()
    M['pothos'] = mat_pothos()
    M['pot'] = km('k1505_pot', (0.86, 0.85, 0.82), 0.45)                     # chalk-white planter
    M['enamel_w'] = km('k1505_enamel_white', (0.86, 0.86, 0.85), 0.25)        # washer/dryer, air handler
    M['grey'] = km('k1505_grey_trim', (0.30, 0.31, 0.32), 0.4)
    M['door_glass'] = km('k1505_door_glass', (0.03, 0.035, 0.04), 0.05, coat=1.0)
    M['rubber'] = km('k1505_rubber', (0.08, 0.085, 0.09), 0.6)
    M['copper'] = km('k1505_copper', (0.70, 0.40, 0.25), 0.35, 1.0)
    M['mat'] = km('k1505_drip_tray', (0.88, 0.88, 0.86), 0.5)
    return M


MB = k1208.MB
Face = k1208.Face
plen = k1208.plen


# ---------------------------------------------------------------- the build
def apply(ctx):
    global COL
    COL = util.coll('Kitchen'); k402.COL = COL; k1208.COL = COL
    CEIL = util.coll('Ceiling_Kitchen')        # soffits and the ceiling bar: hidden with the ceiling in top views
    M = materials()
    B = {b['name']: b for b in ctx['spec']['boxes']}
    rnd = random.Random(1505)

    def ext(nm):
        b = B[nm]; z = b.get('z', 0)
        return b['x'] - b['w'] / 2, b['x'] + b['w'] / 2, b['y'] - b['d'] / 2, b['y'] + b['d'] / 2, z, z + b['h']

    X0, X1, _, YF, _, ZB = ext('k_base')           # 6.676-9.576, fronts y 1.460, carcass top 0.88
    _, _, _, YCT, ZT, ZC = ext('k_top')            # worktop 0.88-0.915, front edge 1.474
    _, _, _, UYF, UZ0, _ = ext('k_upper')          # uppers front 1.1785, from z 1.45
    FX0, FXF, FY0, FY1, _, _ = ext('fridge_tall')  # 5.987-6.669, fridge y 2.344-3.108
    RX0, RX1, _, _, _, RZ1 = ext('range')          # 8.554-9.318, top 0.92
    _, _, _, HYF, HZ0, _ = ext('hood_mw')          # microwave front 1.2175, from z 1.45
    YW = 0.848                                     # back wall
    YT = YW + 0.010                                # tile face

    util.hide('k_base', 'k_toe', 'k_top', 'k_upper', 'k_splash', 'fridge_tall', 'range', 'hood_mw', 'sink', 'wd', 'mech_unit')

    wx, wy, white, pulls, dark = MB(), MB(), MB(), MB(), MB()
    FS = Face('S', YF)
    FZ0, FZT = 0.102, ZB - 0.003                   # base fronts 0.102-0.877

    def r(): return rnd.random()

    # ---------------- base run (fronts face +y at YF), west -> east
    SCX = 7.525                                    # sink centre (panorama: 7.51-7.52; spec box 7.545)
    S_DR = (X0, SCX - 0.41); S_SINK = (SCX - 0.41, SCX + 0.41); S_DW = (S_SINK[1], RX0 - 0.02); S_E = (RX1 + 0.002, X1 - T)
    a, b = S_DR; m = (a + b) / 2                                     # two drawers at the west end
    FS.front(wx, a + 0.002, b - G / 2, 0.690, FZT, r()); FS.pull(pulls, m, (0.690 + FZT) / 2 + 0.01, plen(b - a))
    FS.front(wx, a + 0.002, b - G / 2, FZ0, 0.686, r()); FS.pull(pulls, m, 0.686 - 0.055, plen(b - a))
    a, b = S_SINK; m = (a + b) / 2                                   # sink base: two doors, pulls at the top
    for p, q in ((a, m), (m, b)):
        FS.front(wx, p + G / 2, q - G / 2, FZ0, FZT, r()); FS.pull(pulls, (p + q) / 2, FZT - 0.06, 0.20)
    a, b = S_DW                                                      # panel-ready dishwasher + filler by the range
    FS.front(wx, a + G / 2, b - G / 2, FZ0, FZT, r()); FS.pull(pulls, (a + b) / 2, FZT - 0.06, 0.25)
    FS.front(wx, b + G / 2, RX0 - 0.002, FZ0, FZT, r())
    a, b = S_E; m = (a + b) / 2                                      # narrow cabinet east of the range
    FS.front(wx, a + G / 2, b - G / 2, 0.720, FZT, r()); FS.pull(pulls, m, 0.81, 0.13)
    FS.front(wx, a + G / 2, b - G / 2, FZ0, 0.716, r()); FS.pull(pulls, m, 0.66, 0.13)
    wy.rbox(X1 - T, X1, 1.099, YF, 0.0, ZB, r())                    # east end panel (past the pier)
    # carcass behind the fronts, recessed veneer plinth
    dark.box(X0, RX0, YW, YF - T - 0.0005, 0.10, ZB).box(RX1, X1 - T, YW, YF - T - 0.0005, 0.10, ZB)
    wx.rbox(X0, RX0 - 0.002, YW, YF - 0.045, 0.0, 0.10, r()).rbox(RX1 + 0.002, X1 - T, YW, YF - 0.045, 0.0, 0.10, r())

    # ---------------- worktop with the undermount sink cut-out
    BWX, BDY, BR = 0.66, 0.42, 0.022
    SCY = YCT - 0.08 - BDY / 2
    cut = k402.MB().prism(k402.rrect(SCX, SCY, BWX, BDY, BR, 5), ZT - 0.02, ZC + 0.02).done('Kitchen_sink_cutter', M['gap'])
    ctr = k402.MB().box(X0, RX0 - 0.002, YW, YCT, ZT, ZC).done('Kitchen_counter_W', M['quartz'])
    bo = ctr.modifiers.new('sink', 'BOOLEAN'); bo.object = cut; bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'
    with bpy.context.temp_override(object=ctr, active_object=ctr, selected_objects=[ctr]):
        bpy.ops.object.modifier_apply(modifier='sink')
    bpy.data.objects.remove(cut)
    bv = ctr.modifiers.new('bevel', 'BEVEL'); bv.width = 0.002; bv.segments = 2; bv.limit_method = 'ANGLE'
    k402.MB().box(RX1 + 0.002, X1, YW, YCT, ZT, ZC).done('Kitchen_counter_E', M['quartz'], 0.002)
    sink_basin(M, SCX, SCY, BWX, BDY, BR, ZT)

    # ---------------- backsplash: straight-stack tile, worktop to uppers (also behind the range); east end left painted
    TX1 = RX1 + 0.13
    MB().box(X0, TX1, YW, YT, ZC, UZ0).done('Kitchen_backsplash', M['tile'])
    k1208.outlets(M, None, YT, [('S', 6.95, 1), ('S', 8.16, 2), ('S', 9.37, 1)])

    # ---------------- upper cabinets: flat white, handle-less, up to the soffit
    US = Face('S', UYF)
    BT = 0.016
    white.box(X0, X1, YW, UYF - T, UZ0, UZ0 + BT)                                   # bottom panel
    dark.box(X0, X1 - T, YW, UYF - T - 0.0005, UZ0 + BT, ZU1)
    nd = 5; dw = (RX0 - X0) / nd
    for k in range(nd):
        a = X0 + k * dw; US.front(white, a + G / 2 + (0.002 if k == 0 else 0), a + dw - G / 2, UZ0, ZU1, 0)
    MZ1 = 1.87                                                                       # microwave top
    white.box(RX0, RX1, YW, UYF - T, MZ1, MZ1 + BT)
    US.front(white, RX0 + G / 2, RX1 - G / 2, MZ1, ZU1, 0)                          # wide door over the microwave
    US.front(white, RX1 + G / 2, X1 - T - G / 2, UZ0, ZU1, 0)                       # narrow door at the east end
    white.box(X1 - T, X1, 1.099, UYF, UZ0, ZU1)                                      # east end panel (past the pier)

    # ---------------- dropped soffit with the LED slot (the panorama's bright line 16-20 cm in front of the uppers)
    SY1 = 1.45
    util.put(k402.MB().box(X0, X1, YW, SY1, ZS, 2.80).done('Kitchen_soffit', M['wall']), CEIL)
    slot_y = UYF + 0.18
    led = MB().box(X0 + 0.03, X1 - 0.03, slot_y - 0.012, slot_y + 0.012, ZS - 0.003, ZS - 0.0005)
    util.put(led.done('Kitchen_cove_led', M['led']), CEIL)
    lo = k1208.area_light('Kitchen_cove', ((X0 + X1) / 2, slot_y, ZS - 0.006), X1 - X0 - 0.06, 0.03, 55.0)
    util.put(lo, CEIL)

    # ---------------- surface-mounted linear LED bar on the ceiling (u face of the panorama), one central plate
    bx0, bx1, byc, H = 7.23, 8.62, 2.14, 2.80
    bar = k402.MB().box(bx0, bx1, byc - 0.018, byc + 0.018, H - 0.052, H - 0.022)
    xm = (bx0 + bx1) / 2
    bar.box(xm - 0.06, xm + 0.06, byc - 0.05, byc + 0.05, H - 0.008, H).box(xm - 0.006, xm + 0.006, byc - 0.006, byc + 0.006, H - 0.024, H - 0.008)
    util.put(bar.done('Kitchen_ceiling_bar', M['white'], 0.002), CEIL)
    util.put(k402.MB().box(bx0 + 0.004, bx1 - 0.004, byc - 0.014, byc + 0.014, H - 0.0535, H - 0.0515).done('Kitchen_ceiling_bar_diffuser', M['diffuser']), CEIL)

    # ---------------- tall unit on the west wall: pantry + integrated fridge (fronts face +x)
    tall_unit(M, wy, wx, pulls, dark, FX0, FXF + 0.003, rnd, CEIL)

    range_(M, RX0, RX1, YF, YT, RZ1)
    microwave(M, RX0, RX1, YW, HYF, HZ0, MZ1)

    wx.done('Kitchen_wood_fronts_S', M['wood_x'], 0.0015)
    wy.done('Kitchen_wood_fronts_E', M['wood_y'], 0.0015)
    white.done('Kitchen_upper_fronts', M['white'], 0.0015)
    pulls.done('Kitchen_pulls', M['pull'])
    dark.done('Kitchen_carcass', M['gap'])

    faucet(M, SCX, YT, ZC)
    styling(M, X0, X1, RX0, RX1, YT, YCT, ZC, YF, rnd)
    washer_dryer(M, *ext('wd'))
    air_handler(M, *ext('mech_unit'))


# ---------------------------------------------------------------- pieces
def sink_basin(M, SCX, SCY, BWX, BDY, BR, ZT):
    bm = bmesh.new(); zt = ZT - 0.001; zb = zt - 0.22
    rings = [(k402.rrect(SCX, SCY, BWX + 0.04, BDY + 0.04, BR + 0.02), zt), (k402.rrect(SCX, SCY, BWX + 0.004, BDY + 0.004, BR), zt),
             (k402.rrect(SCX, SCY, BWX - 0.002, BDY - 0.002, BR), zb + 0.02), (k402.rrect(SCX, SCY, BWX - 0.03, BDY - 0.03, BR), zb)]
    vr = [[bm.verts.new((x, y, z)) for x, y in p] for p, z in rings]
    nn = len(vr[0])
    for A, Bv in zip(vr, vr[1:]):
        for k in range(nn): bm.faces.new((A[k], A[(k + 1) % nn], Bv[(k + 1) % nn], Bv[k])).smooth = True
    dx = SCX + 0.17
    cv = bm.verts.new((dx, SCY, zb - 0.006))
    for k in range(nn): bm.faces.new((vr[-1][k], vr[-1][(k + 1) % nn], cv))
    me = bpy.data.meshes.new('Kitchen_sink_basin'); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new('Kitchen_sink_basin', me); ob.data.materials.append(M['sink']); COL.objects.link(ob)
    MB().cyl((dx, SCY, zb - 0.004), 0.045, 0.006, segs=32).done('Kitchen_sink_drain', M['steel_dk'])
    MB().cyl((dx, SCY, zb - 0.0005), 0.032, 0.004, segs=32).done('Kitchen_sink_drain_hole', M['gap'])


def tall_unit(M, wy, wx, pulls, dark, X0, XF, rnd, CEIL):
    """Pantry (two tall doors over three drawers) and a panel-ready fridge (two top doors, door, freezer drawer) between
    full-height veneer side panels; measured from the panorama's r face. A white bulkhead closes the top to the ceiling."""
    F = Face('W', XF)
    P = 0.018
    def r(): return rnd.random()
    Y0, YP0, YP1, YF0, YF1, Y1 = 1.495, 1.626, 2.296, 2.314, 3.082, 3.102
    D = XF - X0
    # side panels and divider to the floor, the filler to the south
    wy.rbox(X0, XF, Y0, Y0 + P, 0.0, ZU1, r())
    F.front(wy, Y0 + P + G / 2, YP0 - G / 2, 0.0, ZU1, r(), T)                       # filler
    wy.rbox(X0, XF, YP1, YF0, 0.0, ZU1, r())                                        # divider
    wx.rbox(X0, XF, YF1 + 0.002, Y1, 0.0, ZU1, r())                                 # north end panel (seen from the corridor): grain along x
    dark.box(X0, XF - T - 0.0005, YP0, YP1, 0.10, ZU1).box(X0, XF - T - 0.0005, YF0, YF1 + 0.002, 0.10, ZU1)
    wy.rbox(X0, XF - 0.03, YP0 - G / 2, YP1, 0.0, 0.10, r()).rbox(X0, XF - 0.03, YF0, YF1 + 0.002, 0.0, 0.10, r())
    # pantry
    m = (YP0 + YP1) / 2
    for a, b in ((YP0, m), (m, YP1)):
        F.front(wy, a + G / 2, b - G / 2, 0.876, ZU1, r())
    for y in (m - 0.035, m + 0.035): F.pull(pulls, y, 1.13, 0.26, vertical=True)
    for z0, z1, pz in ((0.722, 0.872, 0.81), (0.414, 0.718, 0.665), (0.102, 0.410, 0.355)):
        F.front(wy, YP0 + G / 2, YP1 - G / 2, z0, z1, r()); F.pull(pulls, m, pz, 0.19)
    # fridge
    yt = YF0 + 0.405
    F.front(wy, YF0 + G / 2, yt - G / 2, 2.137, ZU1, r()); F.front(wy, yt + G / 2, YF1 - G / 2, 2.137, ZU1, r())
    F.front(wy, YF0 + G / 2, YF1 - G / 2, 0.835, 2.133, r()); F.pull(pulls, YF0 + 0.045, 1.13, 0.26, vertical=True)
    F.front(wy, YF0 + G / 2, YF1 - G / 2, 0.102, 0.831, r()); F.pull(pulls, (YF0 + YF1) / 2, 0.78, 0.25)
    # bulkhead to the ceiling
    util.put(k402.MB().box(X0, XF, Y0, Y1, ZS, 2.80).done('Kitchen_tall_bulkhead', M['wall']), CEIL)


def range_(M, RX0, RX1, YF, YT, ZTOP):
    """76 cm freestanding range facing +y: stainless body, black glass top in a steel frame with two vent grilles at the
    back, 2 knobs - thermometer - 4 knobs, full-width tubular handle on square brackets, window, kick panel on feet.
    Offsets a run from the east end (left in the panorama), d back from the front YF."""
    W = RX1 - RX0; D = YF - YT - 0.004
    def bx(mb, a0, a1, d0, d1, z0, z1): mb.box(RX1 - a1, RX1 - a0, YF - d1, YF - d0, z0, z1); return mb
    st, blk, dk, gl = MB(), MB(), MB(), MB()
    bx(st, 0.003, W - 0.003, 0.02, D, 0.09, 0.895)                     # carcass
    bx(st, 0.003, W - 0.003, -0.006, 0.02, 0.765, 0.895)               # control panel
    bx(st, 0.006, W - 0.006, -0.026, -0.006, 0.125, 0.758)             # oven door
    bx(st, 0.006, W - 0.006, -0.006, 0.02, 0.045, 0.118)               # kick panel
    bx(st, -0.001, W + 0.001, -0.008, D, 0.895, 0.912)                 # cooktop frame
    bx(st, 0.0, W, D - 0.06, D, 0.905, 0.925)                          # rear trim
    st.done('Kitchen_range_body', M['steel'], 0.002)
    for a in (0.04, W - 0.06):                                          # adjustable feet
        for d in (0.03, D - 0.05): bx(blk, a, a + 0.02, d, d + 0.02, 0.0, 0.045)
    bx(blk, 0.03, W - 0.03, 0.03, D - 0.05, 0.03, 0.09)
    blk.done('Kitchen_range_feet', M['black'])
    bx(gl, 0.022, W - 0.022, 0.014, D - 0.072, 0.908, ZTOP - 0.002)     # black ceramic glass
    bx(gl, 0.07, W - 0.07, -0.0275, -0.026, 0.22, 0.62)                # oven window
    gl.done('Kitchen_range_glass', M['glass_dk'], 0.0015)
    for a0 in (0.08, W - 0.08 - 0.17):                                 # vent slots in the rear trim
        for k in range(10): bx(dk, a0 + k * 0.017, a0 + k * 0.017 + 0.010, D - 0.05, D - 0.015, 0.9245, 0.9255)
    for k in range(2): bx(dk, 0.08, W - 0.08, -0.0282, -0.0275, 0.36 + 0.12 * k, 0.363 + 0.12 * k)   # racks behind the glass
    dk.done('Kitchen_range_slots', M['gap'])
    pr = MB(); zr = ZTOP - 0.0015
    for a, d, rr in ((0.20, 0.17, 0.095), (0.20, 0.43, 0.080), (0.56, 0.18, 0.080), (0.56, 0.43, 0.100)):
        pr.ring((RX1 - a, YF - d, zr), rr - 0.0025, rr, 48)
        pr.ring((RX1 - a, YF - d, zr), rr * 0.62 - 0.002, rr * 0.62, 40)
    pr.done('Kitchen_range_zones', M['ring'])
    kn, hd = MB(), MB(); zk = 0.832
    for a in (0.083, 0.182, 0.477, 0.545, 0.613, 0.681):
        x = RX1 - a
        kn.cyl((x, YF + 0.006 + 0.0015, zk), 0.030, 0.003, 'y', 28)                 # bezel
        kn.cyl((x, YF + 0.006 + 0.019, zk), 0.024, 0.034, 'y', 28, r2=0.022)       # skirt
        kn.box(x - 0.005, x + 0.005, YF + 0.036, YF + 0.052, zk - 0.020, zk + 0.020)  # grip bar
        kn.box(x - 0.004, x + 0.004, YF + 0.0062, YF + 0.0068, zk + 0.040, zk + 0.048)  # symbol above
    kn.done('Kitchen_range_knobs', M['steel'], 0.002)
    xg = RX1 - 0.306
    MB().cyl((xg, YF + 0.010, zk + 0.004), 0.037, 0.008, 'y', 40).done('Kitchen_range_gauge_bezel', M['steel'])
    MB().cyl((xg, YF + 0.0145, zk + 0.004), 0.031, 0.002, 'y', 40).done('Kitchen_range_gauge_dial', M['dial'])
    MB().box(xg - 0.001, xg + 0.022, YF + 0.0155, YF + 0.0165, zk + 0.003, zk + 0.005).done('Kitchen_range_gauge_needle', M['black'])
    MB().cyl(((RX0 + RX1) / 2, YF + 0.0265, 0.085), 0.022, 0.002, 'y', 32).done('Kitchen_range_badge', M['steel_dk'])
    hd.cyl(((RX0 + RX1) / 2, YF + 0.072, 0.716), 0.0125, W - 0.10, 'x', 24)       # oven handle
    for a in (0.06, W - 0.06):
        hd.box(RX1 - a - 0.012, RX1 - a + 0.012, YF + 0.026, YF + 0.084, 0.702, 0.730)
    hd.done('Kitchen_range_handle', M['steel'], 0.003)


def microwave(M, RX0, RX1, YW, YFM, Z0, Z1):
    """Over-the-range microwave facing +y: dark body, stainless top band with a round badge, full-width black glass door,
    vent grille and lamp lenses underneath (lamps off, as in the panorama)."""
    MB().box(RX0, RX1, YW + 0.002, YFM - 0.016, Z0 + 0.002, Z1).done('Kitchen_mw_body', M['steel'], 0.002)
    MB().box(RX0 + 0.002, RX1 - 0.002, YFM - 0.016, YFM, Z1 - 0.085, Z1).done('Kitchen_mw_band', M['steel'], 0.002)
    MB().box(RX0 + 0.003, RX1 - 0.003, YFM - 0.016, YFM, Z0 + 0.002, Z1 - 0.087).done('Kitchen_mw_door', M['glass_dk'], 0.002)
    MB().cyl(((RX0 + RX1) / 2, YFM + 0.0005, Z1 - 0.042), 0.012, 0.001, 'y', 24).done('Kitchen_mw_badge', M['steel_dk'])
    g = MB()
    for k in range(12): g.box(RX0 + 0.12 + k * 0.045, RX0 + 0.14 + k * 0.045, YFM - 0.10, YFM - 0.03, Z0 + 0.0005, Z0 + 0.002)
    g.done('Kitchen_mw_grille', M['gap'])
    lm = MB()
    for x in (RX0 + 0.13, RX1 - 0.13): lm.cyl((x, YW + 0.20, Z0 + 0.001), 0.022, 0.002, segs=20)
    lm.done('Kitchen_mw_lamps', M['dial'])


def faucet(M, SCX, YT, ZC):
    """Chrome pull-down faucet behind the sink, spout reaching +y, lever on the west side; soap pump to the east,
    air-switch button to the west (as in the panorama)."""
    fx, fy = SCX - 0.03, YT + 0.055
    f = MB()
    f.cyl((fx, fy, ZC + 0.006), 0.030, 0.012, segs=32).cyl((fx, fy, ZC + 0.11), 0.020, 0.20, segs=32)
    f.cyl((fx - 0.034, fy, ZC + 0.135), 0.0075, 0.04, 'x', 16)                       # lever hub
    f.cyl((fx - 0.05, fy, ZC + 0.135), 0.005, 0.07, rot=(0, math.radians(-75), 0), segs=12)   # lever, out to the side
    R = 0.105; zt = ZC + 0.33; hy = fy + 2 * R
    f.cyl((fx, hy, zt - 0.135), 0.0165, 0.11, segs=24)                               # spray head
    f.cyl((fx, hy, zt - 0.191), 0.0135, 0.003, segs=24)
    f.done('Kitchen_faucet_body', M['chrome'])
    neck = [(fx, fy, ZC + 0.20), (fx, fy, zt)] + k402.arc((fy + R, zt), R, 180, 0, 20, plane='yz', x=fx)[1:] + [(fx, hy, zt - 0.08)]
    k402.tube('Kitchen_faucet_neck', neck, 0.0128, M['chrome'])
    s = MB(); sx = fx + 0.13
    s.cyl((sx, fy, ZC + 0.006), 0.019, 0.012, segs=24).cyl((sx, fy, ZC + 0.03), 0.013, 0.04, segs=24).cyl((sx, fy, ZC + 0.053), 0.017, 0.008, segs=24)
    s.done('Kitchen_soap_pump', M['chrome'])
    k402.tube('Kitchen_soap_nozzle', [(sx, fy, ZC + 0.058), (sx, fy + 0.02, ZC + 0.063), (sx, fy + 0.04, ZC + 0.059), (sx, fy + 0.048, ZC + 0.05)], 0.0045, M['chrome'])
    MB().cyl((fx - 0.17, fy + 0.01, ZC + 0.006), 0.017, 0.012, segs=24).done('Kitchen_air_switch', M['chrome'], 0.003)


def leaf_mesh(bm, base, d, side, L, cup=0.25):
    """Heart-shaped pothos leaf: petiole at base, pointing along unit vector d, lamina spanning d x side."""
    d = d.normalized(); s = side.normalized(); nrm = d.cross(s).normalized()
    prof = [(0.0, 0.0), (0.08, 0.30), (0.25, 0.42), (0.45, 0.40), (0.65, 0.30), (0.85, 0.14), (1.0, 0.0)]
    mid = [bm.verts.new(base + d * (t * L) + nrm * (0.04 * L)) for t, _ in prof]
    lv, rv = [], []
    for t, w in prof:
        c = base + d * (t * L)
        lv.append(bm.verts.new(c + s * (w * L) - nrm * (cup * w * L * 0.5)))
        rv.append(bm.verts.new(c - s * (w * L) - nrm * (cup * w * L * 0.5)))
    for k in range(len(prof) - 1):
        for A in (lv, rv):
            f = bm.faces.new((mid[k], mid[k + 1], A[k + 1], A[k])); f.smooth = True


def styling(M, X0, X1, RX0, RX1, YT, YCT, ZC, YF, rnd):
    # --- stoneware crock with wooden utensils on the narrow counter east of the range
    cx, cy = (RX1 + X1) / 2 + 0.005, YT + 0.10
    MB().lathe((cx, cy, ZC), [(0, 0.0), (0.050, 0.0), (0.057, 0.008), (0.060, 0.07), (0.058, 0.155), (0.061, 0.162), (0.055, 0.162),
                              (0.052, 0.155), (0.052, 0.02), (0, 0.02)], 36).done('Kitchen_crock', M['crock'])
    MB().lathe((cx, cy, ZC), [(0.049, 0.0), (0.0505, 0.0), (0.057, 0.008), (0.0575, 0.012), (0.049, 0.012)], 36).done('Kitchen_crock_foot', M['crock_rim'])
    ut = [(0.014, 0.010, -0.20, 0.12, 0.31, 'spoon', 'spoon'), (-0.016, 0.004, 0.15, 0.20, 0.30, 'spoon', 'spatula'),
          (0.002, -0.017, 0.10, -0.20, 0.33, 'board', 'spoon'), (-0.008, 0.02, -0.06, -0.08, 0.34, 'spoon', 'whisk')]
    for i, (dx, dy, ax, ay, L, mat, kind) in enumerate(ut):
        rot = Euler((ax, ay, 0)); d = rot.to_matrix() @ Vector((0, 0, 1))
        base = Vector((cx + dx, cy + dy, ZC + 0.02)); u = MB()
        u.cyl(base + d * (L * 0.42), 0.0055, L * 0.84, rot=(ax, ay, 0), segs=10)
        tip = base + d * L
        if kind == 'spatula': u.obox(tip - d * 0.02, (0.06, 0.006, 0.075), (ax, ay, 0.4))
        elif kind == 'whisk':
            for k in range(6):
                a = k * math.pi / 6; R = Euler((ax, ay, a)).to_matrix()
                pts = [base + d * (L * 0.80)] + [tip - d * 0.04 + R @ Vector((0.025 * math.sin(t * math.pi), 0, 0.06 * (t - 0.4))) for t in (0.2, 0.5, 0.8)] + [tip + d * 0.03]
                k402.tube(f'Kitchen_whisk_wire{k}', [tuple(p) for p in pts], 0.0012, M['steel'], 1)
        else: u.sphere(tip, 0.024, (0.85, 0.32, 1.45), 2, (ax, ay, 0.5 * i))
        u.done(f'Kitchen_utensil{i}', M['spoon'] if mat == 'spoon' else M['oak'])

    # --- oak board leaning on the tile, between the outlet and the range
    w, h, t = 0.28, 0.42, 0.018; phi = 0.15; bxc = RX0 - 0.18
    cyb = YT + (h / 2) * math.sin(phi) + (t / 2) * math.cos(phi); czb = ZC + (h / 2) * math.cos(phi) + (t / 2) * math.sin(phi)
    mtx = Matrix.Translation((bxc, cyb, czb)) @ Matrix.Rotation(phi, 4, 'X') @ Matrix.Rotation(math.pi / 2, 4, 'X')
    pts = k402.rrect(0, -0.03, w, h - 0.06, 0.03)
    brd = MB().prism(pts, -t / 2, t / 2, mtx)
    brd.prism(k402.rrect(0, h / 2 - 0.035, 0.09, 0.07, 0.03), -t / 2, t / 2, mtx)       # handle tab
    o = brd.done('Kitchen_board', M['oak'], 0.003)
    hole = MB().cyl((0, h / 2 - 0.03, 0), 0.012, 0.05, 'z', 20)
    for v in hole.bm.verts: v.co = mtx @ v.co
    ho = hole.done('Kitchen_board_hole_cutter', M['gap'])
    bo = o.modifiers.new('hole', 'BOOLEAN'); bo.object = ho; bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'
    o.modifiers.move(len(o.modifiers) - 1, 0)
    with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]):
        bpy.ops.object.modifier_apply(modifier='hole')
    bpy.data.objects.remove(ho)

    # --- shallow blue-grey stoneware bowl with lemons, in front of the board
    fx, fy = RX0 - 0.36, YT + 0.36
    MB().lathe((fx, fy, ZC), [(0, 0), (0.055, 0), (0.06, 0.008), (0.10, 0.03), (0.13, 0.058), (0.138, 0.066), (0, 0.066)], 44).done('Kitchen_lemon_bowl_out', M['bowl_out'])
    MB().lathe((fx, fy, ZC + 0.001), [(0.137, 0.066), (0.128, 0.064), (0.10, 0.040), (0.06, 0.022), (0, 0.018)], 44).done('Kitchen_lemon_bowl', M['bowl'])
    lem = [(0.0, 0.0, 0.0, 0.0), (0.06, 0.03, 0.0, 1.1), (-0.055, 0.035, 0.0, 2.2), (-0.025, -0.06, 0.0, 0.5), (0.05, -0.05, 0.0, 2.9),
           (0.005, 0.005, 1.0, 1.7)]
    lm, nub = MB(), MB()
    for i, (dx, dy, top, rz) in enumerate(lem):
        rr = 0.034 + 0.003 * rnd.random(); dist = math.hypot(dx, dy)
        z = ZC + 0.020 + rr * 0.92 + 0.55 * dist * dist + (0.058 if top else 0)
        Rm = Euler((rnd.uniform(-0.2, 0.2), rnd.uniform(-0.2, 0.2), rz)).to_matrix()
        c = Vector((fx + dx, fy + dy, z))
        lm.sphere(c, rr, (1.28, 0.95, 0.92), 2, Euler((0, 0, rz)))
        ax = Rm @ Vector((1, 0, 0))
        for sg in (1, -1): nub.sphere(c + ax * sg * rr * 1.27, 0.007, (1.4, 1, 1), 1, Euler((0, 0, rz)))
    lm.done('Kitchen_lemons', M['lemon']); nub.done('Kitchen_lemon_tips', M['lemon'])
    lf = bmesh.new()
    leaf_mesh(lf, Vector((fx + 0.02, fy + 0.02, ZC + 0.13)), Vector((0.8, 0.3, 0.15)), Vector((-0.3, 0.8, 0.2)), 0.07, 0.15)
    me = bpy.data.meshes.new('Kitchen_lemon_leaf'); lf.to_mesh(me); lf.free()
    ob = bpy.data.objects.new('Kitchen_lemon_leaf', me); ob.data.materials.append(M['leaf_g']); COL.objects.link(ob)

    # --- small trailing pothos in a chalk-white pot at the west end
    px, py = X0 + 0.15, YT + 0.13
    MB().lathe((px, py, ZC), [(0, 0), (0.052, 0), (0.058, 0.008), (0.066, 0.115), (0.070, 0.12), (0.064, 0.12), (0.060, 0.11),
                              (0, 0.105)], 32).done('Kitchen_plant_pot', M['pot'])
    MB().cyl((px, py, ZC + 0.108), 0.060, 0.004, segs=24).done('Kitchen_plant_soil', M['soil'])
    lfb = bmesh.new(); stems = []
    zr, zc = ZC + 0.125, ZC + 0.007                    # pot rim, vine on the worktop
    up = Vector((0, 0, 1))
    # (azimuth 0 = east, pi/2 = toward the room; horizontal reach; leaves)
    vines = [(1.55, 0.62, 14), (1.15, 0.40, 10), (0.25, 0.30, 8), (0.75, 0.22, 6), (2.75, 0.10, 3), (1.95, 0.20, 5)]
    for az, reach, nl in vines:
        dirv = Vector((math.cos(az), math.sin(az), 0)); p0 = Vector((px, py, zr)) + dirv * 0.062
        pts = []
        for k in range(16):
            h = reach * k / 15
            if h < 0.13: z = zr + 0.012 * math.sin(min(h / 0.03, 1) * math.pi / 2) - (zr + 0.012 - zc) * max(0.0, (h - 0.03) / 0.10) ** 1.6
            else: z = zc
            p = p0 + dirv * h; p.z = z
            p += Vector((-dirv.y, dirv.x, 0)) * 0.015 * math.sin(h * 14 + az * 5)          # gentle meander
            if p.y > YCT + 0.008:                                                          # spill over the front edge
                extra = p.y - (YCT + 0.008); p.y = YCT + 0.008 + 0.01 * min(1, extra / 0.03); p.z = zc - extra * 1.1
            pts.append(p)
        stems.append(pts)
        for j in range(nl):
            t = (j + 0.7) / nl; f = t * 15; i = min(14, int(f)); p = pts[i].lerp(pts[i + 1], f - i)
            tang = (pts[i + 1] - pts[i]).normalized(); sg = 1 if j % 2 else -1
            L = rnd.uniform(0.05, 0.075) * (1.05 - 0.35 * t)
            if p.z < zc - 0.02:                                                            # hanging part: leaves face the room
                d = Vector((sg * 0.5, 0.25, -1.0)).normalized()
                leaf_mesh(lfb, p + Vector((0, 0.006, 0)), d, Vector((1, 0, 0)) - d * d.x, L, 0.25)
            else:
                hz = Vector((tang.x, tang.y, 0)).normalized() if tang.length > 0 else dirv
                d = (Matrix.Rotation(sg * rnd.uniform(0.7, 1.2), 3, 'Z') @ hz + up * rnd.uniform(0.05, 0.35)).normalized()
                leaf_mesh(lfb, p + up * 0.004, d, up.cross(d), L, 0.3)
    for k in range(18):                                   # full crown spilling out of the pot
        a = 2 * math.pi * k / 18 + rnd.uniform(-0.15, 0.15); rr = rnd.uniform(0.0, 0.045)
        p = Vector((px + rr * math.cos(a), py + rr * math.sin(a), zr - 0.01 + rnd.uniform(0, 0.03)))
        d = Vector((math.cos(a), math.sin(a), rnd.uniform(-0.15, 0.55))).normalized()
        leaf_mesh(lfb, p, d, up.cross(d).normalized() if abs(d.z) < 0.99 else Vector((1, 0, 0)), rnd.uniform(0.055, 0.08), 0.3)
    me = bpy.data.meshes.new('Kitchen_pothos_leaves'); lfb.to_mesh(me); lfb.free()
    ob = bpy.data.objects.new('Kitchen_pothos_leaves', me); ob.data.materials.append(M['pothos']); COL.objects.link(ob)
    for i, pts in enumerate(stems): k402.tube(f'Kitchen_pothos_vine{i}', [tuple(p) for p in pts], 0.0018, M['stem'], 1)

    # --- striped linen tea towel folded over the oven handle
    hy, hz, hr = YF + 0.072, 0.716, 0.0125 + 0.003
    prof = [(hy - 0.026, 0.46), (hy - 0.025, 0.54), (hy - 0.022, 0.62), (hy - 0.018, hz - 0.004)]
    prof += [(hy + hr * math.cos(math.radians(a)), hz + hr * math.sin(math.radians(a))) for a in range(170, -1, -20)]
    prof += [(hy + hr + 0.002, 0.66), (hy + hr + 0.006, 0.56), (hy + hr + 0.009, 0.46), (hy + hr + 0.011, 0.40)]
    cum = [0.0]
    for (y0, z0), (y1, z1) in zip(prof, prof[1:]): cum.append(cum[-1] + math.hypot(y1 - y0, z1 - z0))
    tx0, tx1, nx = RX0 + 0.26, RX0 + 0.47, 12
    bm = bmesh.new(); vl = bm.verts.layers.float.new('v'); grid = []
    for i in range(nx + 1):
        u = i / nx; x = tx0 + (tx1 - tx0) * u; row = []
        for j, (y, z) in enumerate(prof):
            sag = max(0.0, hz - z) / 0.33
            vv = bm.verts.new((x, y + 0.006 * sag * math.sin(u * 2 * math.pi * 1.5 + 0.7) * (1 if y > hy else 0.4), z - 0.008 * sag * (u - 0.5) ** 2))
            vv[vl] = cum[j] / cum[-1]; row.append(vv)
        grid.append(row)
    for i in range(nx):
        for j in range(len(prof) - 1):
            bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1])).smooth = True
    me = bpy.data.meshes.new('Kitchen_towel'); bm.to_mesh(me); bm.free()
    to = bpy.data.objects.new('Kitchen_towel', me); to.data.materials.append(M['towel']); COL.objects.link(to)
    so = to.modifiers.new('thick', 'SOLIDIFY'); so.thickness = 0.003; so.offset = 0


def washer_dryer(M, X0, X1, Y0, Y1, Z0, Z1):
    """Stacked 24-inch white front-loaders facing +y (dryer on top), round chrome-rimmed portholes, control strips with
    a display and a dial, a white drip tray on the floor (WASHER_DRYER_CLOSET panorama)."""
    cx = (X0 + X1) / 2; W = 0.60; Dp = 0.60; yf = Y1 - 0.01; y0 = yf - Dp
    body, trim, glass, dial, dark = MB(), MB(), MB(), MB(), MB()
    MB().box(cx - 0.36, cx + 0.36, Y0 - 0.02, Y1 + 0.06, 0.0, 0.012).done('WD_drip_tray', M['mat'], 0.004)
    for k, (z0, z1) in enumerate(((0.012, 0.855), (0.865, 1.70))):
        body.box(cx - W / 2, cx + W / 2, y0, yf, z0 + 0.008, z1)
        zc = z0 + (0.36 if k == 0 else 0.40); rr = 0.215
        trim.cyl((cx, yf + 0.012, zc), rr, 0.024, 'y', 48)                          # door ring
        glass.cyl((cx, yf + 0.026, zc), rr - 0.045, 0.006, 'y', 40)                 # glass
        dark.cyl((cx, yf + 0.020, zc), rr - 0.035, 0.006, 'y', 40)                  # seal
        trim.box(cx + rr - 0.03, cx + rr + 0.01, yf + 0.01, yf + 0.03, zc - 0.05, zc + 0.05)   # handle lip
        zp = z1 - 0.07                                                               # control strip
        dark.box(cx + 0.06, cx + 0.20, yf, yf + 0.003, zp - 0.022, zp + 0.022)      # display
        dial.cyl((cx - 0.02, yf + 0.012, zp), 0.028, 0.022, 'y', 32)
        dark.box(cx - W / 2 + 0.03, cx - 0.12, yf, yf + 0.004, zp - 0.022, zp + 0.022)   # detergent drawer
        body.box(cx - W / 2 + 0.032, cx - 0.122, yf + 0.004, yf + 0.010, zp - 0.020, zp + 0.020)
        dark.box(cx - W / 2, cx + W / 2, yf - 0.003, yf + 0.0005, z1 - 0.115, z1 - 0.112)   # panel seam
    body.box(cx - W / 2, cx + W / 2, y0, yf, 0.855, 0.865)                          # stacking kit
    body.done('WD_bodies', M['enamel_w'], 0.006)
    trim.done('WD_door_rings', M['steel'], 0.002); glass.done('WD_door_glass', M['door_glass'])
    dial.done('WD_dials', M['steel'], 0.002); dark.done('WD_dark_parts', M['grey'])
    k402.tube('WD_hose', [(cx - 0.2, y0, 0.3), (cx - 0.25, y0 - 0.05, 0.6), (cx - 0.22, Y0 - 0.01, 1.05)], 0.012, M['rubber'], 2)


def air_handler(M, X0, X1, Y0, Y1, Z0, Z1):
    """Vertical fan-coil in the mech closet, facing -x (the closet door): white enamel cabinet, louvred return grille at
    the bottom, screwed access panel, filter slot, insulated refrigerant lines and a condensate pipe going up."""
    body, dark, line = MB(), MB(), MB()
    body.box(X0 + 0.01, X1, Y0, Y1, 0.0, Z1)
    xf = X0 + 0.01
    body.box(xf - 0.006, xf, Y0 + 0.03, Y1 - 0.03, 0.75, Z1 - 0.06)                 # access panel
    for k in range(12): dark.box(xf - 0.004, xf, Y0 + 0.05, Y1 - 0.05, 0.12 + k * 0.045, 0.135 + k * 0.045)   # louvres
    dark.box(xf - 0.003, xf, Y0 + 0.02, Y1 - 0.02, 0.70, 0.715)                      # filter slot
    for y in (Y0 + 0.05, Y1 - 0.05):
        for z in (0.80, Z1 - 0.10): dark.cyl((xf - 0.007, y, z), 0.005, 0.003, 'x', 10)
    body.done('Mech_air_handler', M['enamel_w'], 0.004); dark.done('Mech_air_handler_grille', M['grey'])
    k402.tube('Mech_line_suction', [((X0 + X1) / 2, Y1 - 0.08, Z1), ((X0 + X1) / 2, Y1 - 0.08, 2.44)], 0.022, M['rubber'], 2)
    k402.tube('Mech_line_liquid', [((X0 + X1) / 2 + 0.06, Y1 - 0.08, Z1), ((X0 + X1) / 2 + 0.06, Y1 - 0.08, 2.44)], 0.006, M['copper'], 2)
    k402.tube('Mech_condensate', [(X1 - 0.05, Y0 + 0.08, 0.15), (X1 - 0.05, Y0 - 0.0, 0.15), (X1 - 0.05, Y0 - 0.0, 0.0)], 0.011, M['enamel_w'], 2)
