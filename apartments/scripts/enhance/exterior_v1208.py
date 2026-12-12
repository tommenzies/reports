"""Exterior layer for Verde #1208 (12th floor, about 36 m up, Mission Rock, Mission Bay SF).

What the panoramas show (LIVING_ROOM, WINDOW_1..WINDOW__5, BEDROOM_1/2, KITCHEN):
  * the straight "north" window (plan y 11.83, faces true SOUTH, WINDOW__4): a large surface car
    park filling the middle ground, a construction staging yard and a dirt site right below,
    Mission Bay office and residential blocks beyond, a few towers and Potrero Hill on the right;
  * the angled window (plan x 1.45-3.88, WINDOW_3): the waterfront street with low port sheds,
    a long pier with long sheds running out into the Bay, open water, ships on the horizon,
    cranes and a stack far down the shore;
  * the east windows on x 7.94 (face true WEST: WINDOW__5 in the lounge, WINDOW_2 in bedroom 2,
    WINDOW_1 in the primary): a close white terraced office building with planted terraces about
    50 m away across a paved plaza, the brick high-rise ("The Canyon") to its right (true north-
    west), brick mid-rises and a green podium roof below it, downtown far to the north-north-west.

Everything is built in plan coordinates (x = true west, y = true south, metres) under the empty
'ext_root' at the street (z = 0 is the street, ground_z below the floor).  The materials, mesh
builder and haze come from the 402 layer (enhance/exterior.py).  Things further than the
cameras' 1000 m clip are brought in to 850-940 m and scaled so their angular size is kept;
a ring at 938 m closes the gap between the water's edge and the horizon (2.3 degrees at 36 m).

Animated over ctx['frames'] at ctx['fps'], keyframes only: cars on the four streets round the car
park and on 3rd Street, two cars pulling into stalls, one driving out and one hunting for a space,
pedestrians and cyclists, a ferry, a tug and a launch with wakes and three sailboats on the Bay, a ship
under way on the horizon, gulls, drifting and morphing clouds, rippling water.  Hides the spec's 'ground'; nothing else original is touched."""
import bpy, math, random
from mathutils import Vector
from enhance import util
from enhance import exterior as E
from enhance.exterior import G, MB, plain, foliage, finish, sky_color, linearize, ico, cylv, NEAR_D

EYE = 37.6        # eye height above the street
WZ = -1.8         # water level
SHORE = -135.0    # waterfront (plan x) south to y 420, then trending east
MID_D = 5500.0
FAR_D = 1500.0
CP = dict(x0=-100.0, x1=95.0, y0=76.0, mod=18.0, n=8, aisle_x=(-22.0, -15.0))   # car park


def shore_x(y):
    return SHORE if y < 420 else SHORE - (y - 420) * 0.5

def on_land(x, y, m=0.0):
    return x > shore_x(y) + m

def obj(name, data, loc=(0, 0, 0), rot=0.0):
    return E.obj(name, data, loc, rot)


# ---------------------------------------------------------------- extra materials
def facade(name, walls, glass, bay=1.6, floor=3.2, wx=(0.12, 0.88), wz=(0.22, 0.92), D=NEAR_D, roof=(0.25, 0.25, 0.24),
           spandrel=None, blinds=(0.3, 0.3, 0.29), blind_p=0.12):
    """The 402 facade (enhance/exterior.py) with the share and shade of lowered blinds adjustable."""
    key_ = ('fac_' + name, D)
    if key_ in E.MATS: return E.MATS[key_]
    m = bpy.data.materials.new('ext_fac_' + name); g = G(m)
    tc = g.n('ShaderNodeTexCoord'); oi = g.n('ShaderNodeObjectInfo')
    at = g.n('ShaderNodeAttribute', attribute_type='OBJECT', attribute_name='ext_k')
    k = g.m('MAXIMUM', at.outputs['Fac'], 0.05)
    x, y, z = g.xyz(tc.outputs['Object'])
    h = g.m('MULTIPLY', g.m('ADD', x, y), k); zz = g.m('MULTIPLY', z, k)
    hu = g.m('DIVIDE', h, bay); zu = g.m('DIVIDE', zz, floor)
    fu = g.m('FRACT', hu); fz = g.m('FRACT', zu)
    win = g.m('MULTIPLY', g.band(fu, *wx), g.band(fz, *wz))
    geo = g.n('ShaderNodeNewGeometry')
    top = g.m('GREATER_THAN', g.m('ABSOLUTE', g.xyz(geo.outputs['Normal'])[2]), 0.6)
    win = g.m('MULTIPLY', win, g.m('SUBTRACT', 1.0, top))
    cell = g.n('ShaderNodeCombineXYZ'); g.set(cell.inputs[0], g.m('FLOOR', hu)); g.set(cell.inputs[1], g.m('FLOOR', zu))
    g.set(cell.inputs[2], g.m('MULTIPLY', oi.outputs['Random'], 91.0))
    wn = g.n('ShaderNodeTexWhiteNoise', noise_dimensions='3D'); g.set(wn.inputs['Vector'], cell.outputs[0])
    r = wn.outputs['Value']
    gc = g.mix(r, glass[0], glass[1])
    gc = g.mix(g.m('GREATER_THAN', r, 1.0 - blind_p), gc, blinds)
    wc = g.mix(oi.outputs['Random'], walls[0], walls[1])
    if spandrel: wc = g.mix(g.band(fz, 0.0, wz[0]), wc, spandrel)
    wc = g.mix(top, wc, roof)
    col = g.mix(win, wc, gc)
    rough = g.fmix(win, 0.75, 0.1)
    b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': rough, 'Specular IOR Level': g.fmix(win, 0.3, 1.0)})
    finish(g, b.outputs[0], D)
    m.diffuse_color = (*walls[0], 1)
    E.MATS[key_] = m; return m

def water_mat(fps, nf):
    """Bay water: glossy, animated ripples and wind patches, hazing out with distance."""
    m = bpy.data.materials.new('ext_bay'); g = G(m)
    tc = g.n('ShaderNodeTexCoord')
    mp = g.n('ShaderNodeMapping', {'Vector': tc.outputs['Object']})
    mp.inputs['Scale'].default_value = (0.8, 0.8, 1.0)
    n1 = g.n('ShaderNodeTexNoise', {'Vector': mp.outputs[0], 'Scale': 0.55, 'Detail': 4.0, 'Roughness': 0.55}, noise_dimensions='4D')
    n2 = g.n('ShaderNodeTexNoise', {'Vector': mp.outputs[0], 'Scale': 2.2, 'Detail': 2.0}, noise_dimensions='4D')
    hgt = g.m('ADD', n1.outputs['Fac'], g.m('MULTIPLY', n2.outputs['Fac'], 0.35))
    patch = g.n('ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': 0.006, 'Detail': 2.0}, noise_dimensions='4D')
    pf = g.n('ShaderNodeMapRange', {'Value': patch.outputs['Fac'], 'From Min': 0.42, 'From Max': 0.62, 'To Min': 0.0, 'To Max': 1.0})
    bump = g.n('ShaderNodeBump', {'Height': hgt, 'Strength': g.fmix(pf.outputs[0], 0.3, 0.5), 'Distance': 0.4})
    rough = g.fmix(pf.outputs[0], 0.07, 0.16)
    col = g.mix(pf.outputs[0], (0.006, 0.05, 0.075), (0.01, 0.06, 0.085))
    b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': rough, 'IOR': 1.33, 'Normal': bump.outputs[0]})
    finish(g, b.outputs[0], 6000.0, hmax=0.3)
    T = nf / fps
    for n, rate in ((n1, 0.3), (n2, 0.8), (patch, 0.03)):
        w = n.inputs['W']; w.default_value = 0.0; w.keyframe_insert('default_value', frame=1)
        w.default_value = rate * T; w.keyframe_insert('default_value', frame=nf)
    loc = mp.inputs['Location']
    loc.default_value = (0, 0, 0); loc.keyframe_insert('default_value', frame=1)
    loc.default_value = (0.35 * T, 0.2 * T, 0); loc.keyframe_insert('default_value', frame=nf)   # wind from the west
    linearize(m.node_tree)
    return m

def horizon_mat():
    """Ring between the water's edge and the horizon: sea at grazing angles, darker than the sky."""
    m = bpy.data.materials.new('ext_horizon'); g = G(m)
    tc = g.n('ShaderNodeTexCoord'); z = g.xyz(tc.outputs['Object'])[2]
    f = g.n('ShaderNodeMapRange', {'Value': z, 'From Min': WZ, 'From Max': EYE, 'To Min': 0.0, 'To Max': 1.0})
    sky = sky_color(g)
    tint = g.n('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); tint.inputs[0].default_value = 1.0
    g.set(tint.inputs[6], sky); g.set(tint.inputs[7], (0.3, 0.52, 0.75))
    c = g.mix(g.m('POWER', f.outputs[0], 3.0), tint.outputs[2], sky)
    em = g.n('ShaderNodeEmission', {'Color': c, 'Strength': E.SKY['strength']})
    g.n('ShaderNodeOutputMaterial', {'Surface': em})
    return m

def carpark_mat():
    """Pale asphalt with painted stall lines, double-loaded rows along x (object coords)."""
    m = bpy.data.materials.new('ext_carpark'); g = G(m)
    tc = g.n('ShaderNodeTexCoord'); x, y, _ = g.xyz(tc.outputs['Object'])
    v = g.m('SUBTRACT', y, CP['y0']); fv = g.m('FRACT', g.m('DIVIDE', v, CP['mod'])); mv = g.m('MULTIPLY', fv, CP['mod'])
    stall = g.m('MAXIMUM', g.m('LESS_THAN', mv, 5.5), g.m('GREATER_THAN', mv, 12.5))
    fx = g.m('FRACT', g.m('DIVIDE', g.m('SUBTRACT', x, CP['x0']), 2.7))
    tick = g.m('MULTIPLY', g.m('LESS_THAN', fx, 0.045), stall)
    back = g.m('LESS_THAN', g.m('ABSOLUTE', g.m('SUBTRACT', mv, 0.0)), 0.06)
    ax0, ax1 = CP['aisle_x']
    inaisle = g.band(x, ax0, ax1)
    line = g.m('MULTIPLY', g.m('MAXIMUM', tick, back), g.m('SUBTRACT', 1.0, inaisle))
    nz = g.n('ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': 0.08, 'Detail': 4.0})
    nz2 = g.n('ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': 1.3, 'Detail': 2.0})
    c = g.mix(nz.outputs['Fac'], (0.075, 0.072, 0.066), (0.11, 0.105, 0.095))
    c = g.mix(g.m('MULTIPLY', nz2.outputs['Fac'], 0.4), c, (0.06, 0.058, 0.055))
    stain = g.m('MULTIPLY', g.m('LESS_THAN', g.m('ABSOLUTE', g.m('SUBTRACT', mv, 2.7)), 1.0), g.m('SUBTRACT', 1.0, inaisle))
    c = g.mix(g.m('MULTIPLY', stain, 0.25), c, (0.04, 0.04, 0.04))      # oil stains under parked cars
    c = g.mix(g.m('MULTIPLY', line, 0.85), c, (0.30, 0.20, 0.07))
    b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': 0.85})
    finish(g, b.outputs[0])
    return m

