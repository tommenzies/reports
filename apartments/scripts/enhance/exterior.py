"""Exterior layer: the view out of The Canyon #402 (4th floor, Mission Rock, Mission Bay SF).

Looking out of the north windows: a street with trees and China Basin Park below, McCovey Cove /
the China Basin channel, the 3rd Street (Lefty O'Doul) bascule bridge on the left, a generic ballpark
across the water (brick arcade, stands, light towers, scoreboard, flags), South Beach mid-rises, the
downtown skyline on the left, the Bay Bridge and the East Bay hills beyond.  The east window sees the
mouth of the cove, the Bay and a new tower that blocks half of it.

Everything is built in a local frame parented to the empty 'ext_root': +y points out of the long
living-room windows (the facade is angled about -14 degrees in plan), +x runs along the facade
(east-south-east), z = 0 is street level (11 m below the floor).  Things further than the camera's
1000 m clip distance are brought in to 850-940 m and scaled so their angular size is kept.  Distant
materials mix towards the sky colour by ray length (cheap aerial perspective, no volumetrics).

Animated over ctx['frames'] at ctx['fps']: kayaks and a launch with a wake on the cove, cars on the
bridge and the street, joggers and cyclists on the promenade, gulls, drifting and morphing cloud
cards, waving flags (Wave modifiers) and rippling water.  Only keyframes and modifiers (no drivers).
The world, exposure and every original object are left as they are, except 'ground', which is hidden
and replaced."""
import bpy, math, random
from mathutils import Vector
from enhance import util

EYE = 12.6        # eye height above the street in the local frame
WZ = -1.8         # water level
NEAR_D = 6000.0   # haze distance for real-scale objects (m); at or above it no haze is applied
MID_D = 3500.0    # South Beach / Mission Bay blocks, 300-900 m away
CLOUD_GAIN = 1.7  # cloud brightness relative to the horizon sky


# ---------------------------------------------------------------- animation helpers
def fcurves(idb):
    ad = getattr(idb, 'animation_data', None)
    if not ad or not ad.action: return []
    a = ad.action
    if hasattr(a, 'fcurves'): return list(a.fcurves)
    from bpy_extras import anim_utils
    cb = anim_utils.action_get_channelbag_for_slot(a, ad.action_slot)
    return list(cb.fcurves) if cb else []

def linearize(idb, extrap=True):
    for fc in fcurves(idb):
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
        if extrap: fc.extrapolation = 'LINEAR'



# ---------------------------------------------------------------- node helper
class G:
    def __init__(s, m):
        m.use_nodes = True; s.nt = m.node_tree
        for n in list(s.nt.nodes): s.nt.nodes.remove(n)
    def set(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.nt.links.new(v, sock)
        elif isinstance(v, bpy.types.Node): s.nt.links.new(v.outputs[0], sock)
        else:
            if isinstance(v, (tuple, list)) and len(v) == 3 and len(sock.default_value) == 4: v = (*v, 1.0)
            sock.default_value = v
    def n(s, t, ins=None, **props):
        n = s.nt.nodes.new(t)
        for k, v in props.items(): setattr(n, k, v)
        for k, v in (ins or {}).items(): s.set(n.inputs[k], v)
        return n
    def m(s, op, a, b=0.0, c=None):
        n = s.n('ShaderNodeMath', operation=op); s.set(n.inputs[0], a); s.set(n.inputs[1], b)
        if c is not None: s.set(n.inputs[2], c)
        return n.outputs[0]
    def mix(s, f, a, b):   # colour mix
        n = s.n('ShaderNodeMix', data_type='RGBA'); s.set(n.inputs[0], f); s.set(n.inputs[6], a); s.set(n.inputs[7], b)
        return n.outputs[2]
    def fmix(s, f, a, b):  # float mix
        n = s.n('ShaderNodeMix', data_type='FLOAT'); s.set(n.inputs[0], f); s.set(n.inputs[2], a); s.set(n.inputs[3], b)
        return n.outputs[0]
    def xyz(s, v):
        n = s.n('ShaderNodeSeparateXYZ'); s.set(n.inputs[0], v); return n.outputs
    def band(s, x, lo, hi):   # 1 where lo < x < hi
        return s.m('MULTIPLY', s.m('GREATER_THAN', x, lo), s.m('LESS_THAN', x, hi))


SKY = {}
def sky_settings():
    w = bpy.context.scene.world
    SKY['strength'] = 0.35; SKY['node'] = None
    if w and w.node_tree:
        for n in w.node_tree.nodes:
            if n.bl_idname == 'ShaderNodeTexSky': SKY['node'] = n
            if n.bl_idname == 'ShaderNodeBackground': SKY['strength'] = n.inputs['Strength'].default_value

def sky_color(g):
    """Sky colour in the view direction, clamped just above the horizon (for haze and clouds)."""
    geo = g.n('ShaderNodeNewGeometry')
    d = g.n('ShaderNodeVectorMath', operation='SCALE'); g.set(d.inputs[0], geo.outputs['Incoming']); d.inputs['Scale'].default_value = -1
    x, y, z = g.xyz(d.outputs[0])
    c = g.n('ShaderNodeCombineXYZ'); g.set(c.inputs[0], x); g.set(c.inputs[1], y); g.set(c.inputs[2], g.m('MAXIMUM', z, 0.035))
    nv = g.n('ShaderNodeVectorMath', operation='NORMALIZE'); g.set(nv.inputs[0], c.outputs[0])
    sk = g.n('ShaderNodeTexSky')
    src = SKY.get('node')
    if src:
        for p in ('sky_type', 'sun_size', 'sun_intensity', 'sun_elevation', 'sun_rotation', 'altitude',
                  'air_density', 'aerosol_density', 'ozone_density', 'turbidity', 'ground_albedo'):
            try: setattr(sk, p, getattr(src, p))
            except Exception: pass
    sk.sun_disc = False
    g.set(sk.inputs['Vector'], nv.outputs[0])
    return sk.outputs['Color']

def finish(g, shader, D=NEAR_D, hmax=0.92, hmin=0.0):
    """Mix the surface towards the sky colour with distance and connect the output. Near objects
    (D >= NEAR_D, haze under ~6 %) skip it to save shading time."""
    if D >= NEAR_D and hmin <= 0:
        g.n('ShaderNodeOutputMaterial', {'Surface': shader}); return
    lp = g.n('ShaderNodeLightPath')
    f = g.m('SUBTRACT', 1.0, g.m('EXPONENT', g.m('MULTIPLY', lp.outputs['Ray Length'], -1.0 / D)))
    f = g.m('MINIMUM', g.m('MAXIMUM', f, hmin), hmax)
    em = g.n('ShaderNodeEmission', {'Color': sky_color(g), 'Strength': SKY['strength']})
    mx = g.n('ShaderNodeMixShader'); g.set(mx.inputs[0], f); g.set(mx.inputs[1], shader); g.set(mx.inputs[2], em)
    g.n('ShaderNodeOutputMaterial', {'Surface': mx})


# ---------------------------------------------------------------- materials
MATS = {}
def plain(name, col, rough=0.8, D=NEAR_D, metal=0.0, spec=0.5, noise=0.0, nscale=0.2, hmin=0.0):
    key_ = (name, D)
    if key_ in MATS: return MATS[key_]
    m = bpy.data.materials.new('ext_' + name); g = G(m)
    c = col
    if noise:
        tc = g.n('ShaderNodeTexCoord')
        nz = g.n('ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': nscale, 'Detail': 3.0})
        c = g.mix(nz.outputs['Fac'], tuple(max(0, v * (1 - noise)) for v in col), tuple(min(1, v * (1 + noise)) for v in col))
    b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': rough, 'Metallic': metal, 'Specular IOR Level': spec})
    finish(g, b.outputs[0], D, hmin=hmin)
    m.diffuse_color = (*col, 1)
    MATS[key_] = m; return m

def foliage(name, col):
    key_ = ('fol_' + name, NEAR_D)
    if key_ in MATS: return MATS[key_]
    m = bpy.data.materials.new('ext_' + name); g = G(m)
    tc = g.n('ShaderNodeTexCoord')
    n1 = g.n('ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': 1.3, 'Detail': 3.0})
    vo = g.n('ShaderNodeTexVoronoi', {'Vector': tc.outputs['Object'], 'Scale': 7.0})
    c = g.mix(n1.outputs['Fac'], tuple(v * 0.55 for v in col), tuple(min(1, v * 1.5) for v in col))
    c = g.mix(g.m('MULTIPLY', vo.outputs['Distance'], 0.8), c, tuple(v * 0.35 for v in col))
    bump = g.n('ShaderNodeBump', {'Height': vo.outputs['Distance'], 'Strength': 0.7, 'Distance': 0.1})
    b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': 0.85, 'Normal': bump.outputs[0]})
    finish(g, b.outputs[0])
    MATS[key_] = m; return m

def plaza_mat():
    key_ = ('plaza', NEAR_D)
    if key_ in MATS: return MATS[key_]
    m = bpy.data.materials.new('ext_plaza'); g = G(m)
    tc = g.n('ShaderNodeTexCoord'); x, y, z = g.xyz(tc.outputs['Object'])
    gl = g.m('MAXIMUM', g.m('LESS_THAN', g.m('FRACT', g.m('DIVIDE', x, 1.5)), 0.035), g.m('LESS_THAN', g.m('FRACT', g.m('DIVIDE', y, 0.75)), 0.06))
    bandx = g.m('LESS_THAN', g.m('FRACT', g.m('DIVIDE', x, 12.0)), 0.12)
    nz = g.n('ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': 0.35, 'Detail': 3.0})
    c = g.mix(nz.outputs['Fac'], (0.12, 0.11, 0.095), (0.17, 0.155, 0.135))
    c = g.mix(bandx, c, (0.075, 0.072, 0.07))
    c = g.mix(g.m('MULTIPLY', gl, 0.6), c, (0.05, 0.05, 0.05))
    b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': 0.8})
    finish(g, b.outputs[0])
    MATS[key_] = m; return m

def facade(name, walls, glass, bay=1.6, floor=3.2, wx=(0.12, 0.88), wz=(0.22, 0.92), D=NEAR_D, roof=(0.25, 0.25, 0.24),
           spandrel=None):
    """Procedural curtain-wall / punched windows. Object coordinates in metres times the object's
    'ext_k' custom property (1/scale for buildings brought in from far away)."""
    key_ = ('fac_' + name, D)
    if key_ in MATS: return MATS[key_]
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
    nz = g.xyz(geo.outputs['Normal'])[2]
    top = g.m('GREATER_THAN', g.m('ABSOLUTE', nz), 0.6)
    win = g.m('MULTIPLY', win, g.m('SUBTRACT', 1.0, top))
    cell = g.n('ShaderNodeCombineXYZ'); g.set(cell.inputs[0], g.m('FLOOR', hu)); g.set(cell.inputs[1], g.m('FLOOR', zu))
    g.set(cell.inputs[2], g.m('MULTIPLY', oi.outputs['Random'], 91.0))
    wn = g.n('ShaderNodeTexWhiteNoise', noise_dimensions='3D'); g.set(wn.inputs['Vector'], cell.outputs[0])
    r = wn.outputs['Value']
    gc = g.mix(r, glass[0], glass[1])
    gc = g.mix(g.m('GREATER_THAN', r, 0.86), gc, (0.42, 0.42, 0.40))          # blinds down
    wc = g.mix(oi.outputs['Random'], walls[0], walls[1])
    if spandrel: wc = g.mix(g.band(fz, 0.0, wz[0]), wc, spandrel)
    wc = g.mix(top, wc, roof)
    col = g.mix(win, wc, gc)
    rough = g.fmix(win, 0.75, 0.12)
    b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': rough, 'Specular IOR Level': g.fmix(win, 0.3, 0.9)})
    finish(g, b.outputs[0], D)
    m.diffuse_color = (*walls[0], 1)
    MATS[key_] = m; return m

def brick_mat(D=NEAR_D):
    """Ballpark brick with a stone band and dark arched openings (object coords, x along the wall)."""
    key_ = ('brick', D)
    if key_ in MATS: return MATS[key_]
    m = bpy.data.materials.new('ext_brick'); g = G(m)
    tc = g.n('ShaderNodeTexCoord'); x, y, z = g.xyz(tc.outputs['Object'])
    h = g.m('ADD', x, y)
    fu = g.m('FRACT', g.m('DIVIDE', h, 7.0))
    du = g.m('MULTIPLY', g.m('SUBTRACT', fu, 0.5), 7.0)                         # metres from arch axis
    rect = g.m('MULTIPLY', g.m('LESS_THAN', g.m('ABSOLUTE', du), 2.3), g.m('LESS_THAN', z, 4.2))
    circ = g.m('LESS_THAN', g.m('ADD', g.m('MULTIPLY', du, du), g.m('MULTIPLY', g.m('SUBTRACT', z, 4.2), g.m('SUBTRACT', z, 4.2))), 2.3 * 2.3)
    arch = g.m('MULTIPLY', g.m('MAXIMUM', rect, circ), g.m('GREATER_THAN', z, 0.6))
    band = g.band(z, 6.6, 7.1)
    nz = g.n('ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': 0.6, 'Detail': 2.0})
    bc = g.mix(nz.outputs['Fac'], (0.065, 0.028, 0.019), (0.095, 0.04, 0.026))
    bc = g.mix(band, bc, (0.30, 0.28, 0.24))
    # above the brick base: grey concrete and steel with rows of dark openings
    up = g.m('GREATER_THAN', z, 12.0)
    ow = g.m('MULTIPLY', g.band(g.m('FRACT', g.m('DIVIDE', z, 4.5)), 0.3, 0.78), g.band(g.m('FRACT', g.m('DIVIDE', h, 4.0)), 0.12, 0.88))
    uc = g.mix(ow, g.mix(nz.outputs['Fac'], (0.17, 0.17, 0.16), (0.21, 0.21, 0.20)), (0.03, 0.035, 0.04))
    bc = g.mix(up, bc, uc)
    arch = g.m('MULTIPLY', arch, g.m('LESS_THAN', z, 7.0))
    geo = g.n('ShaderNodeNewGeometry'); top = g.m('GREATER_THAN', g.m('ABSOLUTE', g.xyz(geo.outputs['Normal'])[2]), 0.6)
    arch = g.m('MULTIPLY', arch, g.m('SUBTRACT', 1.0, top))
    bc = g.mix(arch, bc, (0.02, 0.022, 0.024))
    bc = g.mix(top, bc, (0.2, 0.2, 0.19))
    b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': bc, 'Roughness': 0.85})
    finish(g, b.outputs[0], D)
    MATS[key_] = m; return m

def seats_mat(D=NEAR_D):
    key_ = ('seats', D)
    if key_ in MATS: return MATS[key_]
    m = bpy.data.materials.new('ext_seats'); g = G(m)
    tc = g.n('ShaderNodeTexCoord'); x, y, z = g.xyz(tc.outputs['Object'])
    aisle = g.m('LESS_THAN', g.m('FRACT', g.m('DIVIDE', x, 13.0)), 0.07)
    row = g.m('LESS_THAN', g.m('FRACT', g.m('DIVIDE', z, 0.9)), 0.35)
    c = g.mix(row, (0.018, 0.08, 0.04), (0.008, 0.03, 0.018))
    # a scattering of spectators (random muted colours on a seat grid), denser low down
    cell = g.n('ShaderNodeCombineXYZ'); g.set(cell.inputs[0], g.m('FLOOR', g.m('DIVIDE', x, 0.55))); g.set(cell.inputs[1], g.m('FLOOR', g.m('DIVIDE', z, 0.9)))
    wn = g.n('ShaderNodeTexWhiteNoise', noise_dimensions='3D'); g.set(wn.inputs['Vector'], cell.outputs[0])
    occ = g.m('GREATER_THAN', wn.outputs['Value'], g.m('ADD', 0.74, g.m('MULTIPLY', z, 0.006)))
    crowd = g.n('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); crowd.inputs[0].default_value = 1.0
    g.set(crowd.inputs[6], wn.outputs['Color']); g.set(crowd.inputs[7], (0.28, 0.25, 0.23))
    c = g.mix(occ, c, crowd.outputs[2])
    c = g.mix(aisle, c, (0.22, 0.22, 0.21))
    geo = g.n('ShaderNodeNewGeometry'); vert = g.m('LESS_THAN', g.m('ABSOLUTE', g.xyz(geo.outputs['Normal'])[2]), 0.3)
    c = g.mix(g.m('MULTIPLY', vert, 0.35), c, (0.25, 0.25, 0.24))                  # concrete risers lighter
    b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': 0.6})
    finish(g, b.outputs[0], D)
    MATS[key_] = m; return m

def lamps_mat(D=NEAR_D):
    """Light-tower head: white frame with a grid of lamp housings (object x, z)."""
    key_ = ('lamps', D)
    if key_ in MATS: return MATS[key_]
    m = bpy.data.materials.new('ext_lamps'); g = G(m)
    tc = g.n('ShaderNodeTexCoord'); x, y, z = g.xyz(tc.outputs['Object'])
    fx = g.m('SUBTRACT', g.m('FRACT', g.m('DIVIDE', g.m('ADD', x, y), 0.9)), 0.5)
    fz = g.m('SUBTRACT', g.m('FRACT', g.m('DIVIDE', z, 0.9)), 0.5)
    dot = g.m('LESS_THAN', g.m('ADD', g.m('MULTIPLY', fx, fx), g.m('MULTIPLY', fz, fz)), 0.12)
    c = g.mix(dot, (0.62, 0.62, 0.6), (0.85, 0.85, 0.78))
    b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': g.fmix(dot, 0.5, 0.15)})
    finish(g, b.outputs[0], D)
    MATS[key_] = m; return m

def screen_mat():
    """Scoreboard face: dark panel with a few soft glowing blocks (generic graphics, no text)."""
    if 'screen' in MATS: return MATS['screen']
    m = bpy.data.materials.new('ext_screen'); g = G(m)
    tc = g.n('ShaderNodeTexCoord')
    vor = g.n('ShaderNodeTexVoronoi', {'Vector': tc.outputs['Object'], 'Scale': 0.18})
    c = g.mix(g.m('GREATER_THAN', vor.outputs['Distance'], 0.35), (0.25, 0.35, 0.55), (0.04, 0.05, 0.06))
    em = g.n('ShaderNodeEmission', {'Color': c, 'Strength': 0.5})
    finish(g, em.outputs[0])
    MATS['screen'] = m; return m

def water_mat(fps, nf):
    """Glossy channel/bay water with animated ripples and wind patches."""
    m = bpy.data.materials.new('ext_water'); g = G(m)
    tc = g.n('ShaderNodeTexCoord')
    mp = g.n('ShaderNodeMapping', {'Vector': tc.outputs['Object']})
    mp.inputs['Scale'].default_value = (1.0, 1.6, 1.0)
    n1 = g.n('ShaderNodeTexNoise', {'Vector': mp.outputs[0], 'Scale': 0.9, 'Detail': 4.0, 'Roughness': 0.55}, noise_dimensions='4D')
    n2 = g.n('ShaderNodeTexNoise', {'Vector': mp.outputs[0], 'Scale': 3.5, 'Detail': 2.0}, noise_dimensions='4D')
    hgt = g.m('ADD', n1.outputs['Fac'], g.m('MULTIPLY', n2.outputs['Fac'], 0.35))
    patch = g.n('ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': 0.012, 'Detail': 2.0}, noise_dimensions='4D')
    pf = g.n('ShaderNodeMapRange', {'Value': patch.outputs['Fac'], 'From Min': 0.42, 'From Max': 0.62, 'To Min': 0.0, 'To Max': 1.0})
    bump = g.n('ShaderNodeBump', {'Height': hgt, 'Strength': g.fmix(pf.outputs[0], 0.10, 0.28), 'Distance': 0.25})
    rough = g.fmix(pf.outputs[0], 0.025, 0.09)
    col = g.mix(pf.outputs[0], (0.012, 0.035, 0.04), (0.02, 0.05, 0.055))
    b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': rough, 'IOR': 1.33, 'Normal': bump.outputs[0]})
    finish(g, b.outputs[0], NEAR_D)
    # animation: ripples evolve (W) and drift with the wind
    T = nf / fps
    for n, rate in ((n1, 0.35), (n2, 0.9), (patch, 0.03)):
        w = n.inputs['W']; w.default_value = 0.0; w.keyframe_insert('default_value', frame=1)
        w.default_value = rate * T; w.keyframe_insert('default_value', frame=nf)
    loc = mp.inputs['Location']
    loc.default_value = (0, 0, 0); loc.keyframe_insert('default_value', frame=1)
    loc.default_value = (-0.45 * T, -0.25 * T, 0); loc.keyframe_insert('default_value', frame=nf)
    linearize(m.node_tree)
    return m