def dirt_mat():
    m = bpy.data.materials.new('ext_dirt'); g = G(m)
    tc = g.n('ShaderNodeTexCoord')
    n1 = g.n('ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': 0.12, 'Detail': 5.0})
    n2 = g.n('ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': 1.5, 'Detail': 3.0})
    c = g.mix(n1.outputs['Fac'], (0.13, 0.10, 0.07), (0.20, 0.16, 0.11))
    c = g.mix(g.m('MULTIPLY', n2.outputs['Fac'], 0.5), c, (0.09, 0.07, 0.05))
    bump = g.n('ShaderNodeBump', {'Height': n2.outputs['Fac'], 'Strength': 0.4, 'Distance': 0.3})
    b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': 0.95, 'Normal': bump.outputs[0]})
    finish(g, b.outputs[0])
    return m

def roof_ribs(name, col, D=NEAR_D, pitch=1.2):
    """Corrugated shed roof / wall: stripes along x (object coords)."""
    key_ = ('ribs_' + name, D)
    if key_ in E.MATS: return E.MATS[key_]
    m = bpy.data.materials.new('ext_' + name); g = G(m)
    tc = g.n('ShaderNodeTexCoord'); x, y, z = g.xyz(tc.outputs['Object'])
    geo = g.n('ShaderNodeNewGeometry'); top = g.m('GREATER_THAN', g.m('ABSOLUTE', g.xyz(geo.outputs['Normal'])[2]), 0.6)
    s = g.m('LESS_THAN', g.m('FRACT', g.m('DIVIDE', y, pitch)), 0.5)
    # walls: roller-door bays every 12 m along x with dark openings
    bay = g.m('MULTIPLY', g.band(g.m('FRACT', g.m('DIVIDE', g.m('ADD', x, y), 12.0)), 0.3, 0.7), g.m('LESS_THAN', z, 5.5))
    c = g.mix(g.m('MULTIPLY', s, 0.5), col, tuple(v * 0.8 for v in col))
    c = g.mix(g.m('MULTIPLY', bay, g.m('SUBTRACT', 1.0, top)), g.mix(top, tuple(v * 0.92 for v in col), c), (0.05, 0.05, 0.05))
    c = g.mix(top, g.mix(bay, col, (0.06, 0.06, 0.06)), c)
    b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': 0.6})
    finish(g, b.outputs[0], D)
    E.MATS[key_] = m; return m

def hills_mat(D=1600.0):
    """Hillside covered in houses: muted ground with a scatter of pale roofs and walls."""
    m = bpy.data.materials.new('ext_hills_v1208'); g = G(m)
    tc = g.n('ShaderNodeTexCoord')
    vo = g.n('ShaderNodeTexVoronoi', {'Vector': tc.outputs['Object'], 'Scale': 0.9})
    nz = g.n('ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': 0.04, 'Detail': 3.0})
    c = g.mix(nz.outputs['Fac'], (0.07, 0.075, 0.05), (0.12, 0.12, 0.09))
    house = g.m('GREATER_THAN', g.xyz(vo.outputs['Color'])[0], 0.35)
    hc = g.mix(g.xyz(vo.outputs['Color'])[1], (0.22, 0.21, 0.19), (0.32, 0.30, 0.27))
    c = g.mix(g.m('MULTIPLY', house, nz.outputs['Fac']), c, hc)
    b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': 1.0})
    finish(g, b.outputs[0], D, hmin=0.25)
    return m