def cloud_mat(i, fps, nf):
    """Emissive cumulus card: noise alpha with a soft elliptical falloff, lit top, grey base."""
    m = bpy.data.materials.new(f'ext_cloud{i}'); g = G(m)
    tc = g.n('ShaderNodeTexCoord'); u, v, _ = g.xyz(tc.outputs['UV'])
    du = g.m('MULTIPLY', g.m('SUBTRACT', u, 0.5), 2.0); dv = g.m('MULTIPLY', g.m('SUBTRACT', v, 0.42), 2.2)
    rr = g.m('ADD', g.m('MULTIPLY', du, du), g.m('MULTIPLY', dv, dv))
    fall = g.m('SUBTRACT', 1.0, rr)
    n = g.n('ShaderNodeTexNoise', {'Vector': tc.outputs['UV'], 'Scale': 3.2, 'Detail': 6.0, 'Roughness': 0.6}, noise_dimensions='4D')
    n.inputs['W'].default_value = i * 3.7
    d = g.m('ADD', g.m('MULTIPLY', fall, 0.9), g.m('MULTIPLY', g.m('SUBTRACT', n.outputs['Fac'], 0.5), 1.6))
    flat = g.m('MULTIPLY', g.m('GREATER_THAN', v, 0.2), 1.0)                   # flat-ish cloud base
    a = g.n('ShaderNodeMapRange', {'Value': d, 'From Min': 0.05, 'From Max': 0.5, 'To Min': 0.0, 'To Max': 1.0})
    alpha = g.m('MULTIPLY', a.outputs[0], flat)
    shade = g.n('ShaderNodeMapRange', {'Value': v, 'From Min': 0.15, 'From Max': 0.85, 'To Min': 0.0, 'To Max': 1.0})
    c = g.mix(g.m('ADD', shade.outputs[0], g.m('MULTIPLY', g.m('SUBTRACT', n.outputs['Fac'], 0.5), 0.8)), (0.55, 0.58, 0.64), (1.0, 0.98, 0.95))
    lum = g.n('ShaderNodeRGBToBW'); g.set(lum.inputs[0], sky_color(g))
    em = g.n('ShaderNodeEmission', {'Color': c, 'Strength': g.m('MULTIPLY', lum.outputs[0], SKY['strength'] * CLOUD_GAIN)})
    tr = g.n('ShaderNodeBsdfTransparent')
    mx = g.n('ShaderNodeMixShader'); g.set(mx.inputs[0], alpha); g.set(mx.inputs[1], tr.outputs[0]); g.set(mx.inputs[2], em.outputs[0])
    g.n('ShaderNodeOutputMaterial', {'Surface': mx})
    w = n.inputs['W']; w.keyframe_insert('default_value', frame=1)
    w.default_value = i * 3.7 + 0.012 * nf; w.keyframe_insert('default_value', frame=nf)
    linearize(m.node_tree)
    return m

def flag_mat(kind, col=(0.8, 0.3, 0.05)):
    k = ('flag', kind, col)
    if k in MATS: return MATS[k]
    m = bpy.data.materials.new(f'ext_flag_{kind}'); g = G(m)
    if kind == 'us':   # 13 stripes and a canton with a dot grid (public-domain US flag, simplified)
        tc = g.n('ShaderNodeTexCoord'); u, v, _ = g.xyz(tc.outputs['UV'])
        stripe = g.m('LESS_THAN', g.m('FRACT', g.m('MULTIPLY', v, 6.5)), 0.5)
        c = g.mix(stripe, (0.85, 0.85, 0.82), (0.55, 0.03, 0.04))
        cant = g.m('MULTIPLY', g.m('LESS_THAN', u, 0.4), g.m('GREATER_THAN', v, 0.46))
        su = g.m('SUBTRACT', g.m('FRACT', g.m('MULTIPLY', u, 15)), 0.5); sv = g.m('SUBTRACT', g.m('FRACT', g.m('MULTIPLY', v, 18)), 0.5)
        star = g.m('LESS_THAN', g.m('ADD', g.m('MULTIPLY', su, su), g.m('MULTIPLY', sv, sv)), 0.06)
        cc = g.mix(star, (0.04, 0.06, 0.25), (0.85, 0.85, 0.82))
        c = g.mix(cant, c, cc)
    else:
        c = col
    b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': 0.8})
    tl = g.n('ShaderNodeBsdfTranslucent', {'Color': c})
    mx = g.n('ShaderNodeMixShader', {0: 0.3, 1: b.outputs[0], 2: tl.outputs[0]})
    finish(g, mx.outputs[0])
    MATS[k] = m; return m


# ---------------------------------------------------------------- geometry
class MB:
    """Mesh builder: accumulate boxes / prisms / quads with per-face material slots."""
    def __init__(s): s.v = []; s.f = []; s.mi = []
    def face(s, idx, mi=0): s.f.append(idx); s.mi.append(mi)
    def box(s, x0, y0, z0, x1, y1, z1, mi=0, top=True, bottom=False):
        b = len(s.v)
        s.v += [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        for q in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)): s.face([b + i for i in q], mi)
        if top: s.face([b + 4, b + 5, b + 6, b + 7], mi)
        if bottom: s.face([b + 3, b + 2, b + 1, b + 0], mi)
    def obox(s, cx, cy, z0, w, d, h, rot, mi=0, top=True):
        """Oriented box centred at cx,cy (rot in degrees)."""
        c, sn = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        P = [(cx + dx * c - dy * sn, cy + dx * sn + dy * c) for dx, dy in ((-w/2, -d/2), (w/2, -d/2), (w/2, d/2), (-w/2, d/2))]
        s.prism(P, z0, z0 + h, mi, top)
    def prism(s, poly, z0, z1, mi=0, top=True, bottom=False):
        b = len(s.v); n = len(poly)
        s.v += [(x, y, z0) for x, y in poly] + [(x, y, z1) for x, y in poly]
        for i in range(n):
            j = (i + 1) % n; s.face([b + i, b + j, b + n + j, b + n + i], mi)
        if top: s.face([b + n + i for i in range(n)], mi)
        if bottom: s.face([b + i for i in reversed(range(n))], mi)
    def quad(s, pts, mi=0):
        b = len(s.v); s.v += list(pts); s.face(list(range(b, b + len(pts))), mi)
    def build(s, name, mats, loc=(0, 0, 0), rot=0.0, smooth=False):
        me = bpy.data.meshes.new(name); me.from_pydata(s.v, [], s.f); me.update()
        for m in mats: me.materials.append(m)
        for p, i in zip(me.polygons, s.mi): p.material_index = i; p.use_smooth = smooth
        return obj(name, me, loc, rot)

def obj(name, data, loc=(0, 0, 0), rot=0.0):
    o = bpy.data.objects.new(name, data); COL.objects.link(o); o.parent = ROOT
    o.location = loc; o.rotation_euler = (0, 0, math.radians(rot)); return o

def ico(mb, c, r, sz=1.0, mi=0, sub=1):
    """Append a low-poly icosphere (sub 1: 80 faces) to a mesh builder."""
    t = (1 + 5 ** 0.5) / 2
    V = [Vector(p).normalized() for p in ((-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
                                          (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1))]
    F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
         (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    for _ in range(sub):
        cache = {}; NF = []
        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in cache: V.append(((V[a] + V[b]) / 2).normalized()); cache[k] = len(V) - 1
            return cache[k]
        for a, b, cc in F:
            ab, bc, ca = mid(a, b), mid(b, cc), mid(cc, a); NF += [(a, ab, ca), (b, bc, ab), (cc, ca, bc), (ab, bc, ca)]
        F = NF
    base = len(mb.v)
    mb.v += [(c[0] + p.x * r, c[1] + p.y * r, c[2] + p.z * r * sz) for p in V]
    for f in F: mb.face([base + i for i in f], mi)

def cylv(mb, cx, cy, z0, z1, r, n=8, mi=0, r1=None):
    r1 = r if r1 is None else r1
    b = len(mb.v)
    for i in range(n):
        a = 2 * math.pi * i / n; mb.v.append((cx + r * math.cos(a), cy + r * math.sin(a), z0))
    for i in range(n):
        a = 2 * math.pi * i / n; mb.v.append((cx + r1 * math.cos(a), cy + r1 * math.sin(a), z1))
    for i in range(n):
        j = (i + 1) % n; mb.face([b + i, b + j, b + n + j, b + n + i], mi)
    mb.face([b + n + i for i in range(n)], mi)


# ---------------------------------------------------------------- scene parts
def ground_and_water(fps, nf):
    W = water_mat(fps, nf)
    # bay / channel water: a disc under everything (camera clip is 1000 m)
    mb = MB(); n = 96
    mb.quad([(945 * math.cos(2 * math.pi * i / n), 945 * math.sin(2 * math.pi * i / n), WZ) for i in range(n)])
    mb.build('ext_water', [W])
    asph = plain('asphalt', (0.035, 0.035, 0.038), 0.9, noise=0.25, nscale=0.5)
    conc = plain('concrete', (0.15, 0.14, 0.13), 0.85, noise=0.15, nscale=0.3)
    land = plain('land', (0.08, 0.08, 0.075), 0.9, noise=0.3, nscale=0.05)
    lawn = plain('lawn', (0.025, 0.05, 0.015), 1.0, noise=0.35, nscale=0.15)
    pave = plain('paving', (0.16, 0.145, 0.125), 0.8, noise=0.2, nscale=0.4)
    sea = plain('seawall', (0.16, 0.15, 0.14), 0.9, noise=0.3, nscale=0.6)
    mb = MB()   # south bank (our side)
    mb.quad([(-900, -900, 0), (400, -900, 0), (400, -25, 0), (175, -25, 0), (175, 55, 0), (-900, 55, 0)], 0)
    mb.build('ext_land_south', [land], loc=(0, 0, -0.02))
    # street, sidewalks, park, promenade (strips along x); 3rd Street along y
    mb = MB()
    mb.quad([(-43, 21, 0), (175, 21, 0), (175, 30, 0), (-43, 30, 0)], 0)                 # street
    mb.quad([(-43, 17.5, 0.02), (175, 17.5, 0.02), (175, 21, 0.02), (-43, 21, 0.02)], 1)     # sidewalks
    mb.quad([(-43, 30, 0.02), (175, 30, 0.02), (175, 33.5, 0.02), (-43, 33.5, 0.02)], 1)
    mb.quad([(-900, 8, 0.03), (-67, 8, 0.03), (-67, 51, 0.03), (-900, 51, 0.03)], 2)         # creek-side park west of 3rd St
    mb.quad([(-900, 51, 0.04), (-67, 51, 0.04), (-67, 55, 0.04), (-900, 55, 0.04)], 3)
    mb.quad([(-42, 33.5, 0.03), (172, 33.5, 0.03), (172, 48, 0.03), (-42, 48, 0.03)], 2)     # China Basin Park lawn
    mb.quad([(-42, 48, 0.04), (175, 48, 0.04), (175, 55, 0.04), (-42, 55, 0.04)], 3)         # promenade
    mb.quad([(-67, -900, 0.01), (-43, -900, 0.01), (-43, 55, 0.01), (-67, 55, 0.01)], 0)     # 3rd Street
    mb.quad([(-67, 170, 0.01), (-43, 170, 0.01), (-43, 900, 0.01), (-67, 900, 0.01)], 0)
    mb.quad([(-900, 58, 0.0), (-900, 55, 0.0), (-900, 55, WZ - 0.5), (-900, 58, WZ - 0.5)], 4)
    mb.quad([(-900, 55, 0.0), (175, 55, 0.0), (175, 55, WZ - 0.6), (-900, 55, WZ - 0.6)], 4)  # seawall faces
    mb.quad([(255, 170, 0.0), (-900, 170, 0.0), (-900, 170, WZ - 0.6), (255, 170, WZ - 0.6)], 4)
    mb.build('ext_streets', [asph, conc, lawn, pave, sea])
    # north bank: ballpark, South Beach and the city (shoreline turns north-north-west past the ballpark)
    mb = MB()
    mb.quad([(-900, 170, 0), (255, 170, 0), (-232, 880, 0), (-900, 880, 0)])
    mb.build('ext_land_north', [land], loc=(0, 0, -0.02))
    mb = MB()
    mb.quad([(255, 170, 0), (255, 170, WZ - 0.6), (-232, 880, WZ - 0.6), (-232, 880, 0)])
    mb.build('ext_shore_north', [sea])
    # park paths across the lawn
    mb = MB()
    for x0 in (10, 95):
        mb.quad([(x0, 33.5, 0.05), (x0 + 3, 33.5, 0.05), (x0 + 12, 48, 0.05), (x0 + 9, 48, 0.05)])
    mb.build('ext_paths', [pave])
    # railings along both seawalls, light poles on the promenade
    steel = plain('rail', (0.08, 0.09, 0.09), 0.4, metal=0.6)
    mb = MB()
    mb.box(-42, 54.6, 1.0, 175, 54.7, 1.07); mb.box(-42, 54.6, 0.45, 175, 54.65, 0.5)
    for x in range(-40, 175, 3): mb.box(x, 54.6, 0, x + 0.05, 54.68, 1.0, top=False)
    mb.box(-42, 170.3, 1.0, 250, 170.4, 1.07)
    for x in range(-42, 250, 3): mb.box(x, 170.3, 0, x + 0.05, 170.38, 1.0, top=False)
    for x in range(-35, 175, 22):
        cylv(mb, x, 51.5, 0, 6.0, 0.07, 6); mb.box(x - 0.2, 51.3, 6.0, x + 0.6, 51.7, 6.15)
    mb.build('ext_rails', [steel])

def trees():
    """Street trees and park trees: low-poly crowns, a few hundred faces each."""
    leaf = [foliage('leaf' + str(i), c) for i, c in
            enumerate(((0.018, 0.04, 0.014), (0.028, 0.048, 0.016), (0.022, 0.038, 0.02)))]
    bark = plain('bark', (0.06, 0.045, 0.035), 0.9)
    rnd = random.Random(7)
    spots = [(x + rnd.uniform(-1.5, 1.5), 31.8) for x in range(-38, 172, 13)]             # street trees
    spots += [(rnd.uniform(-35, 165), rnd.uniform(37, 45.5)) for _ in range(7)]           # park
    spots += [(x + rnd.uniform(-1, 1), 13.5) for x in range(14, 190, 11)]                   # Mission Rock plaza
    spots += [(rnd.uniform(-560, -75), rnd.uniform(14, 48)) for _ in range(34)]            # creek-side park
    mb = MB()
    for x, y in spots:
        h = rnd.uniform(6.0, 8.5); r = rnd.uniform(1.5, 2.1); mi = rnd.randrange(3) + 1
        cylv(mb, x, y, 0, h * 0.6, 0.14, 6, 0, r1=0.09)
        for k in range(7):     # irregular cluster of small lobes
            a = rnd.uniform(0, 6.28); rr = r * rnd.uniform(0.25, 0.6)
            ico(mb, (x + rr * math.cos(a), y + rr * math.sin(a), h * 0.6 + r * rnd.uniform(0.0, 0.9)),
                r * rnd.uniform(0.45, 0.62), 0.85, mi)
    o = mb.build('ext_trees', [bark] + leaf, smooth=True)
    return o

def stand_profile(depth, z0, z1, steps):
    """Seating rake from front (y=0, z0) up to the back (y=depth, z1) as (y, z) points."""
    pts = [(0, 0), (0, z0)]
    for i in range(steps):
        y0 = depth * i / steps; y1 = depth * (i + 1) / steps; z = z0 + (z1 - z0) * (i + 1) / steps
        pts += [(y0, z), (y1, z)]
    pts += [(depth, 0)]
    return pts

def add_stand(mb, L, prof, mi_seat, mi_back, y_off=0.0, z_off=0.0):
    """Extrude a profile along x (-L/2..L/2): seating faces -y; end caps and back use mi_back."""
    b = len(mb.v); n = len(prof)
    for x in (-L / 2, L / 2):
        for y, z in prof: mb.v.append((x, y + y_off, z + z_off))
    for i in range(n - 1):
        y0, z0 = prof[i]; y1, z1 = prof[i + 1]
        mi = mi_seat if (i > 0 and i < n - 2) else mi_back
        mb.face([b + i, b + i + 1, b + n + i + 1, b + n + i], mi)
    mb.face([b + n - 1, b, b + n, b + 2 * n - 1], mi_back)        # bottom/back closure
    mb.face([b + i for i in range(n)][::-1], mi_back); mb.face([b + n + i for i in range(n)], mi_back)

def ballpark(fps, nf):
    """Generic ballpark across the cove: arcade along the water, an L of stands (left and far side),
    outfield bleachers and a scoreboard on the right, light towers and flags."""
    brick, seats, steel = brick_mat(), seats_mat(), plain('steel', (0.55, 0.56, 0.55), 0.4, metal=0.3)
    roofm = plain('canopy', (0.2, 0.21, 0.21), 0.5)
    glassband = facade('suites', ((0.18, 0.18, 0.17), (0.2, 0.2, 0.19)), ((0.02, 0.03, 0.035), (0.04, 0.05, 0.06)),
                       bay=2.5, floor=5.0, wz=(0.2, 0.85))
    field = plain('field', (0.03, 0.09, 0.025), 1.0, noise=0.1, nscale=0.05)
    lamps = lamps_mat()
    # field
    mb = MB(); mb.quad([(-42, 178, 0.05), (230, 178, 0.05), (230, 362, 0.05), (-42, 362, 0.05)]); mb.build('ext_field', [field])
    # arcade wall along the cove (brick with arches) and the promenade in front of it
    mb = MB()
    mb.box(-44, 176, 0, 232, 178.5, 7.6)
    mb.box(-44, 176, 7.6, 232, 178.8, 7.9)
    o = mb.build('ext_arcade', [brick])
    # stands: profile = lower bowl + suite band + upper deck
    def stands(name, L, loc, rot):
        mb = MB()
        add_stand(mb, L, stand_profile(26, 1.0, 10.0, 13), 0, 1)                         # lower bowl
        mb.box(-L / 2, 24, 10.0, L / 2, 30, 15.5, 2)                                     # suites / club band
        add_stand(mb, L, stand_profile(26, 2.0, 18.0, 13), 0, 1, y_off=22, z_off=15.5)    # upper deck (to z 33.5)
        mb.box(-L / 2, 47.5, 33.5, L / 2, 49, 36.0, 1)                                    # rear parapet
        mb.box(-L / 2, 40, 37.0, L / 2, 52, 37.6, 3)                                      # canopy
        for x in [(-L / 2 + 4) + i * (L - 8) / max(1, int(L / 25)) for i in range(int(L / 25) + 1)]:
            mb.box(x - 0.3, 48, 33.5, x + 0.3, 48.6, 37.0, 4)
        return mb.build(name, [seats, brick, glassband, roofm, steel], loc=loc, rot=rot)
    far = stands('ext_stands_far', 175, (44, 304, 0), 0)                # along the far side, facing the cove
    left = stands('ext_stands_left', 118, (8, 244, 0), 90)            # along 3rd St, facing east
    for o in (far, left): o['ext_k'] = 1.0
    corner = MB()
    add_stand(corner, 60, stand_profile(26, 1.0, 10.0, 13), 0, 1)
    add_stand(corner, 60, stand_profile(26, 2.0, 18.0, 13), 0, 1, y_off=22, z_off=15.5)
    corner.box(-30, 24, 10.0, 30, 30, 15.5, 2)
    co = corner.build('ext_stands_corner', [seats, brick, glassband], loc=(-4, 298, 0), rot=45)
    co['ext_k'] = 1.0
    # outfield bleachers (right), facing home plate (towards -x)
    mb = MB(); add_stand(mb, 95, stand_profile(22, 1.5, 9.0, 10), 0, 1)
    ble = mb.build('ext_bleachers', [seats, brick], loc=(165, 258, 0), rot=-90)
    # scoreboard on the right-field corner, facing home plate
    mb = MB()
    mb.box(-16, -2.5, 15, 16, 2.5, 31, 0)            # cabinet
    mb.box(-14, -2.0, 31, 14, 1.5, 33.5, 0)          # crown
    for x in (-10, 10): mb.box(x - 1.2, -1.2, 0, x + 1.2, 1.2, 15, 0)
    mb.quad([(-15, -2.55, 16), (15, -2.55, 16), (15, -2.55, 30), (-15, -2.55, 30)], 1)
    mb.quad([(14, 2.55, 17), (-14, 2.55, 17), (-14, 2.55, 29), (14, 2.55, 29)], 2)        # back: framed panel
    mb.quad([(13, 2.6, 18), (-13, 2.6, 18), (-13, 2.6, 21), (13, 2.6, 21)], 3)
    cylv(mb, 0, 0, 33.5, 34.0, 2.2, 16, 2)                                                 # clock drum on the crown
    sb = mb.build('ext_scoreboard', [plain('sb_back', (0.08, 0.085, 0.085), 0.6), screen_mat(), plain('sb_panel', (0.35, 0.34, 0.31), 0.6),
                                      plain('sb_band', (0.35, 0.12, 0.03), 0.6)], loc=(150, 203, 0), rot=-155)
    # light towers: masts on the stands and behind the bleachers, heads facing the field
    mb_m = MB(); mb_h = MB()
    towers = [(-10 + i * 42, 352, 33.5, 0) for i in range(5)] + [(-40.5, 200 + i * 45, 33.5, 90) for i in range(3)] + \
             [(200, 215, 9, 90 + 35), (200, 300, 9, 90 + 10)]
    for x, y, z, ang in towers:
        top = 58.0
        cylv(mb_m, x, y, z, top, 0.55, 8, 0, r1=0.4)
        c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        hw, hd, hh = 5.0, 0.6, 3.6
        P = [(x + dx * c - dy * s, y + dx * s + dy * c) for dx, dy in ((-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd))]
        mb_h.prism(P, top - 0.5, top - 0.5 + hh)
    mb_m.build('ext_tower_masts', [steel]); mb_h.build('ext_tower_heads', [lamps])
    # flags along the far stands' parapet and on the scoreboard
    cols = [(0.75, 0.22, 0.02), (0.02, 0.02, 0.02), (0.75, 0.70, 0.55)]
    k = 0
    for i, x in enumerate(range(-30, 130, 20)):
        flag(f'ext_flag_far{i}', (x, 352.5, 36.0), 4.0, 2.4, 0.0, flag_mat('c' + str(i % 3), cols[i % 3]), pole=5.0, speed=0.35 + 0.05 * (i % 3))
    flag('ext_flag_sb', (150 + 0.0, 203, 34.0), 4.5, 2.6, 0.0, flag_mat('us'), pole=6.0, speed=0.4)
    for i, y in enumerate(range(195, 300, 26)):
        flag(f'ext_flag_left{i}', (-41, y, 36.0), 4.0, 2.4, 90, flag_mat('c' + str((i + 1) % 3), cols[(i + 1) % 3]), pole=5.0, speed=0.4)

def park_flag():
    flag('ext_flag_park', (62, 46.5, 0), 4.2, 2.6, 0.0, flag_mat('us'), pole=13.0, speed=0.45)

def flag(name, base, w, h, rot, mat, pole=6.0, speed=0.4):
    """Flag on a pole, waving via a Wave modifier weighted away from the pole."""
    mb = MB(); cylv(mb, 0, 0, 0, pole + 0.2, 0.06, 6); mb.build(name + '_pole', [plain('pole', (0.5, 0.5, 0.5), 0.4)], loc=base, rot=rot)
    nx, nz = 10, 5
    V = [(0.05 + w * i / nx, 0, pole - h + h * j / nz) for j in range(nz + 1) for i in range(nx + 1)]
    F = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(nz) for i in range(nx)]
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update()
    uv = me.uv_layers.new(name='UVMap')
    for p in me.polygons:
        for li in p.loop_indices:
            vx, _, vz = V[me.loops[li].vertex_index]; uv.data[li].uv = ((vx - 0.05) / w, (vz - (pole - h)) / h)
    me.materials.append(mat)
    o = obj(name, me, base, rot)
    vg = o.vertex_groups.new(name='free')
    for i, (vx, _, _) in enumerate(V): vg.add([i], min(1.0, ((vx - 0.05) / w) ** 1.3), 'REPLACE')
    md = o.modifiers.new('wave', 'WAVE')
    md.use_x = True; md.use_y = False; md.use_normal = False
    md.height = 0.35 * w / 4; md.width = w * 0.45; md.narrowness = 1.2; md.speed = speed * 0.35
    md.start_position_object = None; md.vertex_group = 'free'
    # wave along local x: displace in local y (modifier displaces along z by default -> rotate a helper)
    md.use_normal = True; md.use_normal_y = True; md.use_normal_x = False; md.use_normal_z = False
    md.time_offset = -random.Random(name).uniform(0, 40)
    md.height = 0.6 * w / 4; md.narrowness = 0.8
    # the flag also swings about its pole as the gusts shift
    fps, nf = FRAMES; ph = random.Random(name + 's').uniform(0, 6.28)
    for f in range(1, nf + 1, 6):
        t = f / fps
        o.rotation_euler.z = math.radians(rot + 14 * math.sin(2 * math.pi * 0.21 * t + ph) + 6 * math.sin(2 * math.pi * 0.57 * t + 2 * ph))
        o.keyframe_insert('rotation_euler', frame=f, index=2)
    return o

def city():
    """South Beach mid-rises behind the ballpark, Mission Bay blocks west of the bridge, the
    downtown skyline (brought in to ~880 m), the tower in the east view, and Pier 48."""
    rnd = random.Random(11)
    pal_w = [((0.22, 0.21, 0.19), (0.28, 0.27, 0.25)), ((0.15, 0.14, 0.12), (0.19, 0.17, 0.15)),
             ((0.25, 0.25, 0.24), (0.17, 0.18, 0.19)), ((0.13, 0.065, 0.045), (0.17, 0.085, 0.055))]
    glass = ((0.03, 0.045, 0.06), (0.07, 0.085, 0.10))
    mats_mid = [facade(f'mid{i}', pal_w[i], glass, D=MID_D) for i in range(len(pal_w))]
    mat_cw = facade('cw', ((0.10, 0.12, 0.14), (0.14, 0.16, 0.18)), ((0.06, 0.08, 0.10), (0.10, 0.12, 0.14)), bay=1.5, floor=3.6,
                    wx=(0.04, 0.96), wz=(0.1, 0.95), spandrel=(0.12, 0.13, 0.14), D=MID_D)
    near_mats = [facade(f'near{i}', pal_w[i], glass) for i in range(len(pal_w))]
    near_cw = facade('near_cw', ((0.10, 0.12, 0.14), (0.14, 0.16, 0.18)), ((0.06, 0.08, 0.10), (0.10, 0.12, 0.14)), bay=1.5, floor=3.6,
                     wx=(0.04, 0.96), wz=(0.1, 0.95), spandrel=(0.12, 0.13, 0.14))
    def bld(name, x, y, w, d, h, m, rot=0.0, k=1.0):
        mb = MB(); mb.box(-w / 2, -d / 2, 0, w / 2, d / 2, h); o = mb.build(name, [m], loc=(x, y, 0), rot=rot); o['ext_k'] = k
        return o
    def on_land(x, y): return y > 175 and x < 255 - 0.685 * (y - 170) - 10
    # South Beach / SoMa behind the ballpark
    i = 0
    for y in range(385, 700, 45):
        for x in range(-420, 260, 38):
            xx, yy = x + rnd.uniform(-6, 6), y + rnd.uniform(-8, 8)
            if not on_land(xx, yy) or (xx > -48 and yy < 372) or abs(xx + 55) < 34: continue      # keep 3rd Street clear
            h = rnd.choice([12, 16, 20, 24, 28, 34, 40]) + rnd.uniform(-2, 2)
            if rnd.random() < 0.08: h += 25
            bld(f'ext_sb{i}', xx, yy, rnd.uniform(22, 34), rnd.uniform(18, 30), h, rnd.choice(mats_mid + [mat_cw])); i += 1
    # north bank west of the bridge (brick warehouses and mid-rises along the channel)
    for j, x in enumerate(range(-90, -620, -34)):
        h = rnd.choice([14, 18, 22, 26, 32, 40]); m = mats_mid[3] if rnd.random() < 0.35 else rnd.choice(mats_mid)
        bld(f'ext_nw{j}', x, 196 + rnd.uniform(-4, 6), 30, 40, h, m)
    # Mission Bay blocks on our side, west of 3rd Street
    for j, x in enumerate(range(-95, -620, -40)):
        bld(f'ext_mb{j}', x - 15, -16 + rnd.uniform(-4, 2), 34, 44, rnd.choice([22, 26, 30, 36, 45, 55]), rnd.choice(mats_mid + [mat_cw]))
    # Mission Rock tower that half-blocks the east window, plus a lower block and Pier 48's shed
    bld('ext_tower_east', 118, -36, 36, 40, 80, near_cw)
    bld('ext_block_east', 72, -26, 44, 50, 22, near_mats[0])
    bld('ext_block_east2', 172, -40, 36, 40, 38, near_mats[2])
    mb = MB(); mb.quad([(5, -60, 0.03), (200, -60, 0.03), (200, 17.5, 0.03), (5, 17.5, 0.03)]); mb.build('ext_plaza', [plaza_mat()])
    # planters with shrubs and benches on the plaza
    mb = MB(); rnd2 = random.Random(3)
    planter = plain('planter', (0.12, 0.115, 0.105), 0.8)
    for x, y, w, d in ((22, 4, 7, 2.2), (40, -2, 9, 2.4), (58, 9, 6, 2.0), (95, 12, 10, 2.2), (150, 8, 8, 2.2), (175, -5, 6, 6)):
        mb.box(x - w / 2, y - d / 2, 0, x + w / 2, y + d / 2, 0.55, 0)
        for k in range(int(w / 1.2)):
            ico(mb, (x - w / 2 + 0.6 + k * 1.2 + rnd2.uniform(-0.2, 0.2), y + rnd2.uniform(-0.3, 0.3), 0.8), rnd2.uniform(0.45, 0.65), 0.75, 1)
    for x, y in ((30, 8), (48, 6), (110, 6), (130, 10)): mb.box(x - 1.0, y - 0.25, 0.4, x + 1.0, y + 0.25, 0.46, 2)
    mb.build('ext_planters', [planter, foliage('shrub', (0.03, 0.05, 0.018)), plain('bench', (0.2, 0.13, 0.08), 0.6)], smooth=False)
    shed = plain('shed', (0.26, 0.28, 0.26), 0.7, noise=0.1)
    mb = MB(); mb.box(200, -140, 0, 380, -40, 11)
    mb.prism([(200, -140), (380, -140), (380, -40), (200, -40)], 11, 11.2)
    mb.build('ext_pier48', [shed])
    pier = plain('pierdeck', (0.15, 0.14, 0.13), 0.9)
    mb = MB(); mb.box(175, -150, WZ, 400, -25, 0.05); mb.build('ext_pier48_deck', [pier])
    # downtown skyline, far left; real distance 1.4-2.2 km, placed at 820-900 m and scaled
    D = 1500.0
    dmats = [facade(f'dt{i}', pal_w[i % 3], glass, D=D) for i in range(3)] + \
            [facade('dtcw', ((0.12, 0.14, 0.16), (0.16, 0.18, 0.2)), ((0.08, 0.10, 0.12), (0.12, 0.14, 0.16)), bay=1.5, floor=3.6,
                    wx=(0.04, 0.96), wz=(0.1, 0.95), D=D)]
    towers = [(112, 1.30, 120), (116, 1.55, 160), (119, 1.45, 190), (121, 1.7, 230), (124, 1.62, 326), (126, 1.55, 200),
              (128, 1.75, 240), (130, 1.5, 180), (133, 1.8, 260), (135, 1.65, 210), (138, 1.9, 200), (141, 1.6, 150),
              (144, 1.75, 170), (147, 1.85, 140), (150, 1.6, 120), (118, 1.9, 140), (127, 2.1, 175), (139, 2.2, 150),
              (108, 1.25, 90), (153, 1.5, 100), (157, 1.4, 90), (110, 1.6, 110)]
    for j, (phi, dist, h) in enumerate(towers):
        R = 880 + 25 * math.sin(j * 1.7); s = R / (dist * 1000.0)
        hh = EYE + (h - EYE) * s
        x, y = R * math.cos(math.radians(phi)), R * math.sin(math.radians(phi))
        w = rnd.uniform(30, 55) * s
        if h == 326:   # tall tapered tower with a rounded crown
            mb = MB(); n = 12
            for a in range(10):
                z0 = hh * a / 10; z1 = hh * (a + 1) / 10
                r0 = w * 0.55 * (1 - 0.35 * (a / 10) ** 2); r1 = w * 0.55 * (1 - 0.35 * ((a + 1) / 10) ** 2)
                if a == 9: r1 *= 0.55
                cylv(mb, 0, 0, z0, z1, r0, n, 0, r1=r1)
            o = mb.build(f'ext_dt{j}', [dmats[3]], loc=(x, y, 0)); o['ext_k'] = 1 / s
        else:
            bld(f'ext_dt{j}', x, y, w, w * rnd.uniform(0.7, 1.2), hh, rnd.choice(dmats), rot=rnd.uniform(-10, 10), k=1 / s)
    # a few closer high-rises (Rincon Hill / South Beach towers)
    for j, (phi, R, h) in enumerate(((100, 640, 95), (104, 700, 110), (97, 560, 70), (109, 660, 85), (93, 600, 55))):
        x, y = R * math.cos(math.radians(phi)), R * math.sin(math.radians(phi))
        bld(f'ext_hr{j}', x, y, 26, 26, h, rnd.choice(mats_mid + [mat_cw]), rot=rnd.uniform(-8, 8))

def bay_bridge_and_hills():
    """Bay Bridge (west span) from the shore on the left out to the island, and the East Bay hills,
    all at 860-935 m with angular sizes matching their real 1.8-15 km distances."""
    steelb = plain('baybridge', (0.12, 0.13, 0.14), 0.5, D=3200.0)
    hillm = plain('hills', (0.10, 0.11, 0.08), 1.0, D=600.0, noise=0.3, nscale=0.02, hmin=0.55)
    isl = plain('island', (0.07, 0.09, 0.05), 1.0, D=1100.0, noise=0.3, nscale=0.05)
    A = Vector((-213, 854)); B = Vector((256, 894))
    def P(t): return A + (B - A) * t
    def real_d(t): return 1800 + 1700 * t                 # metres, nearest tower ~1.9 km
    def zang(t, hreal):                                   # height in the scene for a real height above water
        R = P(t).length; return EYE + (hreal - 14.0) * R / real_d(t) * 1.5     # exaggerated 1.5x to read over the stands
    mb = MB()
    N = 40
    for i in range(N):   # deck (box segments)
        t0, t1 = i / N, (i + 1) / N; p0, p1 = P(t0), P(t1)
        z0, z1 = zang(t0, 58), zang(t1, 58)
        d = (p1 - p0).normalized(); nrm = Vector((-d.y, d.x)) * 1.2
        th0 = 1.6 * P(t0).length / real_d(t0)
        b = len(mb.v)
        for (p, z) in ((p0, z0), (p1, z1)):
            mb.v += [(p.x - nrm.x, p.y - nrm.y, z - th0), (p.x + nrm.x, p.y + nrm.y, z - th0), (p.x + nrm.x, p.y + nrm.y, z), (p.x - nrm.x, p.y - nrm.y, z)]
        for q in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)): mb.face([b + k for k in q])
    tw = [0.1, 0.36, 0.64, 0.9]
    for t in tw:
        p = P(t); top = zang(t, 160); sc = p.length / real_d(t)
        for off in (-1.3, 1.3):
            d = (B - A).normalized(); nrm = Vector((-d.y, d.x)) * off
            mb.box(p.x + nrm.x - 1.6, p.y + nrm.y - 1.6, WZ, p.x + nrm.x + 1.6, p.y + nrm.y + 1.6, top)
        mb.box(p.x - 1.5, p.y - 1.8, top - 6 * sc, p.x + 1.5, p.y + 1.8, top - 3 * sc)
    # centre anchorage
    p = P(0.5); mb.box(p.x - 6, p.y - 3, WZ, p.x + 6, p.y + 3, zang(0.5, 90))
    # main cables: catenaries between towers / anchorages
    pts = [0.0, 0.1, 0.36, 0.5, 0.64, 0.9, 1.0]
    tops = [zang(0, 58), zang(0.1, 160), zang(0.36, 160), zang(0.5, 90), zang(0.64, 160), zang(0.9, 160), zang(1.0, 58)]
    for a in range(len(pts) - 1):
        for k in range(10):
            u0, u1 = k / 10, (k + 1) / 10
            def cz(u): return tops[a] + (tops[a + 1] - tops[a]) * u - (tops[a] + tops[a + 1] - 2 * zang(pts[a] + (pts[a+1]-pts[a]) * u, 64)) * 2 * u * (1 - u) * (1 if 0 < a < 5 and a != 2 and a != 3 else 0.4)
            t0 = pts[a] + (pts[a + 1] - pts[a]) * u0; t1 = pts[a] + (pts[a + 1] - pts[a]) * u1
            p0, p1 = P(t0), P(t1); z0, z1 = cz(u0), cz(u1)
            mb.quad([(p0.x, p0.y, z0), (p1.x, p1.y, z1), (p1.x, p1.y, z1 + 0.5), (p0.x, p0.y, z0 + 0.5)])
    mb.build('ext_baybridge', [steelb])
    # island at the far end of the span
    mb = MB(); n = 14
    c = Vector((330, 870)); poly = []
    for i in range(n):
        a = math.pi * i / (n - 1)
        poly.append((c.x + 120 * math.cos(a) * -1, c.y + 30 * math.sin(a) - 20, EYE + (95 - 14) * 900 / 3900 * max(0.0, math.sin(a)) ** 0.7))
    mb.v += [(x, y, WZ) for x, y, _ in poly] + [(x, y, z) for x, y, z in poly]
    for i in range(n - 1): mb.face([i, i + 1, n + i + 1, n + i])
    mb.build('ext_island', [isl])
    # East Bay hills ring (real ~10-20 km): a strip at 935 m from phi -70 to 96 degrees
    mb = MB(); n = 80; rnd = random.Random(5)
    phis = [-70 + 166 * i / (n - 1) for i in range(n)]
    hz = [EYE + 935 * math.tan(math.radians(0.25 + 0.9 * (0.5 + 0.5 * math.sin(math.radians(p) * 3.1 + 1.0)) *
                                            (0.6 + 0.4 * math.sin(math.radians(p) * 7.3)) + rnd.uniform(0, 0.12))) - EYE + 2 for p in phis]
    for i, p in enumerate(phis):
        a = math.radians(p); mb.v += [(935 * math.cos(a), 935 * math.sin(a), WZ - 1), (935 * math.cos(a), 935 * math.sin(a), hz[i])]
    for i in range(n - 1): mb.face([2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1])
    o = mb.build('ext_hills', [hillm])
    o.visible_shadow = False