# ---------------------------------------------------------------- helpers
def tbox(mb, cx, cy, hd, x0, y0, z0, x1, y1, z1, mi=0, top=True):
    """Box with local extents (x along heading hd in degrees) placed at cx, cy."""
    c, s = math.cos(math.radians(hd)), math.sin(math.radians(hd))
    P = [(cx + x * c - y * s, cy + x * s + y * c) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    mb.prism(P, z0, z1, mi, top)

def gable(mb, x0, x1, y0, y1, z0, z1, mi=0):
    """Pitched roof along x over a box from y0 to y1 (eaves z0, ridge z1)."""
    ym = (y0 + y1) / 2
    mb.quad([(x0, y0, z0), (x1, y0, z0), (x1, ym, z1), (x0, ym, z1)], mi)
    mb.quad([(x1, y1, z0), (x0, y1, z0), (x0, ym, z1), (x1, ym, z1)], mi)
    mb.quad([(x0, y1, z0), (x0, y0, z0), (x0, ym, z1)], mi); mb.quad([(x1, y0, z0), (x1, y1, z0), (x1, ym, z1)], mi)

def car_into(mb, cx, cy, hd, kind, mi_body, mi_glass, mi_tyre, wheels=True):
    L, W = {'car': (4.5, 1.8), 'suv': (4.9, 1.95), 'van': (5.6, 2.0), 'pickup': (5.6, 2.0), 'bus': (12.0, 2.55), 'truck': (8.5, 2.5)}[kind]
    if kind == 'bus':
        tbox(mb, cx, cy, hd, -L / 2, -W / 2, 0.35, L / 2, W / 2, 1.3, mi_body)
        tbox(mb, cx, cy, hd, -L / 2 + 0.1, -W / 2 + 0.01, 1.3, L / 2 - 0.1, W / 2 - 0.01, 2.3, mi_glass, top=False)
        tbox(mb, cx, cy, hd, -L / 2, -W / 2, 2.3, L / 2, W / 2, 3.1, mi_body)
    elif kind == 'truck':
        tbox(mb, cx, cy, hd, L / 2 - 2.2, -W / 2, 0.5, L / 2, W / 2, 1.6, mi_body)
        tbox(mb, cx, cy, hd, L / 2 - 2.0, -W / 2 + 0.05, 1.6, L / 2 - 0.2, W / 2 - 0.05, 2.5, mi_glass, top=False)
        tbox(mb, cx, cy, hd, L / 2 - 2.0, -W / 2 + 0.05, 2.5, L / 2 - 0.2, W / 2 - 0.05, 2.6, mi_body)
        tbox(mb, cx, cy, hd, -L / 2, -W / 2, 0.6, L / 2 - 2.4, W / 2, 3.4, 0)
    else:
        Hb = {'car': 0.82, 'suv': 1.0, 'van': 1.05, 'pickup': 1.0}[kind]
        tbox(mb, cx, cy, hd, -L / 2, -W / 2, 0.28, L / 2, W / 2, Hb, mi_body)
        if kind == 'van':
            tbox(mb, cx, cy, hd, -L / 2 + 0.1, -W / 2 + 0.06, Hb, L / 2 - 0.9, W / 2 - 0.06, Hb + 0.95, mi_glass, top=False)
            tbox(mb, cx, cy, hd, -L / 2 + 0.1, -W / 2 + 0.06, Hb + 0.95, L / 2 - 0.9, W / 2 - 0.06, Hb + 1.0, mi_body)
        elif kind == 'pickup':
            tbox(mb, cx, cy, hd, -0.2, -W / 2 + 0.08, Hb, 1.4, W / 2 - 0.08, Hb + 0.75, mi_glass, top=False)
            tbox(mb, cx, cy, hd, -0.2, -W / 2 + 0.08, Hb + 0.75, 1.4, W / 2 - 0.08, Hb + 0.8, mi_body)
            tbox(mb, cx, cy, hd, -L / 2, -W / 2, Hb, -0.4, -W / 2 + 0.1, Hb + 0.35, mi_body, top=True)
            tbox(mb, cx, cy, hd, -L / 2, W / 2 - 0.1, Hb, -0.4, W / 2, Hb + 0.35, mi_body, top=True)
        else:
            ch = 0.55 if kind == 'car' else 0.7
            tbox(mb, cx, cy, hd, -L * 0.3, -W / 2 + 0.08, Hb, L * 0.17, W / 2 - 0.08, Hb + ch, mi_glass, top=False)
            tbox(mb, cx, cy, hd, -L * 0.28, -W / 2 + 0.12, Hb + ch, L * 0.12, W / 2 - 0.12, Hb + ch + 0.04, mi_body)
    if wheels:
        tbox(mb, cx, cy, hd, -L / 2 + 0.3, -W / 2 + 0.05, 0.0, L / 2 - 0.3, W / 2 - 0.05, 0.4, mi_tyre, top=False)

def keyframe_hide(o, vis, nf):
    if not any(vis): o.hide_render = True; return False
    for f in range(1, nf + 1):
        if f == 1 or vis[f - 1] != vis[f - 2]:
            o.hide_render = not vis[f - 1]; o.keyframe_insert('hide_render', frame=f)
    return True

def rounded(pts, r):
    """Polyline with circular-ish fillets at the interior corners, sampled every ~0.5 m."""
    P = [Vector((x, y)) for x, y in pts]
    out = [P[0]]
    for i in range(1, len(P) - 1):
        a, b, c = P[i - 1], P[i], P[i + 1]
        d1, d2 = (b - a).normalized(), (c - b).normalized()
        rr = min(r, (b - a).length * 0.45, (c - b).length * 0.45)
        p0, p1 = b - d1 * rr, b + d2 * rr
        out.append(p0)
        for k in range(1, 8):
            t = k / 8; out.append((1 - t) ** 2 * p0 + 2 * (1 - t) * t * b + t * t * p1)
        out.append(p1)
    out.append(P[-1])
    dense = [out[0]]
    for a, b in zip(out, out[1:]):
        n = max(1, int((b - a).length / 0.5))
        dense += [a + (b - a) * (k / n) for k in range(1, n + 1)]
    return dense

def drive(o, pts, speeds, fps, nf, z=0.0, r=6.0, accel=1.6, step=2, start_v=None):
    """Keyframe o along a rounded polyline from frame 1. speeds[i]: target speed on leg i (m/s);
    slows for the bends and comes to rest at the last point."""
    dense = rounded(pts, r)
    cum = [0.0]
    for a, b in zip(dense, dense[1:]): cum.append(cum[-1] + (b - a).length)
    Ltot = cum[-1]
    # leg index of every dense point (by nearest original corner passed)
    legs = []; P = [Vector(p) for p in pts]; seg_end = [0.0]
    for a, b in zip(P, P[1:]): seg_end.append(seg_end[-1] + (b - a).length)
    scale = Ltot / seg_end[-1]
    for s in cum:
        i = 0
        while i < len(speeds) - 1 and s > seg_end[i + 1] * scale: i += 1
        legs.append(i)
    v = [speeds[legs[k]] for k in range(len(cum))]
    for _ in range(2):   # limit by deceleration into slower legs and the stop, and acceleration out
        for k in range(len(cum) - 2, -1, -1):
            v[k] = min(v[k], math.sqrt(v[k + 1] ** 2 + 2 * accel * (cum[k + 1] - cum[k])))
        v[-1] = 0.0
        for k in range(len(cum) - 2, -1, -1):
            v[k] = min(v[k], math.sqrt(v[k + 1] ** 2 + 2 * accel * (cum[k + 1] - cum[k])))
        if start_v is None: continue
        v[0] = min(v[0], start_v)
        for k in range(1, len(cum)):
            v[k] = min(v[k], math.sqrt(v[k - 1] ** 2 + 2 * accel * (cum[k] - cum[k - 1])))
    t = [0.0]
    for k in range(1, len(cum)):
        vm = max(0.25, 0.5 * (v[k] + v[k - 1])); t.append(t[-1] + (cum[k] - cum[k - 1]) / vm)
    prev = None; j = 0
    for f in list(range(1, nf + 1, step)) + [nf]:
        tt = (f - 1) / fps
        while j < len(t) - 2 and t[j + 1] < tt: j += 1
        if tt >= t[-1]: p = dense[-1]; dv = dense[-1] - dense[-2]
        else:
            u = (tt - t[j]) / max(1e-6, t[j + 1] - t[j]); p = dense[j] + (dense[j + 1] - dense[j]) * u
            dv = dense[min(j + 2, len(dense) - 1)] - dense[max(j - 1, 0)]
        hd = math.atan2(dv.y, dv.x)
        if prev is not None: hd = prev + (hd - prev + math.pi) % (2 * math.pi) - math.pi
        prev = hd
        o.location = (p.x, p.y, z); o.rotation_euler = (0, 0, hd)
        o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
    for fc in E.fcurves(o):
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
    return t[-1]


# ---------------------------------------------------------------- ground, streets, water
def ground(fps, nf):
    mb = MB(); n = 120
    mb.quad([(945 * math.cos(2 * math.pi * i / n), 945 * math.sin(2 * math.pi * i / n), WZ) for i in range(n)])
    o = mb.build('ext_water', [water_mat(fps, nf)])
    # horizon ring (sea at grazing angles; on the land side it is hidden by the hills)
    mb = MB(); n = 96
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        mb.quad([(938 * math.cos(a0), 938 * math.sin(a0), WZ - 0.5), (938 * math.cos(a1), 938 * math.sin(a1), WZ - 0.5),
                 (938 * math.cos(a1), 938 * math.sin(a1), EYE + 0.3), (938 * math.cos(a0), 938 * math.sin(a0), EYE + 0.3)])
    o = mb.build('ext_horizon', [horizon_mat()]); o.visible_shadow = False; o.visible_diffuse = False; o.visible_glossy = False
    land = plain('land', (0.07, 0.07, 0.065), 0.9, noise=0.3, nscale=0.03, D=MID_D)
    sea = plain('seawall', (0.15, 0.145, 0.13), 0.9, noise=0.3, nscale=0.6)
    mb = MB()
    ys = [-945, -400, 0, 420, 700, 945]
    edge = [(shore_x(y), y) for y in ys]
    mb.quad([(945, -945, 0)] + [(945, 945, 0)] + [(x, y, 0) for x, y in reversed(edge)])
    mb.build('ext_land', [land], loc=(0, 0, -0.03))
    mb = MB()
    for (xa, ya), (xb, yb) in zip(edge, edge[1:]):
        mb.quad([(xa, ya, 0.0), (xb, yb, 0.0), (xb, yb, WZ - 0.6), (xa, ya, WZ - 0.6)])
    mb.build('ext_seawall', [sea])

def streets():
    asph = plain('asphalt', (0.035, 0.035, 0.038), 0.9, noise=0.25, nscale=0.5)
    walk = plain('sidewalk', (0.13, 0.125, 0.115), 0.85, noise=0.15, nscale=0.3)
    lane = plain('lanepaint', (0.4, 0.4, 0.38), 0.7)
    plaza = plain('plaza_v1208', (0.17, 0.165, 0.155), 0.8, noise=0.12, nscale=0.25)
    gravel = plain('yard', (0.11, 0.105, 0.095), 0.95, noise=0.3, nscale=0.4)
    mb = MB()
    R = [  # (x0, y0, x1, y1, material index)
        (-122, -900, -104, 900, 0),        # Terry Francois Blvd (waterfront)
        (-104, 62, 400, 74, 0),            # Mission Rock St
        (98, 74, 114, 900, 0),             # street west of the car park
        (-104, 222, 900, 236, 0),          # cross street south of the car park
        (56, -45, 400, -33, 0),            # street between the office and the tower
        (150, -900, 172, 900, 0),          # 3rd Street
        (-104, -900, -98, 900, 1),         # sidewalks
        (-134, -900, -122, 900, 1),        # waterfront promenade
        (-98, 59, 400, 62, 1), (-98, 74, 98, 76, 1), (95, 76, 98, 222, 1),
        (114, 74, 118, 900, 1), (-98, 220, 98, 222, 1), (-98, 236, 900, 239, 1),
        (146, -900, 150, 900, 1), (172, -900, 176, 900, 1),
        (8.4, -6, 60, 47, 2),              # plaza between the building and the office
        (36, 47, 60, 59, 5),               # planted strip along Mission Rock St
        (-60, 14, 12, 59, 3),              # construction staging yard
    ]
    for x0, y0, x1, y1, mi in R:
        z = 0.01 if mi == 0 else 0.02
        mb.quad([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], mi)
    # lane lines (dashed centre lines)
    for y in range(-890, 900, 9): mb.quad([(-113.1, y, 0.015), (-112.9, y, 0.015), (-112.9, y + 4, 0.015), (-113.1, y + 4, 0.015)], 4)
    for x in range(-100, 400, 9): mb.quad([(x, 67.9, 0.015), (x + 4, 67.9, 0.015), (x + 4, 68.1, 0.015), (x, 68.1, 0.015)], 4)
    for y in range(80, 900, 9): mb.quad([(105.9, y, 0.015), (106.1, y, 0.015), (106.1, y + 4, 0.015), (105.9, y + 4, 0.015)], 4)
    for x in range(-100, 900, 9): mb.quad([(x, 228.9, 0.015), (x + 4, 228.9, 0.015), (x + 4, 229.1, 0.015), (x, 229.1, 0.015)], 4)
    for y in range(-890, 900, 9): mb.quad([(160.8, y, 0.015), (161.2, y, 0.015), (161.2, y + 4, 0.015), (160.8, y + 4, 0.015)], 4)
    mb.build('ext_streets', [asph, walk, plaza, gravel, lane, plain('lawn', (0.03, 0.05, 0.018), 1.0, noise=0.35, nscale=0.15)])
    # car park
    mb = MB(); mb.quad([(CP['x0'], CP['y0'], 0.012), (CP['x1'], CP['y0'], 0.012), (CP['x1'], 220, 0.012), (CP['x0'], 220, 0.012)])
    mb.build('ext_carpark', [carpark_mat()])
    # dirt site
    mb = MB(); mb.quad([(12, 14, 0.03), (36, 14, 0.03), (36, 59, 0.03), (12, 59, 0.03)])
    for i, (x, y, r, h) in enumerate(((22, 30, 6, 2.2), (28, 44, 4, 1.4), (18, 50, 3.5, 1.0))):   # spoil heaps
        b = len(mb.v); n = 10
        mb.v += [(x + r * math.cos(2 * math.pi * k / n), y + r * 0.8 * math.sin(2 * math.pi * k / n), 0.0) for k in range(n)] + [(x, y, h)]
        for k in range(n): mb.face([b + k, b + (k + 1) % n, b + n])
    mb.build('ext_dirt', [dirt_mat()])

def street_furniture():
    """Light poles round the car park and along the streets, car-park fence and kerbs."""
    pole = plain('pole_v1208', (0.25, 0.25, 0.24), 0.5, metal=0.4)
    head = plain('lamphead', (0.5, 0.5, 0.48), 0.4)
    fence = plain('fence', (0.03, 0.06, 0.04), 0.8)
    mb = MB(); hm = MB()
    for k in range(1, CP['n']):
        y = CP['y0'] + CP['mod'] * k
        for x in range(-85, 95, 32):
            cylv(mb, x, y, 0, 9.0, 0.12, 6, 0, r1=0.08)
            hm.box(x - 0.9, y - 0.2, 9.0, x + 0.9, y + 0.2, 9.25)
    for y in range(-300, 700, 32):
        for x in (-99.2, -122.8):
            cylv(mb, x, y, 0, 8.0, 0.1, 6, 0, r1=0.07); hm.box(x - 0.3, y - 0.2, 8.0, x + 0.3, y + 0.2, 8.2)
    for y in range(80, 700, 30):
        cylv(mb, 106, y, 0, 9.0, 0.12, 6, 0, r1=0.08); hm.box(104.8, y - 0.2, 9.0, 107.2, y + 0.2, 9.25)
    for x in range(-90, 400, 30):
        cylv(mb, x, 60.5, 0, 7.0, 0.1, 6, 0, r1=0.07); hm.box(x - 0.2, 60.3, 7.0, x + 0.2, 61.4, 7.2)
    for x, y in ((40, 0), (54, 12), (40, 24), (54, 36), (20, 8), (30, -2), (44, 44)):   # plaza lamps
        cylv(mb, x, y, 0, 5.0, 0.07, 6, 0); hm.box(x - 0.15, y - 0.15, 5.0, x + 0.15, y + 0.15, 5.4)
    mb.build('ext_poles', [pole]); hm.build('ext_lampheads', [head])
    # site fences: yard and dirt site (green screen), car park edge kerb
    mb = MB()
    for (xa, ya), (xb, yb) in (((-60, 59), (12, 59)), ((12, 59), (36, 59)), ((12, 14), (12, 59)), ((36, 14), (36, 59)), ((-60, 14), (-60, 59)),
                               ((12, 14), (36, 14))):
        mb.quad([(xa, ya, 0), (xb, yb, 0), (xb, yb, 2.0), (xa, ya, 2.0)])
    mb.build('ext_fence', [fence])


# ---------------------------------------------------------------- the car park and the yard
def parked_cars(reserved):
    rnd = random.Random(12)
    cols = [(0.55, 0.55, 0.54), (0.03, 0.03, 0.035), (0.28, 0.29, 0.30), (0.42, 0.04, 0.03), (0.62, 0.62, 0.6),
            (0.05, 0.09, 0.2), (0.16, 0.16, 0.17), (0.66, 0.66, 0.64), (0.6, 0.6, 0.6), (0.4, 0.41, 0.42)]
    bodies = [plain(f'pcar{i}', c, 0.3, spec=0.7) for i, c in enumerate(cols)]
    glassm = plain('carglass', (0.01, 0.012, 0.015), 0.1, spec=0.9); tyre = plain('tyre', (0.015, 0.015, 0.015), 0.8)
    mb = MB(); NB = len(bodies); count = 0
    ax0, ax1 = CP['aisle_x']
    for k in range(CP['n']):
        for row, (ya, yb) in enumerate(((0, 5.5), (12.5, 18))):
            y0 = CP['y0'] + CP['mod'] * k + ya
            nx = int((CP['x1'] - CP['x0']) / 2.7)
            for i in range(nx):
                x = CP['x0'] + 2.7 * (i + 0.5)
                if ax0 - 1 < x < ax1 + 1 or x > CP['x1'] - 1.5: continue
                if (k, row, i) in reserved: continue
                fill = 0.86 - 0.3 * (x - CP['x0']) / (CP['x1'] - CP['x0']) - 0.04 * k
                if rnd.random() > fill: continue
                kind = rnd.choices(['car', 'suv', 'van', 'pickup'], [0.55, 0.32, 0.06, 0.07])[0]
                L = 4.5 if kind == 'car' else 4.9 if kind == 'suv' else 5.6
                nose_in = rnd.random() < 0.8
                hd = (90 if row == 0 else -90) if nose_in else (-90 if row == 0 else 90)
                # cars sit against the back line of their stall
                yc = y0 + 2.75 + rnd.uniform(-0.25, 0.25)
                car_into(mb, x + rnd.uniform(-0.15, 0.15), yc, hd + rnd.uniform(-3, 3), kind,
                         rnd.choices(range(NB), [3, 3, 2, 1, 3, 1, 2, 2, 2, 2])[0], NB, NB + 1, wheels=False)
                count += 1
    mb.build('ext_parked_cars', bodies + [glassm, tyre])
    return count

def slot(k, row, i):
    """Centre of car-park stall (module k, row 0 north/1 south, column i)."""
    return CP['x0'] + 2.7 * (i + 0.5), CP['y0'] + CP['mod'] * k + (2.75 if row == 0 else 15.25)

def construction_yard():
    rnd = random.Random(31)
    cont = [plain('cont0', (0.45, 0.45, 0.43), 0.6), plain('cont1', (0.05, 0.12, 0.08), 0.6), plain('cont2', (0.3, 0.31, 0.3), 0.6),
            plain('cont3', (0.05, 0.08, 0.16), 0.6), plain('cont4', (0.3, 0.1, 0.04), 0.6)]
    pal = [plain('pallet_w', (0.5, 0.5, 0.48), 0.7), plain('pallet_wood', (0.22, 0.15, 0.08), 0.8), plain('wrap', (0.6, 0.6, 0.58), 0.4),
           plain('steelbundle', (0.2, 0.21, 0.22), 0.5, metal=0.5)]
    mb = MB()
    # containers and site trailers along the yard's north edge and in rows
    for i, (x, y, rot) in enumerate(((-52, 20, 0), (-44, 20, 0), (-30, 18, 90), (-12, 20, 0), (-2, 21, 0), (-56, 50, 90), (-20, 54, 0),
                                     (4, 46, 90), (-38, 36, 0), (-8, 34, 90))):
        L = 6.1 if i % 3 else 12.2
        tbox(mb, x, y, rot, -L / 2, -1.22, 0, L / 2, 1.22, 2.6, i % len(cont))
        if i in (1, 3): tbox(mb, x, y, rot, -L / 2, -1.22, 2.6, L / 2, 1.22, 5.2, (i + 2) % len(cont))
    o = mb.build('ext_containers', cont)
    mb = MB()
    for _ in range(170):   # pallets and wrapped material in loose rows
        x = rnd.uniform(-56, 9); y = rnd.uniform(25, 57)
        if abs(x + 30) < 4 or abs(y - 44) < 2.5: continue
        w, d, h = rnd.uniform(1.0, 2.6), rnd.uniform(1.0, 1.4), rnd.uniform(0.5, 1.8)
        tbox(mb, x, y, rnd.choice((0, 90)) + rnd.uniform(-4, 4), -w / 2, -d / 2, 0, w / 2, d / 2, h, rnd.choices(range(4), [4, 2, 3, 1])[0])
    for _ in range(14):   # long bundles of steel and lumber
        x = rnd.uniform(-50, 5); y = rnd.uniform(26, 56)
        tbox(mb, x, y, rnd.uniform(-5, 5), -4.5, -0.5, 0, 4.5, 0.5, 0.6, 3 if rnd.random() < 0.5 else 1)
    mb.build('ext_materials', pal)
    # telehandler and a pickup on the dirt site, a forklift in the yard
    yel = plain('machine', (0.45, 0.3, 0.02), 0.5); dark = plain('machine_dk', (0.03, 0.03, 0.03), 0.6)
    mb = MB()
    tbox(mb, 27, 22, 25, -2.6, -1.1, 0.4, 2.6, 1.1, 1.6, 0); tbox(mb, 27, 22, 25, -1.8, 0.1, 1.6, -0.2, 1.1, 2.8, 1)
    tbox(mb, 27, 22, 25, -1.0, -0.3, 1.8, 6.0, 0.3, 2.3, 0)
    tbox(mb, 27, 22, 25, -2.4, -1.15, 0, 2.4, 1.15, 0.8, 1, top=False)
    tbox(mb, -28, 44, 90, -1.2, -0.6, 0, 1.2, 0.6, 1.3, 0); tbox(mb, -28, 44, 90, 1.2, -0.5, 0, 2.0, 0.5, 2.6, 1)
    mb.build('ext_machines', [yel, dark])
    gl = plain('carglass', (0.01, 0.012, 0.015), 0.1, spec=0.9); ty = plain('tyre', (0.015, 0.015, 0.015), 0.8)
    mb = MB(); car_into(mb, 30, 52, -15, 'pickup', 0, 1, 2); car_into(mb, -48, 30, 0, 'pickup', 3, 1, 2)
    mb.build('ext_site_trucks', [plain('pcar7', (0.66, 0.66, 0.64), 0.3, spec=0.7), gl, ty, plain('pcar2', (0.28, 0.29, 0.30), 0.3, spec=0.7)])


# ---------------------------------------------------------------- buildings
def office():
    """Close white terraced office across the plaza (front face x = 60, facing the unit)."""
    white = facade('office_w', ((0.22, 0.22, 0.215), (0.235, 0.235, 0.23)), ((0.015, 0.03, 0.05), (0.05, 0.08, 0.12)),
                   bay=3.0, floor=4.2, wx=(0.13, 0.87), wz=(0.17, 0.8), roof=(0.16, 0.16, 0.155))
    loggia = facade('office_loggia', ((0.10, 0.07, 0.05), (0.12, 0.08, 0.055)), ((0.04, 0.03, 0.025), (0.07, 0.05, 0.04)),
                    bay=1.5, floor=4.2, wx=(0.05, 0.95), wz=(0.05, 0.97), roof=(0.2, 0.2, 0.19))
    shop = facade('office_shop', ((0.25, 0.25, 0.24), (0.27, 0.27, 0.26)), ((0.03, 0.035, 0.04), (0.05, 0.06, 0.07)),
                  bay=3.0, floor=5.0, wx=(0.06, 0.94), wz=(0.05, 0.9))
    screen = roof_ribs('office_screen', (0.17, 0.17, 0.165), pitch=0.6)
    deck = plain('terrace', (0.2, 0.19, 0.17), 0.8)
    mb = MB()
    # ground floor, recessed shopfront
    mb.box(61.5, -31, 0, 101, 43, 5.0, 2)
    # tier 1: four floors on the full footprint, made of offset "pixel" blocks
    for (y0, y1, x0) in ((-32, -8, 60.0), (-8, 6, 61.2), (6, 26, 60.0), (26, 44, 60.6)):
        mb.box(x0, y0, 5.0, 102, y1, 21.8, 0)
    mb.box(59.8, -24, 9.2, 61.2, -16, 21.8, 1)          # bronze loggias set into the front
    mb.box(59.8, 12, 13.4, 61.2, 20, 21.8, 1)
    # tier 2: two floors set back, a deep loggia; tier 3: two more set back again
    for (y0, y1, x0) in ((-30, -2, 66.0), (-2, 10, 69.0), (10, 42, 66.0)):
        mb.box(x0, y0, 21.8, 102, y1, 30.2, 0)
    mb.box(68.6, -2, 21.8, 69.2, 10, 30.2, 1)
    for (y0, y1, x0) in ((-28, 8, 72.0), (8, 16, 75.0), (16, 40, 72.0)):
        mb.box(x0, y0, 30.2, 102, y1, 38.4, 0)
    mb.box(74.6, 8, 30.2, 75.2, 16, 38.4, 1)
    o = mb.build('ext_office', [white, loggia, shop]); o['ext_k'] = 1.0
    mb = MB(); mb.box(80, -20, 38.4, 98, 32, 42.6); mb.box(84, -10, 42.6, 94, 6, 45.0)
    mb.build('ext_office_screen', [screen])
    # terrace parapets (white rail), decks and planting
    rail = plain('rail_white', (0.35, 0.35, 0.34), 0.4)
    mb = MB(); pm = MB(); rnd = random.Random(8)
    for x0, x1, y0, y1, z in ((60.0, 66.0, -32, 44, 21.8), (66.0, 72.0, -30, 42, 30.2), (72.0, 102, -28, 40, 38.4)):
        mb.box(x0 + 0.1, y0 + 0.2, z + 1.0, x0 + 0.25, y1 - 0.2, z + 1.1)
        mb.box(x0 + 0.1, y0 + 0.2, z, x0 + 0.25, y1 - 0.2, z + 0.25)
        for yy in (y0 + 0.2, y1 - 0.35): mb.box(x0 + 0.1, yy, z + 1.0, x1, yy + 0.15, z + 1.1)
        for k in range(int((y1 - y0) / 1.1)):          # planter beds along the edge: low hedge of overlapping shrubs
            y = y0 + 0.9 + k * 1.1
            if (k // 6) % 4 == 3: continue
            ico(pm, (x0 + 1.2 + rnd.uniform(-0.15, 0.15), y, z + 0.45), rnd.uniform(0.55, 0.75), 0.6, 0)
            if rnd.random() < 0.06:                      # small trees and tall grasses
                cylv(pm, x0 + 3.0, y, z, z + 1.8, 0.06, 5, 1)
                ico(pm, (x0 + 3.0, y, z + 2.4), 0.9, 0.9, 0)
    mb.build('ext_office_rails', [rail])
    pm.build('ext_office_plants', [foliage('terrace_shrub', (0.035, 0.05, 0.02)), plain('bark', (0.06, 0.045, 0.035), 0.9)], smooth=True)

def canyon():
    """Brick high-rise to the north-west, with a stepped top and a lower stepped wing."""
    brick = facade('canyon', ((0.13, 0.058, 0.04), (0.145, 0.064, 0.044)), ((0.015, 0.03, 0.06), (0.045, 0.07, 0.11)),
                   bay=1.7, floor=3.1, wx=(0.26, 0.78), wz=(0.24, 0.84), roof=(0.18, 0.17, 0.16), blinds=(0.2, 0.2, 0.19), blind_p=0.08)
    brick2 = facade('canyon_wing', ((0.11, 0.05, 0.035), (0.125, 0.056, 0.039)), ((0.03, 0.04, 0.05), (0.06, 0.07, 0.08)),
                    bay=2.4, floor=3.1, wx=(0.22, 0.78), wz=(0.24, 0.84), roof=(0.18, 0.17, 0.16))
    mb = MB()
    mb.box(66, -80, 0, 100, -46, 62.0, 0)
    mb.box(70, -80, 62.0, 100, -49, 65.1, 0)
    mb.box(74, -80, 65.1, 100, -52, 71.3, 0)
    mb.box(78, -78, 71.3, 98, -56, 74.4, 0)
    for i, (x0, h) in enumerate(((64, 49.6), (68, 43.4), (72, 37.2))):    # wing stepping down northwards
        mb.box(x0, -92 - 10 * i, 0, 104, -80 - 10 * i, h, 1)
    o = mb.build('ext_canyon', [brick, brick2]); o['ext_k'] = 1.0

def neighbours():
    """Brick mid-rises north of the plaza, the green podium roof below the bedroom windows, a low
    block under construction beside the plaza, and the port sheds on the waterfront."""
    pink = facade('midbrick', ((0.16, 0.08, 0.06), (0.19, 0.095, 0.07)), ((0.025, 0.03, 0.035), (0.05, 0.06, 0.07)),
                  bay=2.6, floor=3.2, wx=(0.25, 0.75), wz=(0.22, 0.82), roof=(0.22, 0.21, 0.2))
    grey = facade('midgrey', ((0.2, 0.2, 0.19), (0.24, 0.235, 0.22)), ((0.03, 0.04, 0.05), (0.06, 0.07, 0.08)), bay=2.0, floor=3.4)
    mb = MB()
    mb.box(14, -126, 0, 40, -96, 24.0, 0); mb.box(40, -126, 0, 58, -104, 27.2, 0)
    mb.box(14, -92, 0, 34, -78, 21.0, 0)
    o = mb.build('ext_midrises', [pink]); o['ext_k'] = 1.0
    mb = MB(); mb.box(12, -74, 0, 52, -36, 10.5, 0); o = mb.build('ext_podium', [grey]); o['ext_k'] = 1.0
    # green roof on the podium, with planters
    mb = MB(); rnd = random.Random(9)
    mb.quad([(13, -73, 10.55), (51, -73, 10.55), (51, -37, 10.55), (13, -37, 10.55)], 0)
    for _ in range(40): ico(mb, (rnd.uniform(15, 49), rnd.uniform(-71, -39), 10.9), rnd.uniform(0.5, 1.1), 0.7, 1)
    mb.build('ext_greenroof', [plain('greenroof', (0.06, 0.07, 0.035), 1.0, noise=0.4, nscale=0.3), foliage('shrub', (0.03, 0.05, 0.018))])
    # low block under construction beside the plaza: slab with clutter
    mb = MB(); mb.box(14, -32, 0, 56, -6, 12.0, 0)
    mb.build('ext_lowblock', [grey])
    mb = MB()
    for _ in range(60):
        x, y = rnd.uniform(16, 54), rnd.uniform(-30, -8)
        tbox(mb, x, y, rnd.uniform(0, 90), -1.0, -0.6, 12.0, 1.0, 0.6, 12.0 + rnd.uniform(0.3, 1.4), rnd.randrange(3))
    for x in (16, 54):
        mb.box(x - 0.1, -32, 12.0, x + 0.1, -6, 13.2, 1)
    mb.build('ext_roofclutter', [plain('pallet_w', (0.5, 0.5, 0.48), 0.7), plain('fence', (0.03, 0.06, 0.04), 0.8),
                                  plain('pallet_wood', (0.22, 0.15, 0.08), 0.8)])
    # port sheds along the waterfront east of Terry Francois
    shed = roof_ribs('portshed', (0.27, 0.27, 0.255))
    mb = MB()
    for y0, y1, h in ((-300, -150, 8), (-140, -20, 7), (-10, 40, 6), (205, 290, 7), (300, 410, 8)):
        mb.box(-133, y0, 0, -124, y1, h)
    mb.build('ext_portsheds', [shed])
    # Verde's own facade fins either side of the unit (seen at the very edge of the windows)
    own = plain('verde_facade', (0.28, 0.28, 0.27), 0.6)
    mb = MB(); mb.box(-60, 12.0, 0, 8.25, 12.35, 35.8); mb.box(8.0, -55, 0, 8.35, 12.35, 35.8)
    o = mb.build('ext_verde_lower', [own])

def piers():
    """Big pier with two long sheds running out into the Bay, a long narrow pier further south."""
    deck = plain('pierdeck', (0.15, 0.14, 0.13), 0.9)
    shed = roof_ribs('piershed', (0.3, 0.3, 0.29))
    shed2 = roof_ribs('piershed2', (0.24, 0.25, 0.24))
    mb = MB()
    mb.box(-470, 40, WZ - 0.4, SHORE + 2, 200, 0.4, 0)
    mb.box(-560, 300, WZ - 0.4, SHORE + 2, 318, 0.4, 0)
    mb.box(-430, -70, WZ - 0.4, SHORE + 2, -20, 0.4, 0)
    mb.build('ext_pierdecks', [deck])
    mb = MB()
    mb.box(-450, 56, 0.4, -142, 84, 10.0, 0); gable(mb, -450, -142, 56, 84, 10.0, 13.0, 0)
    mb.box(-420, 128, 0.4, -150, 156, 9.0, 1); gable(mb, -420, -150, 128, 156, 9.0, 11.5, 1)
    mb.box(-400, 180, 0.4, -320, 195, 6.0, 1)
    mb.box(-540, 303, 0.4, -470, 315, 5.0, 1)
    mb.box(-420, -60, 0.4, -150, -30, 11.0, 0); gable(mb, -420, -150, -60, -30, 11.0, 14.0, 0)
    mb.build('ext_piersheds', [shed, shed2])
    # bollards / pilings line along the pier edges (thin dark band at the water)
    dk = plain('pilings', (0.04, 0.04, 0.035), 0.9)
    mb = MB()
    for y in (40, 200, 300, 318):
        x0 = -470 if y < 250 else -560
        mb.box(x0, y - 0.3, WZ - 0.5, SHORE, y + 0.3, -0.2)
    mb.build('ext_pilings', [dk])

def city():
    """Generic Mission Bay / SoMa blocks, a few landmarks seen in the panoramas, distant towers,
    the downtown skyline far to the north-north-west, cranes and a stack down the shore."""
    rnd = random.Random(17)
    pal = [((0.2, 0.2, 0.195), (0.24, 0.24, 0.23)), ((0.13, 0.13, 0.125), (0.16, 0.155, 0.145)),
           ((0.16, 0.145, 0.12), (0.2, 0.18, 0.15)), ((0.13, 0.065, 0.045), (0.17, 0.085, 0.055)),
           ((0.05, 0.08, 0.16), (0.07, 0.1, 0.2)), ((0.11, 0.11, 0.115), (0.14, 0.14, 0.145))]
    glass = ((0.03, 0.045, 0.06), (0.07, 0.085, 0.10))
    mats = [facade(f'mb{i}', pal[i], glass, D=MID_D) for i in range(len(pal))]
    cw = facade('mbcw', ((0.08, 0.09, 0.1), (0.11, 0.12, 0.13)), ((0.05, 0.065, 0.08), (0.08, 0.1, 0.12)), bay=1.5, floor=3.6,
                wx=(0.04, 0.96), wz=(0.1, 0.95), spandrel=(0.1, 0.11, 0.12), D=MID_D)
    def bld(name, x, y, w, d, h, m, rot=0.0, k=1.0):
        mb = MB(); mb.box(-w / 2, -d / 2, 0, w / 2, d / 2, h); o = mb.build(name, [m], loc=(x, y, 0), rot=rot); o['ext_k'] = k
        return o
    keep_out = [(-110, 50, 125, 240), (8, -135, 110, 60), (-140, -900, -96, 900), (140, -900, 182, 900),
                (-75, -70, 12, 14)]
    def free(x, y, w, d):
        for x0, y0, x1, y1 in keep_out:
            if x + w / 2 > x0 and x - w / 2 < x1 and y + d / 2 > y0 and y - d / 2 < y1: return False
        return on_land(x - w / 2, y + d / 2, 6) and on_land(x - w / 2, y - d / 2, 6) and math.hypot(x, y) < 870
    # landmarks south of the car park (dark office, white low block, grey office, blue housing, towers)
    bld('ext_mb_dark', -58, 272, 46, 46, 29.0, cw)
    bld('ext_mb_white', -3, 262, 42, 30, 18.0, facade('mbwhite', ((0.34, 0.34, 0.33), (0.36, 0.36, 0.35)), glass, bay=2.4, floor=3.6,
                                                         wx=(0.35, 0.65), wz=(0.1, 0.9), D=MID_D))
    bld('ext_mb_grey', 58, 274, 70, 50, 26.0, mats[5])
    bld('ext_mb_blue', 152, 178, 70, 50, 20.0, mats[4])
    bld('ext_mb_blue2', 150, 245, 60, 40, 18.0, mats[0])
    for i, (x, y, w, d, h) in enumerate(((-22, 590, 32, 26, 58), (40, 610, 36, 26, 52), (108, 565, 30, 30, 48), (-60, 480, 30, 24, 40))):
        bld(f'ext_mb_tower{i}', x, y, w, d, h, rnd.choice([mats[0], mats[1], cw]))
    keep_out += [(-82, 248, 120, 300), (115, 150, 190, 270), (-80, 460, 125, 630)]
    i = 0
    # south of the cross street
    for y in range(255, 880, 58):
        for x in range(-90, 145, 52):
            xx, yy = x + rnd.uniform(-5, 5), y + rnd.uniform(-6, 6)
            w, d = rnd.uniform(28, 44), rnd.uniform(26, 40)
            if not free(xx, yy, w, d): continue
            h = rnd.choice([12, 15, 18, 22, 26, 30]) + rnd.uniform(-1.5, 1.5)
            bld(f'ext_mbs{i}', xx, yy, w, d, h, rnd.choice(mats + [cw])); i += 1
    # west of 3rd Street (Mission Bay and Dogpatch), north of the channel (SoMa)
    for y in range(-860, 880, 56):
        for x in range(195, 880, 56):
            xx, yy = x + rnd.uniform(-6, 6), y + rnd.uniform(-6, 6)
            w, d = rnd.uniform(26, 42), rnd.uniform(24, 40)
            if not free(xx, yy, w, d): continue
            h = rnd.choice([12, 15, 18, 22, 26, 30, 36]) + rnd.uniform(-1.5, 1.5)
            if rnd.random() < 0.06: h += 20
            bld(f'ext_mbw{i}', xx, yy, w, d, h, rnd.choice(mats + [cw])); i += 1
    for y in range(-860, -140, 56):
        for x in range(-90, 145, 52):
            xx, yy = x + rnd.uniform(-5, 5), y + rnd.uniform(-6, 6)
            w, d = rnd.uniform(26, 42), rnd.uniform(24, 40)
            if not free(xx, yy, w, d): continue
            h = rnd.choice([14, 18, 22, 26, 32, 40]) + rnd.uniform(-1.5, 1.5)
            bld(f'ext_mbn{i}', xx, yy, w, d, h, rnd.choice(mats + [cw])); i += 1
    # downtown skyline: real 1.8-3 km to the north-north-west, placed at ~880 m and scaled
    dmats = [facade(f'dt_v{i}', pal[i], glass, D=FAR_D) for i in (0, 1, 2)] + \
            [facade('dtcw_v', ((0.12, 0.14, 0.16), (0.16, 0.18, 0.2)), ((0.08, 0.10, 0.12), (0.12, 0.14, 0.16)), bay=1.5, floor=3.6,
                    wx=(0.04, 0.96), wz=(0.1, 0.95), D=FAR_D)]
    towers = [(-72, 2.4, 120), (-70, 2.6, 180), (-68, 2.3, 150), (-66, 2.8, 230), (-64, 2.5, 326), (-62, 2.9, 200),
              (-60, 2.7, 240), (-58, 2.6, 175), (-56, 3.0, 260), (-54, 2.8, 205), (-52, 3.1, 190), (-50, 2.9, 150),
              (-48, 3.2, 165), (-46, 3.0, 130), (-69, 3.1, 140), (-61, 3.3, 170), (-53, 3.4, 150), (-75, 2.2, 90),
              (-44, 2.7, 100), (-42, 2.5, 85)]
    for j, (phi, dist, h) in enumerate(towers):
        R = 880 + 20 * math.sin(j * 1.7); s = R / (dist * 1000.0)
        hh = EYE + (h - EYE) * s
        x, y = R * math.cos(math.radians(phi)), R * math.sin(math.radians(phi))
        w = rnd.uniform(30, 55) * s
        if h == 326:
            mb = MB()
            for a in range(10):
                z0 = hh * a / 10; z1 = hh * (a + 1) / 10
                r0 = w * 0.55 * (1 - 0.35 * (a / 10) ** 2); r1 = w * 0.55 * (1 - 0.35 * ((a + 1) / 10) ** 2)
                if a == 9: r1 *= 0.55
                cylv(mb, 0, 0, z0, z1, r0, 12, 0, r1=r1)
            o = mb.build(f'ext_dt{j}', [dmats[3]], loc=(x, y, 0)); o['ext_k'] = 1 / s
        else:
            bld(f'ext_dt{j}', x, y, w, w * rnd.uniform(0.7, 1.2), hh, rnd.choice(dmats), rot=rnd.uniform(-10, 10), k=1 / s)
    # cranes, a long shipyard shed and a stack down the shore (real ~2.5 km to the south-south-east)
    st = plain('crane', (0.2, 0.08, 0.05), 0.6, D=FAR_D); grey = plain('yard_far', (0.14, 0.14, 0.13), 0.8, D=FAR_D)
    mb = MB(); s = 880 / 2500.0
    for k, phi in enumerate((101.0, 103.5, 106.0, 108.0, 111.0)):
        x, y = 880 * math.cos(math.radians(phi)), 880 * math.sin(math.radians(phi))
        H = EYE + (55 - EYE) * s + 4
        for dx in (-3, 3):
            mb.box(x + dx - 0.4, y - 0.4, 0, x + dx + 0.4, y + 0.4, H)
        mb.box(x - 4, y - 0.6, H, x + 4, y + 0.6, H + 1.2)
        mb.box(x - 0.4, y - 14 - 2 * k, H + 0.2, x + 0.4, y + 6, H + 1.0)
    phi = 104.5; x, y = 870 * math.cos(math.radians(phi)), 870 * math.sin(math.radians(phi))
    mb.box(x - 30, y - 10, 0, x + 30, y + 10, EYE + (25 - EYE) * s + 9)
    o = mb.build('ext_cranes', [st]);
    mb = MB(); phi = 99.0; x, y = 880 * math.cos(math.radians(phi)), 880 * math.sin(math.radians(phi))
    cylv(mb, x, y, 0, EYE + (90 - EYE) * s + 14, 2.0, 8, 0, r1=1.5)
    mb.build('ext_stack', [grey])

def hills():
    """Hills round the city side of the horizon, real 1.5-6 km, as a strip at 935 m; a flat, very
    hazy far shore across the Bay."""
    hm = hills_mat()
    mb = MB(); n = 110; rnd = random.Random(5)
    phis = [-95 + 205 * i / (n - 1) for i in range(n)]
    def elev(p):
        e = 0.35 + 0.25 * math.sin(math.radians(p) * 4.0 + 0.6)
        e += 1.5 * math.exp(-((p - 58) / 13) ** 2)          # Potrero Hill to the south-west
        e += 1.6 * math.exp(-((p - 5) / 22) ** 2)           # Twin Peaks / Bernal ridge to the west
        e += 0.8 * math.exp(-((p - 90) / 12) ** 2)          # Bayview hills
        return max(0.15, e + rnd.uniform(0, 0.08))
    for p in phis:
        a = math.radians(p); z = EYE + 935 * math.tan(math.radians(elev(p)))
        mb.v += [(935 * math.cos(a), 935 * math.sin(a), WZ - 1), (935 * math.cos(a), 935 * math.sin(a), z)]
    for i in range(n - 1): mb.face([2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1])
    o = mb.build('ext_hills', [hm]); o.visible_shadow = False
    far = plain('farshore', (0.1, 0.11, 0.1), 1.0, D=300.0, hmin=0.75, noise=0.2, nscale=0.02)
    mb = MB(); n = 60
    phis = [110 + 160 * i / (n - 1) for i in range(n)]
    for p in phis:
        a = math.radians(p); z = EYE + 930 * math.tan(math.radians(0.12 + 0.35 * max(0, math.sin(math.radians(p - 150) * 3)) ** 2 + rnd.uniform(0, 0.05)))
        mb.v += [(930 * math.cos(a), 930 * math.sin(a), WZ - 1), (930 * math.cos(a), 930 * math.sin(a), z)]
    for i in range(n - 1): mb.face([2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1])
    o = mb.build('ext_farshore', [far]); o.visible_shadow = False

def trees():
    leaf = [foliage('leaf' + str(i), c) for i, c in enumerate(((0.018, 0.04, 0.014), (0.028, 0.048, 0.016), (0.022, 0.038, 0.02)))]
    bark = plain('bark', (0.06, 0.045, 0.035), 0.9)
    rnd = random.Random(7)
    spots = [(-100.5, y + rnd.uniform(-1, 1), 1.0) for y in range(-200, 420, 12)]                 # Terry Francois
    spots += [(x + rnd.uniform(-1, 1), 60.5, 0.9) for x in range(-90, 380, 14) if abs(x + 18) > 6]    # Mission Rock St
    spots += [(116, y + rnd.uniform(-1, 1), 1.0) for y in range(80, 520, 13)]
    spots += [(x + rnd.uniform(-1, 1), 237.5, 1.0) for x in range(-90, 520, 13)]
    spots += [(148, y, 1.0) for y in range(-300, 420, 18)] + [(174, y, 1.0) for y in range(-300, 420, 18)]
    spots += [(x, y, 0.55) for x in (44, 56) for y in (-2, 10, 22, 34)] + [(16, 2, 0.55), (26, 6, 0.55), (34, -3, 0.55)]   # young plaza trees
    mb = MB()
    for x, y, sc in spots:
        h = rnd.uniform(6.0, 8.0) * sc; r = rnd.uniform(1.6, 2.1) * sc; mi = rnd.randrange(3) + 1
        cylv(mb, x, y, 0, h * 0.6, 0.14 * sc + 0.03, 5, 0, r1=0.09 * sc + 0.02)
        for k in range(4):
            a = rnd.uniform(0, 6.28); rr = r * rnd.uniform(0.2, 0.5)
            ico(mb, (x + rr * math.cos(a), y + rr * math.sin(a), h * 0.6 + r * rnd.uniform(0.1, 0.9)), r * rnd.uniform(0.5, 0.65), 0.85, mi)
    mb.build('ext_trees', [bark] + leaf, smooth=True)
    # planters in the plaza
    mb = MB()
    for x, y, w, d in ((44, 8, 8, 3), (52, 30, 6, 3), (42, 40, 8, 3), (22, 4, 10, 3), (50, 18, 3, 6)):
        mb.box(x - w / 2, y - d / 2, 0, x + w / 2, y + d / 2, 0.5, 0)
        for k in range(int(w / 1.3)):
            ico(mb, (x - w / 2 + 0.7 + k * 1.3, y + rnd.uniform(-0.4, 0.4), 0.75), rnd.uniform(0.45, 0.7), 0.7, 1)
    mb.build('ext_planters', [plain('planter', (0.2, 0.195, 0.18), 0.8), foliage('shrub', (0.03, 0.05, 0.018))])


# ---------------------------------------------------------------- traffic
BODY = [(0.55, 0.55, 0.54), (0.03, 0.03, 0.035), (0.28, 0.29, 0.30), (0.42, 0.04, 0.03), (0.62, 0.62, 0.6),
        (0.05, 0.09, 0.2), (0.16, 0.16, 0.17), (0.66, 0.66, 0.64)]

def vehicles(fps, nf):
    rnd = random.Random(21); T = (nf - 1) / fps
    bodies = [plain(f'car{i}', c, 0.3, spec=0.7) for i, c in enumerate(BODY)]
    glassm = plain('carglass', (0.01, 0.012, 0.015), 0.1, spec=0.9); tyre = plain('tyre', (0.015, 0.015, 0.015), 0.8)
    def lane(prefix, axis, fixed, a, b, speed, count, show):
        """Cars spread along a lane; a..b is the stretch the cars start on, show the visible stretch."""
        offs = sorted(rnd.uniform(0, 1) for _ in range(count))
        for i, o0 in enumerate(offs):
            kind = rnd.choices(['car', 'suv', 'van', 'pickup', 'bus', 'truck'], [0.5, 0.3, 0.06, 0.06, 0.04, 0.04])[0]
            mb = MB(); car_into(mb, 0, 0, 0, kind, 0, 1, 2)
            sp = speed * rnd.uniform(0.9, 1.08); p0 = a + (b - a) * o0
            rot = (0 if speed > 0 else 180) if axis == 'x' else (90 if speed > 0 else -90)
            o = mb.build(f'{prefix}{i}', [rnd.choice(bodies), glassm, tyre], rot=rot)
            for f, p in ((1, p0), (nf, p0 + sp * T)):
                o.location = (p, fixed, 0) if axis == 'x' else (fixed, p, 0)
                o.keyframe_insert('location', frame=f)
            linearize(o)
            keyframe_hide(o, [show[0] <= p0 + sp * (f - 1) / fps <= show[1] for f in range(1, nf + 1)], nf)
    # Terry Francois Blvd, two lanes each way (+y = true south)
    lane('ext_car_tf_s1_', 'y', -108.0, -600, 500, 11.5, 9, (-900, 900))
    lane('ext_car_tf_s2_', 'y', -111.5, -600, 500, 10.5, 7, (-900, 900))
    lane('ext_car_tf_n1_', 'y', -115.0, -400, 700, -11.5, 9, (-900, 900))
    lane('ext_car_tf_n2_', 'y', -118.5, -400, 700, -10.5, 6, (-900, 900))
    # Mission Rock St along the car park (+x = true west)
    lane('ext_car_mr_w', 'x', 65.0, -200, 300, 8.0, 5, (-104, 400))
    lane('ext_car_mr_e', 'x', 70.5, -100, 450, -8.0, 5, (-104, 400))
    # street west of the car park, cross street south of it
    lane('ext_car_bv_s', 'y', 110.0, -100, 600, 9.5, 9, (74, 900))
    lane('ext_car_bv_n', 'y', 102.0, 100, 800, -9.5, 9, (74, 900))
    lane('ext_car_cs_w', 'x', 225.5, -250, 600, 9.5, 11, (-104, 900))
    lane('ext_car_cs_e', 'x', 232.5, 0, 850, -9.5, 11, (-104, 900))
    # the street between the office and the tower, and 3rd Street
    lane('ext_car_ot_w', 'x', -42.0, 0, 350, 7.0, 2, (56, 400))
    lane('ext_car_ot_e', 'x', -36.0, 100, 450, -7.0, 2, (56, 400))
    lane('ext_car_3s_s', 'y', 165.0, -700, 600, 11.0, 9, (-900, 900))
    lane('ext_car_3s_n', 'y', 157.0, -500, 800, -11.0, 9, (-900, 900))
    # two cars pulling into stalls (far enough out to clear the sills from the room), one driving out
    m = [plain('car_in0', (0.62, 0.62, 0.6), 0.3, spec=0.7), glassm, tyre]
    mb = MB(); car_into(mb, 0, 0, 0, 'suv', 0, 1, 2); a = mb.build('ext_car_parking0', m)
    xs, ys = slot(3, 1, 22)
    drive(a, [(-84, 139.3), (xs, 139.3), (xs, ys + 0.2)], [3.0, 1.8], fps, nf, r=4.5, start_v=3.0)
    m = [plain('car_in1', (0.42, 0.04, 0.03), 0.3, spec=0.7), glassm, tyre]
    mb = MB(); car_into(mb, 0, 0, 0, 'car', 0, 1, 2); b = mb.build('ext_car_parking1', m)
    xs, ys = slot(3, 0, 64)
    drive(b, [(102.0, 172.0), (102.0, 138.7), (xs, 138.7), (xs, ys - 0.2)], [9.0, 3.8, 1.8], fps, nf, r=5.5, start_v=9.0)
    m = [plain('car_out', (0.05, 0.09, 0.2), 0.3, spec=0.7), glassm, tyre]
    mb = MB(); car_into(mb, 0, 0, 0, 'car', 0, 1, 2); c = mb.build('ext_car_leaving', m)
    drive(c, [(-17.3, 168.0), (-17.3, 225.5), (900.0, 225.5)], [4.0, 9.5], fps, nf, r=6.0, start_v=1.0)
    m = [plain('car_cruise', (0.16, 0.16, 0.17), 0.3, spec=0.7), glassm, tyre]   # one still hunting for a space
    mb = MB(); car_into(mb, 0, 0, 0, 'suv', 0, 1, 2); d = mb.build('ext_car_cruising', m)
    drive(d, [(88.0, 193.3), (-96.0, 193.3)], [2.8], fps, nf, start_v=2.8)
    return {(3, 1, 21), (3, 1, 22), (3, 0, 63), (3, 0, 64)}

def people(fps, nf):
    rnd = random.Random(44); T = (nf - 1) / fps
    cols = [(0.08, 0.08, 0.09), (0.45, 0.08, 0.04), (0.12, 0.2, 0.36), (0.55, 0.52, 0.47), (0.08, 0.22, 0.11), (0.38, 0.34, 0.3),
            (0.6, 0.6, 0.58)]
    skin = plain('skin', (0.4, 0.27, 0.2), 0.6)
    # (start x, start y, vx, vy): plaza, sidewalks, waterfront promenade, the car park
    walkers = [(40, -4, 0, 1.3), (47, 46, 0, -1.4), (58, -4, 0, 1.2), (52, 40, 0, -1.25), (14, 4, 1.3, 0.2), (58, 20, -1.35, 0),
               (10, -5, 0, 0.6), (56, -3, -0.3, 1.2), (-60, 60.8, 1.4, 0), (10, 60.5, -1.3, 0), (60, 75, 1.2, 0), (-30, 75.2, -1.4, 0),
               (-101, -20, 0, 1.4), (-101, 120, 0, -1.3), (-128, 40, 0, 1.2), (-127, 160, 0, -1.4), (-129, -60, 0, 1.5),
               (-60, 140, 1.1, 0.3), (30, 150, -0.9, -0.5), (70, 194, 0, -1.2), (-45, 175, 1.2, 0), (10, 158, -1.3, 0),
               (-70, 212, 0, -1.1), (50, 121, 1.2, 0.2), (40, 200, -0.2, -1.3), (41.2, 200.6, -0.2, -1.3), (75, 166, -1.3, 0),
               (20, 130, 0.4, 1.2), (-102, 300, 0, -1.4), (-128, 250, 0, 1.3), (116, 120, 0, 1.3), (116, 200, 0, -1.3),
               (-5, 238, 1.3, 0), (60, 237.5, -1.3, 0), (58, -46.5, 1.4, 0)]
    for i, (x0, y0, vx, vy) in enumerate(walkers):
        mb = MB(); c = rnd.randrange(len(cols))
        cylv(mb, 0, 0, 0, 0.85, 0.13, 6, 0, r1=0.15)
        cylv(mb, 0, 0, 0.85, 1.48, 0.21, 6, 1, r1=0.18)
        ico(mb, (0, 0, 1.62), 0.11, 1.1, 2, 0)
        o = mb.build(f'ext_person{i}', [plain(f'pants{i % 3}', cols[(c + 2) % len(cols)], 0.8), plain(f'top{c}', cols[c], 0.8), skin],
                     rot=math.degrees(math.atan2(vy, vx)))
        o.location = (x0, y0, 0.04); o.keyframe_insert('location', frame=1)
        o.location = (x0 + vx * T, y0 + vy * T, 0.04); o.keyframe_insert('location', frame=nf); linearize(o)
        sp = math.hypot(vx, vy)
        for f in range(1, nf + 1, 3):
            t = f / fps; o.delta_location = (0, 0, 0.035 * abs(math.sin(math.pi * 1.9 * sp / 1.3 * t + i)))
            o.keyframe_insert('delta_location', frame=f, index=2)
    # cyclists: bike lanes on Terry Francois and Mission Rock St, one on the plaza
    for i, (x0, y0, vx, vy) in enumerate(((-105.5, -60, 0, 5.5), (-120.5, 160, 0, -5.0), (-80, 62.6, 5.0, 0), (60, 72.5, -4.5, 0),
                                          (48, 46, 0, -3.5), (-103.5, 260, 0, -6.0))):
        mb = MB()
        mb.box(-0.85, -0.03, 0.3, 0.85, 0.03, 0.75, 0)
        cylv(mb, 0.0, 0, 0.9, 1.5, 0.2, 6, 1, r1=0.17); ico(mb, (0.15, 0, 1.65), 0.12, 1.0, 1, 2)
        o = mb.build(f'ext_cyclist{i}', [plain('bike', (0.04, 0.04, 0.04), 0.4), plain(f'top{(i + 3) % len(cols)}', cols[(i + 3) % len(cols)], 0.8),
                                         plain('helmet', (0.5, 0.5, 0.48), 0.4)], rot=math.degrees(math.atan2(vy, vx)))
        o.location = (x0, y0, 0.04); o.keyframe_insert('location', frame=1)
        o.location = (x0 + vx * T, y0 + vy * T, 0.04); o.keyframe_insert('location', frame=nf); linearize(o)

def make_wake(boat, name, L, length, spread, nf):
    wake = MB()
    wake.quad([(-L / 2, -1.0, WZ + 0.03), (-L / 2, 1.0, WZ + 0.03), (-L / 2 - length, spread, WZ + 0.03), (-L / 2 - length, -spread, WZ + 0.03)])
    wm = bpy.data.materials.new('ext_wake_' + name); g = G(wm)
    tc = g.n('ShaderNodeTexCoord'); x, y, _ = g.xyz(tc.outputs['Object'])
    ax = g.m('ABSOLUTE', g.m('ADD', x, L / 2))
    edge = g.m('ABSOLUTE', g.m('DIVIDE', y, g.m('ADD', g.m('MULTIPLY', ax, (spread - 1.0) / length), 1.0)))
    nz = g.n('ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': 0.8, 'Detail': 3.0})
    fade = g.m('SUBTRACT', 1.0, g.m('DIVIDE', ax, length))
    lines = g.m('MULTIPLY', g.m('POWER', edge, 6.0), fade)
    centre = g.m('MULTIPLY', g.m('MULTIPLY', g.m('SUBTRACT', 1.0, edge), g.m('POWER', fade, 3.0)), 0.9)
    a = g.m('MINIMUM', g.m('MULTIPLY', g.m('ADD', lines, centre), g.m('MULTIPLY', nz.outputs['Fac'], 1.6)), 0.85)
    a = g.m('MULTIPLY', a, g.m('LESS_THAN', edge, 1.0))
    b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': (0.6, 0.63, 0.63), 'Roughness': 0.5})
    tr = g.n('ShaderNodeBsdfTransparent')
    mx = g.n('ShaderNodeMixShader'); g.set(mx.inputs[0], a); g.set(mx.inputs[1], tr.outputs[0]); g.set(mx.inputs[2], b.outputs[0])
    g.n('ShaderNodeOutputMaterial', {'Surface': mx})
    w = wake.build('ext_wake_' + name, [wm]); w.parent = boat; w.visible_shadow = False
    return w

def boats(fps, nf):
    T = (nf - 1) / fps
    white = plain('boat_white', (0.6, 0.6, 0.58), 0.3); dark = plain('boat_glass', (0.03, 0.035, 0.04), 0.15, spec=0.9)
    def move(o, p0, p1, hd):
        o.rotation_euler = (0, 0, math.radians(hd))
        o.location = p0; o.keyframe_insert('location', frame=1)
        o.location = p1; o.keyframe_insert('location', frame=nf); linearize(o)
    # ferry (catamaran), heading south along the shore ~450 m out, 12.5 m/s
    mb = MB(); L = 34.0
    for sy in (-3.2, 3.2): tbox(mb, 0, sy, 0, -L / 2, -1.2, WZ - 0.5, L / 2, 1.2, WZ + 1.6, 0)
    tbox(mb, 0, 0, 0, -L / 2 + 1, -4.4, WZ + 1.6, L / 2 - 4, 4.4, WZ + 2.2, 0)
    tbox(mb, 0, 0, 0, -L / 2 + 3, -4.0, WZ + 2.2, L / 2 - 7, 4.0, WZ + 4.4, 1)
    tbox(mb, 0, 0, 0, -L / 2 + 3, -4.0, WZ + 4.4, L / 2 - 7, 4.0, WZ + 4.7, 0)
    tbox(mb, 0, 0, 0, -L / 2 + 8, -3.0, WZ + 4.7, L / 2 - 12, 3.0, WZ + 6.4, 1)
    tbox(mb, 0, 0, 0, -L / 2 + 8, -3.0, WZ + 6.4, L / 2 - 12, 3.0, WZ + 6.6, 0)
    f = mb.build('ext_ferry', [white, dark])
    move(f, (-610, 120, 0), (-610, 120 + 12.5 * T, 0), 90)
    make_wake(f, 'ferry', L, 110, 26, nf)
    # tug heading north, 4 m/s
    mb = MB(); L = 22.0
    mb.prism([(-L / 2, -4), (L * 0.3, -4), (L / 2, 0), (L * 0.3, 4), (-L / 2, 4)], WZ - 0.6, WZ + 1.8, 0)
    tbox(mb, 0, 0, 0, -2, -2.6, WZ + 1.8, 5, 2.6, WZ + 4.6, 1); tbox(mb, 0, 0, 0, 0, -2.0, WZ + 4.6, 4, 2.0, WZ + 6.6, 2)
    t = mb.build('ext_tug', [plain('tug_hull', (0.03, 0.03, 0.035), 0.5), plain('tug_house', (0.4, 0.06, 0.03), 0.5), dark])
    move(t, (-330, 520, 0), (-330 - 0.6 * T, 520 - 4.0 * T, 0), -98)
    make_wake(t, 'tug', L, 45, 9, nf)
    # launch crossing between the piers, 7 m/s, close enough to read
    mb = MB(); L = 9.0
    mb.prism([(-L / 2, -1.4), (L * 0.25, -1.4), (L / 2, 0), (L * 0.25, 1.4), (-L / 2, 1.4)], WZ - 0.3, WZ + 0.9, 0)
    tbox(mb, 0, 0, 0, -L * 0.35, -0.95, WZ + 0.9, L * 0.05, 0.95, WZ + 2.4, 1)
    lb = mb.build('ext_launch', [white, dark])
    move(lb, (-200, 250, 0), (-200 - 6.6 * T, 250 + 2.0 * T, 0), 180 - 17)
    make_wake(lb, 'launch', L, 38, 10, nf)
    # sailboats reaching across, 3 m/s
    for i, (p0, v, hd) in enumerate((((-420, 360), (-2.6, 1.4), 152), ((-700, 40), (1.8, 2.4), 53), ((-560, 640), (-2.2, -1.0), 205))):
        mb = MB()
        mb.prism([(-4, -1.1), (3, -1.1), (4.5, 0), (3, 1.1), (-4, 1.1)], WZ - 0.2, WZ + 0.8, 0)
        mb.quad([(0.3, 0, WZ + 1.2), (0.3, 0, WZ + 13), (-3.8, 0, WZ + 1.3)], 1)
        mb.quad([(0.6, 0, WZ + 1.2), (0.6, 0, WZ + 11), (4.2, 0, WZ + 1.2)], 1)
        sb = mb.build(f'ext_sailboat{i}', [white, plain('sail', (0.7, 0.7, 0.68), 0.7)])
        move(sb, (*p0, 0), (p0[0] + v[0] * T, p0[1] + v[1] * T, 0), hd)
        sb.rotation_euler.x = math.radians(-9)
    # cargo ships on the horizon (real 4-7 km out, placed at ~900 m and scaled); one under way
    hullm = plain('ship_hull', (0.04, 0.045, 0.05), 0.6, D=FAR_D); red = plain('ship_red', (0.2, 0.04, 0.03), 0.6, D=FAR_D)
    houm = plain('ship_house', (0.45, 0.45, 0.43), 0.6, D=FAR_D)
    contm = [plain(f'ship_box{i}', c, 0.7, D=FAR_D) for i, c in enumerate(((0.3, 0.08, 0.04), (0.05, 0.12, 0.2), (0.25, 0.25, 0.24), (0.1, 0.18, 0.1)))]
    for i, (phi, R, dist, hd) in enumerate(((114, 905, 5.5, 20), (121, 915, 6.5, 170), (128, 900, 4.8, 35), (139, 912, 7.0, 0),
                                            (150, 900, 5.2, 160), (163, 910, 6.0, 80), (172, 905, 4.5, 110))):
        s = R / (dist * 1000.0); L = 260 * s; B = 38 * s
        x, y = R * math.cos(math.radians(phi)), R * math.sin(math.radians(phi))
        mb = MB()
        mb.prism([(-L / 2, -B / 2), (L * 0.38, -B / 2), (L / 2, 0), (L * 0.38, B / 2), (-L / 2, B / 2)], WZ - 0.2, WZ + 9 * s, 0)
        mb.prism([(-L / 2, -B / 2), (L * 0.38, -B / 2), (L / 2, 0), (L * 0.38, B / 2), (-L / 2, B / 2)], WZ - 0.6, WZ - 0.2, 1)
        tbox(mb, 0, 0, 0, -L * 0.45, -B * 0.42, WZ + 9 * s, -L * 0.33, B * 0.42, WZ + 36 * s, 2)
        rnd = random.Random(i)
        for k in range(7):
            xa = -L * 0.3 + k * L * 0.095
            tbox(mb, 0, 0, 0, xa, -B * 0.45, WZ + 9 * s, xa + L * 0.085, B * 0.45, WZ + (9 + rnd.uniform(8, 18)) * s, 3 + rnd.randrange(4))
        o = mb.build(f'ext_ship{i}', [hullm, red, houm] + contm, loc=(x, y, 0), rot=hd)
        o.visible_shadow = False
        if i == 2:   # under way, real 6 m/s at ~5 km
            o.keyframe_insert('location', frame=1)
            o.location.x += 6.0 * s * T * math.cos(math.radians(hd)); o.location.y += 6.0 * s * T * math.sin(math.radians(hd))
            o.keyframe_insert('location', frame=nf); linearize(o)

def gulls(fps, nf):
    rnd = random.Random(55)
    white = plain('gull', (0.6, 0.6, 0.59), 0.6); grey = plain('gullwing', (0.3, 0.32, 0.34), 0.6)
    spec = [((26, 34, 40), 16, 0.38), ((-48, 52, 33), 24, -0.3), ((36, -6, 44), 13, 0.5), ((-150, 110, 24), 30, 0.25),
            ((30, 60, 46), 20, -0.33), ((-10, 90, 36), 22, 0.28)]
    for i, (c, r, w) in enumerate(spec):
        body = MB(); ico(body, (0, 0, 0), 0.2, 1.0, 0, 1)
        for v in range(len(body.v)): x, y, z = body.v[v]; body.v[v] = (x * 2.2, y * 0.8, z * 0.8)
        bo = body.build(f'ext_gull{i}', [white])
        wings = []
        for side in (1, -1):
            wm = MB(); wm.quad([(0.12, 0, 0), (-0.12, 0, 0), (-0.2, side * 0.65, 0.0), (0.05, side * 0.65, 0.0)], 0)
            wm.quad([(0.05, side * 0.65, 0), (-0.2, side * 0.65, 0), (-0.32, side * 1.15, 0), (-0.22, side * 1.15, 0)], 1)
            wo = wm.build(f'ext_gull{i}_w{side}', [white, grey]); wo.parent = bo; wo.location = (0, 0, 0.05); wings.append((wo, side))
        ph = rnd.uniform(0, 6.28)
        for f in range(1, nf + 1, 2):
            t = f / fps; a = ph + w * t
            bo.location = (c[0] + r * math.cos(a), c[1] + r * 0.7 * math.sin(a), c[2] + 2.0 * math.sin(0.4 * t + i))
            heading = a + (math.pi / 2 if w > 0 else -math.pi / 2)
            bo.rotation_euler = (math.copysign(0.3, w), 0, heading)
            bo.keyframe_insert('location', frame=f); bo.keyframe_insert('rotation_euler', frame=f)
            glide = (math.sin(0.6 * t + i * 1.3) > 0.1)
            flap = 0.1 if glide else 0.55 * math.sin(2 * math.pi * 3.0 * t + ph)
            for wo, side in wings:
                wo.rotation_euler = (side * flap, 0, 0); wo.keyframe_insert('rotation_euler', frame=f)
        for o in [bo] + [wo for wo, _ in wings]: o.visible_shadow = False

def clouds(fps, nf):
    """Cumulus cards round the west, south and east, 2-14 degrees up, drifting east on a west wind."""
    rnd = random.Random(66); T = (nf - 1) / fps
    spec = [(-40, 900, 120, 280, 80), (-15, 905, 190, 320, 90), (5, 890, 95, 260, 70), (25, 900, 160, 300, 85),
            (45, 905, 110, 330, 90), (62, 895, 200, 300, 90), (78, 900, 80, 260, 65), (92, 905, 150, 340, 95),
            (106, 890, 230, 280, 80), (118, 900, 100, 300, 80), (132, 905, 175, 320, 90), (146, 895, 70, 260, 60),
            (160, 900, 140, 300, 80), (176, 900, 95, 280, 70), (192, 905, 180, 300, 85), (70, 880, 255, 260, 75),
            (12, 870, 245, 280, 75), (138, 870, 260, 260, 70), (-62, 900, 90, 240, 60)]
    for i, (phi, R, z, w, h) in enumerate(spec):
        me = bpy.data.meshes.new(f'ext_cloud{i}')
        me.from_pydata([(-w / 2, 0, -h * 0.4), (w / 2, 0, -h * 0.4), (w / 2, 0, h * 0.6), (-w / 2, 0, h * 0.6)], [], [(0, 1, 2, 3)])
        uv = me.uv_layers.new(name='UVMap')
        for li, (a, b) in zip(range(4), ((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[li].uv = (a, b)
        me.materials.append(E.cloud_mat(i, fps, nf))
        a = math.radians(phi)
        o = obj(f'ext_cloud{i}', me, (R * math.cos(a), R * math.sin(a), z), phi - 90)
        o.visible_shadow = False; o.visible_diffuse = False
        sp = rnd.uniform(2.4, 3.4)      # m/s towards -x (true east)
        o.keyframe_insert('location', frame=1)
        o.location.x -= sp * T; o.keyframe_insert('location', frame=nf); linearize(o)


# ---------------------------------------------------------------- entry point
def apply(ctx):
    fps, nf = ctx.get('fps', 24), ctx.get('frames', 470)
    E.FRAMES = (fps, nf)
    E.sky_settings()
    E.COL = util.coll('Exterior')
    gz = ctx['spec'].get('ground_z', -36.0)
    E.ROOT = bpy.data.objects.new('ext_root', None); E.COL.objects.link(E.ROOT)
    E.ROOT.location = (0.0, 0.0, gz)
    util.hide('ground')
    ground(fps, nf)
    streets()
    street_furniture()
    reserved = vehicles(fps, nf)
    parked_cars(reserved)
    construction_yard()
    office()
    canyon()
    neighbours()
    piers()
    city()
    hills()
    trees()
    people(fps, nf)
    boats(fps, nf)
    gulls(fps, nf)
    clouds(fps, nf)
    bpy.context.view_layer.update()