def vehicles(fps, nf):
    rnd = random.Random(21); T = nf / fps
    body_cols = [(0.6, 0.6, 0.6), (0.05, 0.05, 0.05), (0.35, 0.35, 0.37), (0.5, 0.04, 0.03), (0.7, 0.7, 0.68),
                 (0.06, 0.1, 0.25), (0.2, 0.2, 0.2), (0.8, 0.8, 0.8)]
    glassm = plain('carglass', (0.01, 0.012, 0.015), 0.1, spec=0.9)
    tyre = plain('tyre', (0.015, 0.015, 0.015), 0.8)
    bodies = [plain(f'car{i}', c, 0.3, spec=0.7) for i, c in enumerate(body_cols)]
    def car_mesh(name, kind):
        mb = MB()
        L, W = (4.5, 1.8) if kind == 'car' else (5.0, 2.0) if kind == 'suv' else (10.0, 2.5)
        Hb = 0.85 if kind == 'car' else 1.05 if kind == 'suv' else 2.4
        mb.box(-L / 2, -W / 2, 0.3, L / 2, W / 2, Hb, 0)
        if kind != 'bus':
            ch = Hb + (0.55 if kind == 'car' else 0.7)
            cab = [(-L * 0.28, -W / 2 + 0.08), (L * 0.18, -W / 2 + 0.08), (L * 0.18, W / 2 - 0.08), (-L * 0.28, W / 2 - 0.08)]
            mb.prism(cab, Hb, ch, 1, top=False); mb.quad([(x, y, ch) for x, y in cab], 0)
        else:
            mb.box(-L / 2 + 0.2, -W / 2 - 0.01, 1.4, L / 2 - 0.2, W / 2 + 0.01, 2.2, 1)
        for x in (-L * 0.32, L * 0.32):
            for y in (-W / 2, W / 2 - 0.25):
                mb.box(x - 0.33, y, 0, x + 0.33, y + 0.25, 0.62, 2)
        return mb
    cars = []
    def lane(prefix, axis, fixed, start, end, speed, count, z=0.0, show=None):
        L = end - start
        offs = sorted(rnd.uniform(0, 1) for _ in range(count))
        for i, o0 in enumerate(offs):
            kind = 'bus' if rnd.random() < 0.06 else 'suv' if rnd.random() < 0.35 else 'car'
            mb = car_mesh(prefix, kind)
            mats = [rnd.choice(bodies), glassm, tyre]
            sp = speed * rnd.uniform(0.9, 1.08)
            p0 = start + L * o0
            rot = (0 if speed > 0 else 180) if axis == 'x' else (90 if speed > 0 else -90)
            o = mb.build(f'{prefix}{i}', mats, rot=rot)
            for f, p in ((1, p0), (nf, p0 + sp * (nf - 1) / fps)):
                o.location = (p, fixed, z) if axis == 'x' else (fixed, p, z)
                o.keyframe_insert('location', frame=f)
            linearize(o); cars.append(o)
            if show:   # only visible while on this stretch of road (constant keys on hide_render)
                vis = [show[0] <= p0 + sp * (f - 1) / fps <= show[1] for f in range(1, nf + 1)]
                if not any(vis): o.hide_render = True; continue
                for f in range(1, nf + 1):
                    if f == 1 or vis[f - 1] != vis[f - 2]:
                        o.hide_render = not vis[f - 1]; o.keyframe_insert('hide_render', frame=f)
    # 3rd Street and the bridge: two lanes each way, cars spread over ~900 m of road
    lane('ext_car_n1_', 'y', -49.0, -500, 400, 10.0, 10, 0.02, show=(-900, 600))
    lane('ext_car_n2_', 'y', -52.5, -500, 400, 9.0, 9, 0.02, show=(-900, 600))
    lane('ext_car_s1_', 'y', -57.5, -300, 600, -10.0, 10, 0.02)
    lane('ext_car_s2_', 'y', -61.0, -300, 600, -9.0, 8, 0.02)
    # the street along the park, from 3rd Street to the end of the block
    lane('ext_car_e_', 'x', 23.3, -150, 175, 7.5, 6, show=(-47, 178))
    lane('ext_car_w_', 'x', 27.6, -30, 300, -7.0, 6, show=(-47, 178))
    return cars

def bridge3rd():
    """Lefty O'Doul style bascule: deck with side trusses and an overhead counterweight on a steel
    frame at the ballpark end."""
    st = plain('bridge_steel', (0.18, 0.22, 0.24), 0.5, metal=0.2)
    conc = plain('bridge_conc', (0.12, 0.118, 0.11), 0.85, noise=0.2)
    asph = plain('asphalt', (0.035, 0.035, 0.038), 0.9, noise=0.25, nscale=0.5)
    mb = MB()
    mb.box(-67, 55, -0.9, -43, 170, 0.0, 1)                               # deck slab
    mb.quad([(-66.5, 55, 0.01), (-43.5, 55, 0.01), (-43.5, 170, 0.01), (-66.5, 170, 0.01)], 2)
    for x in (-67.2, -43.6):                                              # side trusses
        mb.box(x, 55, 0, x + 0.8, 170, 0.4, 0); mb.box(x, 55, 2.6, x + 0.8, 170, 3.0, 0)
        for k in range(24):
            y0 = 55 + k * 115 / 24; y1 = y0 + 115 / 24
            b = len(mb.v)
            mb.v += [(x, y0, 0.4), (x + 0.8, y0, 0.4), (x + 0.8, y1, 2.6), (x, y1, 2.6)]
            mb.face([b, b + 1, b + 2, b + 3], 0)
            mb.box(x, y0, 0.4, x + 0.8, y0 + 0.3, 2.6, 0, top=False)
    for x in (-68, -43.2):                                                # piers
        mb.box(x - 1, 52, WZ - 1, x + 1.2, 58, 0.0, 1); mb.box(x - 1, 166, WZ - 1, x + 1.2, 172, 0.0, 1)
    # counterweight frame (four legs) and the concrete block above the north end of the span
    for x in (-67.6, -43.6):
        for y in (158, 172):
            mb.box(x - 0.6, y - 0.6, 0, x + 0.6, y + 0.6, 17.0, 0)
        mb.box(x - 0.6, 158, 15.8, x + 0.6, 172, 17.0, 0)
    for x in (-67.6, -43.6):                                              # one concrete counterweight over each truss
        mb.box(x - 2.4, 160, 17.0, x + 2.4, 170, 23.5, 1)
    mb.box(-68.2, 164.4, 15.8, -43.0, 165.6, 17.0, 0)                    # cross girder
    o = mb.build('ext_bridge3rd', [st, conc, asph])
    # bridge railings
    mb = MB()
    for x in (-66.7, -44.0):
        mb.box(x, 55, 1.0, x + 0.1, 170, 1.1)
    mb.build('ext_bridge_rail', [plain('rail', (0.08, 0.09, 0.09), 0.4, metal=0.6)])

def boats(fps, nf):
    rnd = random.Random(33); T = nf / fps
    hullc = [(0.75, 0.08, 0.03), (0.85, 0.65, 0.04), (0.9, 0.35, 0.03), (0.05, 0.4, 0.45), (0.8, 0.8, 0.78)]
    skin = plain('skin', (0.45, 0.30, 0.22), 0.6); jacket = plain('pfd', (0.85, 0.25, 0.02), 0.7)
    dark = plain('paddle', (0.05, 0.05, 0.05), 0.4)
    # kayaks (hull + paddler + paddle that rocks side to side)
    kay = [(-10, 92, 1.5), (35, 128, -1.3), (60, 140, -1.2), (-25, 110, 1.7), (95, 85, 1.1)]
    for i, (x0, y0, sp) in enumerate(kay):
        mb = MB()
        hw, L = 0.33, 4.6 if i != 2 else 5.2
        prof = [(-L / 2, 0), (-L * 0.3, hw), (L * 0.3, hw), (L / 2, 0), (L * 0.3, -hw), (-L * 0.3, -hw)]
        mb.prism(prof, WZ - 0.12, WZ + 0.22, 0)
        cylv(mb, 0, 0, WZ + 0.22, WZ + 0.8, 0.2, 6, 1, r1=0.17)
        ico(mb, (0, 0, WZ + 0.97), 0.13, 1.0, 2, 0)
        o = mb.build(f'ext_kayak{i}', [plain(f'hull{i}', hullc[i % len(hullc)], 0.35), jacket, skin], rot=0 if sp > 0 else 180)
        o.location = (x0, y0, 0); o.keyframe_insert('location', frame=1)
        o.location = (x0 + sp * (nf - 1) / fps, y0 + rnd.uniform(-2, 2), 0); o.keyframe_insert('location', frame=nf)
        linearize(o)
        pm = MB(); pm.box(-0.03, -1.1, -0.02, 0.03, 1.1, 0.02); pm.box(-0.12, -1.1, -0.03, 0.12, -0.85, 0.03); pm.box(-0.12, 0.85, -0.03, 0.12, 1.1, 0.03)
        p = pm.build(f'ext_paddle{i}', [dark]); p.parent = o; p.location = (0.25, 0, WZ + 0.62)
        ph = rnd.uniform(0, 6.28); rate = rnd.uniform(0.75, 0.95)
        for f in range(1, nf + 1, 3):
            t = f / fps
            p.rotation_euler = (math.radians(32) * math.sin(2 * math.pi * rate * t + ph), math.radians(10) * math.cos(2 * math.pi * rate * t + ph), 0)
            p.keyframe_insert('rotation_euler', frame=f)
        for f in range(1, nf + 1, 6):
            t = f / fps
            o.rotation_euler = (math.radians(3) * math.sin(2 * math.pi * rate * t + ph), 0, math.radians(0 if sp > 0 else 180))
            o.keyframe_insert('rotation_euler', frame=f)
    # harbour launch crossing the cove with a wake
    mb = MB()
    L = 8.0
    prof = [(-L / 2, -1.3), (L * 0.25, -1.3), (L / 2, 0), (L * 0.25, 1.3), (-L / 2, 1.3)]
    mb.prism(prof, WZ - 0.3, WZ + 0.9, 0)
    mb.box(-L * 0.35, -0.9, WZ + 0.9, L * 0.05, 0.9, WZ + 2.4, 1)
    mb.box(-L * 0.36, -0.95, WZ + 2.4, L * 0.07, 0.95, WZ + 2.5, 0)
    boat = mb.build('ext_launch', [plain('launch_hull', (0.75, 0.75, 0.72), 0.3), plain('launch_cabin', (0.05, 0.06, 0.07), 0.15, spec=0.9)])
    sp = 4.2; x0 = -28; y0 = 118
    boat.location = (x0, y0, 0); boat.keyframe_insert('location', frame=1)
    boat.location = (x0 + sp * (nf - 1) / fps, y0 - 6, 0); boat.keyframe_insert('location', frame=nf)
    boat.rotation_euler = (0, 0, math.radians(-4.5)); linearize(boat)
    wake = MB()
    wake.quad([(-L / 2, -1.2, WZ + 0.02), (-L / 2, 1.2, WZ + 0.02), (-L / 2 - 30, 9.0, WZ + 0.02), (-L / 2 - 30, -9.0, WZ + 0.02)])
    wm = bpy.data.materials.new('ext_wake'); g = G(wm)
    tc = g.n('ShaderNodeTexCoord'); x, y, _ = g.xyz(tc.outputs['Object'])
    edge = g.m('ABSOLUTE', g.m('DIVIDE', y, g.m('ADD', g.m('MULTIPLY', g.m('ABSOLUTE', g.m('ADD', x, L / 2)), 0.27), 1.2)))
    nz = g.n('ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': 1.2, 'Detail': 3.0})
    lines = g.m('MULTIPLY', g.m('POWER', edge, 6.0), g.m('SUBTRACT', 1.0, g.m('DIVIDE', g.m('ABSOLUTE', g.m('ADD', x, L / 2)), 30.0)))
    a = g.m('MINIMUM', g.m('MULTIPLY', g.m('ADD', lines, g.m('MULTIPLY', g.m('GREATER_THAN', g.m('ADD', x, L / 2 + 8), 0), 0.5)),
                             g.m('MULTIPLY', nz.outputs['Fac'], 1.6)), 0.85)
    a = g.m('MULTIPLY', a, g.m('LESS_THAN', edge, 1.0))
    b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': (0.75, 0.78, 0.78), 'Roughness': 0.5})
    tr = g.n('ShaderNodeBsdfTransparent')
    mx = g.n('ShaderNodeMixShader'); g.set(mx.inputs[0], a); g.set(mx.inputs[1], tr.outputs[0]); g.set(mx.inputs[2], b.outputs[0])
    g.n('ShaderNodeOutputMaterial', {'Surface': mx})
    w = wake.build('ext_wake', [wm]); w.parent = boat; w.visible_shadow = False
    # a sailboat out on the Bay
    mb = MB()
    mb.prism([(-4, -1), (3, -1), (4.5, 0), (3, 1), (-4, 1)], WZ - 0.2, WZ + 0.8, 0)
    mb.quad([(0.3, 0, WZ + 1.2), (0.3, 0, WZ + 13), (-3.8, 0, WZ + 1.3)], 1)
    mb.quad([(0.6, 0, WZ + 1.2), (0.6, 0, WZ + 11), (4.2, 0, WZ + 1.2)], 1)
    sb = mb.build('ext_sailboat', [plain('sb_hull', (0.8, 0.8, 0.78), 0.3), plain('sail', (0.85, 0.85, 0.82), 0.7)])
    sb.location = (420, 360, 0); sb.keyframe_insert('location', frame=1)
    sb.location = (420 - 3.5 * T, 360 + 1.0 * T, 0); sb.keyframe_insert('location', frame=nf); linearize(sb)
    sb.rotation_euler = (0, math.radians(-8), math.radians(165))

def people(fps, nf):
    rnd = random.Random(44)
    cols = [(0.1, 0.1, 0.12), (0.6, 0.1, 0.05), (0.15, 0.25, 0.45), (0.75, 0.72, 0.65), (0.1, 0.3, 0.15), (0.5, 0.45, 0.4)]
    skin = plain('skin', (0.45, 0.30, 0.22), 0.6)
    walkers = [(-30, 51.0, 1.3), (20, 50.0, -1.4), (60, 52.5, 2.8), (100, 49.5, -1.2), (-5, 52.0, 1.5), (130, 51.0, -2.6),
               (5, 172.5, 1.2), (70, 173.5, -1.3), (40, 19.0, 1.4), (-15, 32.0, -1.3), (25, 0.0, 1.2), (90, 5.0, -1.4),
               (140, 2.0, 1.3), (60, 14.5, -1.25)]
    for i, (x0, y, sp) in enumerate(walkers):
        mb = MB(); c = rnd.randrange(len(cols))
        cylv(mb, 0, 0, 0, 0.85, 0.13, 6, 0, r1=0.15)             # legs
        cylv(mb, 0, 0, 0.85, 1.48, 0.2, 6, 1, r1=0.17)           # torso
        ico(mb, (0, 0, 1.62), 0.11, 1.1, 2, 0)
        o = mb.build(f'ext_person{i}', [plain(f'pants{i % 3}', cols[(c + 2) % len(cols)], 0.8), plain(f'top{c}', cols[c], 0.8), skin])
        o.location = (x0, y, 0.04); o.keyframe_insert('location', frame=1)
        o.location = (x0 + sp * (nf - 1) / fps, y, 0.04); o.keyframe_insert('location', frame=nf); linearize(o)
        for f in range(1, nf + 1, 4):   # bob
            t = f / fps; o.delta_location = (0, 0, 0.03 * abs(math.sin(math.pi * 1.9 * abs(sp) / 1.3 * t + i)))
            o.keyframe_insert('delta_location', frame=f, index=2)
    for i, (x0, y, sp) in enumerate(((-20, 50.5, 5.5), (120, 52.0, -5.0))):     # cyclists
        mb = MB()
        mb.box(-0.85, -0.03, 0.3, 0.85, 0.03, 0.75, 0)
        cylv(mb, 0, 0, 0.9, 1.5, 0.2, 6, 1, r1=0.17); ico(mb, (0.15, 0, 1.65), 0.12, 1.0, 1, 1)
        o = mb.build(f'ext_cyclist{i}', [plain('paddle', (0.05, 0.05, 0.05), 0.4), plain(f'top{i + 3}', cols[i + 3], 0.8)], rot=0 if sp > 0 else 180)
        o.location = (x0, y, 0.04); o.keyframe_insert('location', frame=1)
        o.location = (x0 + sp * (nf - 1) / fps, y, 0.04); o.keyframe_insert('location', frame=nf); linearize(o)

def gulls(fps, nf):
    """A few gulls circling over the cove, flapping and gliding."""
    rnd = random.Random(55)
    white = plain('gull', (0.75, 0.75, 0.74), 0.6); grey = plain('gullwing', (0.38, 0.40, 0.42), 0.6)
    spec = [((-5, 70, 16), 26, 0.22, 1), ((30, 95, 22), 35, -0.17, 1), ((-12, 34, 13), 13, 0.42, 1), ((55, 120, 28), 40, 0.14, 1),
            ((8, 30, 16), 11, -0.5, 1), ((-40, 48, 19), 16, 0.33, 1)]
    for i, (c, r, w, _) in enumerate(spec):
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
            bo.location = (c[0] + r * math.cos(a), c[1] + r * 0.6 * math.sin(a), c[2] + 1.5 * math.sin(0.5 * t + i))
            heading = a + (math.pi / 2 if w > 0 else -math.pi / 2)
            bo.rotation_euler = (math.copysign(0.35, w), 0, heading)
            bo.keyframe_insert('location', frame=f); bo.keyframe_insert('rotation_euler', frame=f)
            glide = (math.sin(0.7 * t + i * 1.3) > 0.2)
            flap = 0.12 if glide else 0.55 * math.sin(2 * math.pi * 3.2 * t + ph)
            for wo, side in wings:
                wo.rotation_euler = (side * flap, 0, 0); wo.keyframe_insert('rotation_euler', frame=f)
        for o in [bo] + [wo for wo, _ in wings]: o.visible_shadow = False   # no flickering shadow specks

def clouds(fps, nf):
    """Cumulus cards low over the skyline (elevations 3-12 degrees), drifting and slowly morphing."""
    rnd = random.Random(66); T = nf / fps
    spec = [(118, 905, 95, 260, 75), (95, 915, 120, 320, 85), (72, 910, 80, 240, 60), (52, 900, 135, 300, 90),
            (140, 890, 70, 220, 60), (30, 905, 100, 280, 70), (160, 880, 150, 300, 90), (82, 880, 190, 260, 70),
            (10, 900, 70, 200, 50), (108, 870, 165, 240, 70), (-15, 900, 120, 260, 70), (62, 870, 215, 300, 80),
            (128, 860, 230, 260, 75), (175, 870, 90, 260, 70)]
    for i, (phi, R, z, w, h) in enumerate(spec):
        me = bpy.data.meshes.new(f'ext_cloud{i}')
        me.from_pydata([(-w / 2, 0, -h * 0.4), (w / 2, 0, -h * 0.4), (w / 2, 0, h * 0.6), (-w / 2, 0, h * 0.6)], [], [(0, 1, 2, 3)])
        uv = me.uv_layers.new(name='UVMap')
        for li, (a, b) in zip(range(4), ((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[li].uv = (a, b)
        me.materials.append(cloud_mat(i, fps, nf))
        a = math.radians(phi)
        o = obj(f'ext_cloud{i}', me, (R * math.cos(a), R * math.sin(a), z), phi - 90)
        o.visible_shadow = False; o.visible_diffuse = False
        sp = rnd.uniform(3.0, 4.2)      # m/s drift towards +x (wind from the west)
        o.keyframe_insert('location', frame=1)
        o.location.x += sp * (nf - 1) / fps; o.keyframe_insert('location', frame=nf); linearize(o)


# ---------------------------------------------------------------- entry point
def apply(ctx):
    global COL, ROOT, FRAMES
    fps, nf = ctx.get('fps', 24), ctx.get('frames', 446)
    FRAMES = (fps, nf)
    sky_settings()
    COL = util.coll('Exterior')
    spec = ctx['spec']
    # local frame: origin on the long living-room windows, +y out of them, z = 0 at street level
    w3, w4 = spec['windows'][2], spec['windows'][3]
    ax, ay = (w3['a'][0] + w4['b'][0]) / 2, (w3['a'][1] + w4['b'][1]) / 2
    ang = math.atan2(w4['b'][1] - w3['a'][1], w4['b'][0] - w3['a'][0])
    gz = spec.get('ground_z', -11.0)
    ROOT = bpy.data.objects.new('ext_root', None); COL.objects.link(ROOT)
    ROOT.location = (ax, ay, gz); ROOT.rotation_euler = (0, 0, ang)
    util.hide('ground')
    ground_and_water(fps, nf)
    trees()
    park_flag()
    bridge3rd()
    ballpark(fps, nf)
    city()
    bay_bridge_and_hills()
    vehicles(fps, nf)
    boats(fps, nf)
    people(fps, nf)
    gulls(fps, nf)
    clouds(fps, nf)
    bpy.context.view_layer.update()
