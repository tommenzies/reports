"""Crate & Barrel "Batten 84in" white-oak kitchen island (honed Volakas marble top, 6 drawers) and a matching
counter stool, as detailed parametric pieces for build.py.

    import pieces_batten
    pieces_batten.batten(f, ctx)          # f: spec dict (x, y, rot, w, d, h, label); ctx: {'col_furn': coll, 'M': dict}
    pieces_batten.counter_stool(f, ctx)

Local frame as in build.py: rot 0 = back toward local +y, front toward -y; w along local x.
Objects are named f'{label}_{part}' and linked into ctx['col_furn'] (scene collection if absent). Materials are
procedural and are also added to ctx['M'] (keys batten_*), so specs can reuse them.

Island construction (assumed; no product photo was reachable):
  * 3 cm honed Volakas top with eased (bevelled) arrises and 6 mm corner radii; 25 mm overhang beyond the base at
    the ends, ~30 cm knee overhang on both long sides between the pedestals.
  * Two full-depth end pedestals (42 cm wide) joined by a 30 cm-deep central spine. Each pedestal has three
    graduated drawers facing out from the end, with burnished-brass edge (finger) pulls.
  * Furniture-style frame: 40 mm solid-oak corner posts run to the floor as legs, with top and bottom rails. All
    faces are clad in 24-25 mm vertical white-oak battens with 5 mm shadow gaps over a dark core. The plinth is
    recessed 35 mm (toe recess) between the posts.
"""
import bpy, bmesh, math, zlib

# ------------------------------------------------------------------ context helpers
def _seed(s):
    return zlib.crc32(s.encode()) & 0xffff

def _get(ctx, k, default=None):
    if ctx is None: return default
    if isinstance(ctx, dict): return ctx.get(k, default)
    return getattr(ctx, k, default)

def _coll(ctx):
    return _get(ctx, 'col_furn') or bpy.context.scene.collection

# ------------------------------------------------------------------ materials
def _newmat(name):
    m = bpy.data.materials.get(name)
    if m: return m, False
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    return m, True

def _bsdf(m):
    return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')

def _N(nt, kind, **inp):
    n = nt.nodes.new(kind)
    for k, v in inp.items(): n.inputs[k].default_value = v
    return n

def _L(nt, a, b):
    nt.links.new(a, b)

def oak(name, axis='Z', c0=(0.40, 0.315, 0.225), c1=(0.62, 0.525, 0.405), rough=0.52):
    """Light white oak (matte finish): fine straight grain streaks + soft figure + flecks, grain along local `axis`.
    A per-vertex float attribute 'rnd' (0..1, constant per board) shifts the pattern and the tone per board."""
    m, new = _newmat(name)
    if not new: return m
    nt = m.node_tree; b = _bsdf(m)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'rnd'; at.attribute_type = 'GEOMETRY'
    off = _N(nt, 'ShaderNodeVectorMath'); off.operation = 'MULTIPLY'; off.inputs[1].default_value = (3.7, 5.3, 11.9)
    _L(nt, at.outputs['Fac'], off.inputs[0])
    add = _N(nt, 'ShaderNodeVectorMath'); add.operation = 'ADD'
    _L(nt, tc.outputs['Object'], add.inputs[0]); _L(nt, off.outputs['Vector'], add.inputs[1])
    # stretch: along the grain small scale, across it large
    st = {'X': (1, 0, 0), 'Y': (0, 1, 0), 'Z': (0, 0, 1)}[axis]
    def mapping(along, across):
        mp = nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = tuple(along if s else across for s in st)
        _L(nt, add.outputs['Vector'], mp.inputs['Vector']); return mp
    # fine pores / streaks
    m1 = mapping(2.0, 260.0)
    n1 = _N(nt, 'ShaderNodeTexNoise', Scale=1.0, Detail=6.0, Roughness=0.62, Distortion=0.25)
    _L(nt, m1.outputs['Vector'], n1.inputs['Vector'])
    # broad figure (flat-sawn cathedral hints, very soft)
    m2 = mapping(0.9, 22.0)
    wv = _N(nt, 'ShaderNodeTexWave', Scale=1.0, Distortion=5.0, Detail=3.0)
    wv.wave_type = 'BANDS'; wv.bands_direction = 'X' if axis != 'X' else 'Y'
    _L(nt, m2.outputs['Vector'], wv.inputs['Vector'])
    # tone mottling
    m3 = mapping(1.5, 9.0)
    n3 = _N(nt, 'ShaderNodeTexNoise', Scale=1.0, Detail=2.0)
    _L(nt, m3.outputs['Vector'], n3.inputs['Vector'])
    # combine: 0.55*streaks + 0.25*figure + 0.2*mottle
    def madd(a, k, c):
        n = _N(nt, 'ShaderNodeMath'); n.operation = 'MULTIPLY_ADD'; n.inputs[1].default_value = k
        _L(nt, a, n.inputs[0])
        if isinstance(c, float): n.inputs[2].default_value = c
        else: _L(nt, c, n.inputs[2])
        return n.outputs[0]
    s = madd(n1.outputs['Fac'], 0.6, 0.0)
    s = madd(wv.outputs['Fac'], 0.22, s)
    s = madd(n3.outputs['Fac'], 0.25, s)
    ramp = nt.nodes.new('ShaderNodeValToRGB'); cr = ramp.color_ramp
    cr.elements[0].position = 0.36; cr.elements[0].color = (*c0, 1)
    cr.elements[1].position = 0.70; cr.elements[1].color = (*c1, 1)
    _L(nt, s, ramp.inputs['Fac'])
    # per-board tone
    val = _N(nt, 'ShaderNodeMath'); val.operation = 'MULTIPLY_ADD'; val.inputs[1].default_value = 0.22; val.inputs[2].default_value = 0.89
    _L(nt, at.outputs['Fac'], val.inputs[0])
    hsv = _N(nt, 'ShaderNodeHueSaturation')
    hsv.inputs['Saturation'].default_value = 1.0
    _L(nt, val.outputs[0], hsv.inputs['Value']); _L(nt, ramp.outputs['Color'], hsv.inputs['Color'])
    _L(nt, hsv.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = 0.45
    bp = _N(nt, 'ShaderNodeBump', Strength=0.12, Distance=0.0006)
    _L(nt, n1.outputs['Fac'], bp.inputs['Height']); _L(nt, bp.outputs['Normal'], b.inputs['Normal'])
    return m

def volakas(name='batten_marble'):
    """Honed Volakas: warm white ground, soft cloudy grey drifts and fine wispy grey veins; matte."""
    m, new = _newmat(name)
    if not new: return m
    nt = m.node_tree; b = _bsdf(m)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Rotation'].default_value = (0.0, 0.0, math.radians(28)); mp.inputs['Scale'].default_value = (0.55, 1.5, 1.0)
    _L(nt, tc.outputs['Object'], mp.inputs['Vector'])
    # domain warp
    wn = _N(nt, 'ShaderNodeTexNoise', Scale=1.3, Detail=4.0, Roughness=0.55)
    _L(nt, mp.outputs['Vector'], wn.inputs['Vector'])
    wm = _N(nt, 'ShaderNodeVectorMath'); wm.operation = 'MULTIPLY_ADD'
    wm.inputs[1].default_value = (0.9, 0.9, 0.9)
    _L(nt, wn.outputs['Color'], wm.inputs[0]); _L(nt, mp.outputs['Vector'], wm.inputs[2])
    def veins(scale, width, detail, seed_off, rough=0.6):
        nz = _N(nt, 'ShaderNodeTexNoise', Scale=scale, Detail=detail, Roughness=rough)
        nz.noise_dimensions = '4D'; nz.inputs[1].default_value = seed_off
        _L(nt, wm.outputs['Vector'], nz.inputs['Vector'])
        sb = _N(nt, 'ShaderNodeMath'); sb.operation = 'SUBTRACT'; sb.inputs[1].default_value = 0.5
        _L(nt, nz.outputs['Fac'], sb.inputs[0])
        ab = _N(nt, 'ShaderNodeMath'); ab.operation = 'ABSOLUTE'; _L(nt, sb.outputs[0], ab.inputs[0])
        mr = _N(nt, 'ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.0
        mr.inputs['From Max'].default_value = width; mr.inputs['To Min'].default_value = 1.0; mr.inputs['To Max'].default_value = 0.0
        mr.interpolation_type = 'SMOOTHSTEP'
        _L(nt, ab.outputs[0], mr.inputs['Value'])
        return mr.outputs['Result']
    fine = veins(1.4, 0.016, 9.0, 1.7)
    halo = veins(1.4, 0.085, 6.0, 1.7)
    fine2 = veins(3.4, 0.006, 8.0, 7.3)
    # mask so veins come and go
    mk = _N(nt, 'ShaderNodeTexNoise', Scale=0.9, Detail=2.0)
    _L(nt, mp.outputs['Vector'], mk.inputs['Vector'])
    mkr = _N(nt, 'ShaderNodeMapRange'); mkr.inputs['From Min'].default_value = 0.30; mkr.inputs['From Max'].default_value = 0.55
    _L(nt, mk.outputs['Fac'], mkr.inputs['Value'])
    # clouds
    cl = _N(nt, 'ShaderNodeTexNoise', Scale=2.2, Detail=6.0, Roughness=0.6)
    _L(nt, wm.outputs['Vector'], cl.inputs['Vector'])
    base = nt.nodes.new('ShaderNodeValToRGB'); cr = base.color_ramp
    cr.elements[0].position = 0.35; cr.elements[0].color = (0.80, 0.795, 0.78, 1)
    cr.elements[1].position = 0.70; cr.elements[1].color = (0.90, 0.89, 0.865, 1)
    _L(nt, cl.outputs['Fac'], base.inputs['Fac'])
    def mix(col_a, fac, col_b, k):
        f = _N(nt, 'ShaderNodeMath'); f.operation = 'MULTIPLY'; f.inputs[1].default_value = k; f.use_clamp = True
        _L(nt, fac, f.inputs[0])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
        iA, iB = [i for i in mx.inputs if i.type == 'RGBA'][:2]
        _L(nt, f.outputs[0], mx.inputs[0])
        if isinstance(col_a, tuple): iA.default_value = (*col_a, 1)
        else: _L(nt, col_a, iA)
        iB.default_value = (*col_b, 1)
        return next(o for o in mx.outputs if o.type == 'RGBA'), f
    def mul(a, b_):
        n = _N(nt, 'ShaderNodeMath'); n.operation = 'MULTIPLY'; _L(nt, a, n.inputs[0]); _L(nt, b_, n.inputs[1]); return n.outputs[0]
    c, _ = mix(base.outputs['Color'], mul(halo, mkr.outputs['Result']), (0.58, 0.58, 0.585), 0.45)
    c, _ = mix(c, mul(fine, mkr.outputs['Result']), (0.34, 0.34, 0.35), 0.72)
    c, _ = mix(c, fine2, (0.52, 0.52, 0.53), 0.35)
    _L(nt, c, b.inputs['Base Color'])
    # honed: matte with faint sheen variation
    rr = _N(nt, 'ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.30; rr.inputs['To Max'].default_value = 0.42
    _L(nt, cl.outputs['Fac'], rr.inputs['Value']); _L(nt, rr.outputs['Result'], b.inputs['Roughness'])
    b.inputs['Specular IOR Level'].default_value = 0.5
    bp = _N(nt, 'ShaderNodeBump', Strength=0.03, Distance=0.0003)
    mic = _N(nt, 'ShaderNodeTexNoise', Scale=900.0, Detail=2.0)
    _L(nt, tc.outputs['Object'], mic.inputs['Vector']); _L(nt, mic.outputs['Fac'], bp.inputs['Height'])
    _L(nt, bp.outputs['Normal'], b.inputs['Normal'])
    return m

def brass(name='batten_brass'):
    """Burnished brass: warm, softly brushed, not mirror-bright."""
    m, new = _newmat(name)
    if not new: return m
    nt = m.node_tree; b = _bsdf(m)
    b.inputs['Base Color'].default_value = (0.70, 0.50, 0.27, 1); b.inputs['Metallic'].default_value = 1.0
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (3.0, 3.0, 400.0)
    _L(nt, tc.outputs['Object'], mp.inputs['Vector'])
    nz = _N(nt, 'ShaderNodeTexNoise', Scale=4.0, Detail=4.0)
    _L(nt, mp.outputs['Vector'], nz.inputs['Vector'])
    rr = _N(nt, 'ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.26; rr.inputs['To Max'].default_value = 0.40
    _L(nt, nz.outputs['Fac'], rr.inputs['Value']); _L(nt, rr.outputs['Result'], b.inputs['Roughness'])
    return m

def flat(name, col, rough=0.6):
    m, new = _newmat(name)
    if new:
        b = _bsdf(m); b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    return m

def woven(name='batten_cord_oat', col=(0.43, 0.335, 0.225)):
    """Oat paper-cord seat: basket weave on top (3 cm blocks of 6 mm strands alternating direction); on the sides
    the cord wraps over the rails, so strands run vertically. Fibre noise, darker grooves."""
    m, new = _newmat(name)
    if not new: return m
    nt = m.node_tree; b = _bsdf(m)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sp = nt.nodes.new('ShaderNodeSeparateXYZ'); _L(nt, tc.outputs['Object'], sp.inputs['Vector'])
    sn_ = nt.nodes.new('ShaderNodeSeparateXYZ'); _L(nt, tc.outputs['Normal'], sn_.inputs['Vector'])
    cb = nt.nodes.new('ShaderNodeCombineXYZ'); _L(nt, sp.outputs['X'], cb.inputs['X']); _L(nt, sp.outputs['Y'], cb.inputs['Y'])
    ck = _N(nt, 'ShaderNodeTexChecker', Scale=1.0 / 0.03)
    ck.inputs['Color1'].default_value = (1, 1, 1, 1); ck.inputs['Color2'].default_value = (0, 0, 0, 1)
    _L(nt, cb.outputs['Vector'], ck.inputs['Vector'])
    def strands(coord, pitch=0.006):
        mth = _N(nt, 'ShaderNodeMath'); mth.operation = 'MULTIPLY'; mth.inputs[1].default_value = math.pi / pitch
        _L(nt, coord, mth.inputs[0])
        sn = _N(nt, 'ShaderNodeMath'); sn.operation = 'SINE'; _L(nt, mth.outputs[0], sn.inputs[0])
        ab = _N(nt, 'ShaderNodeMath'); ab.operation = 'ABSOLUTE'; _L(nt, sn.outputs[0], ab.inputs[0])
        pw = _N(nt, 'ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 0.35
        _L(nt, ab.outputs[0], pw.inputs[0])
        return pw.outputs[0]
    def fmix(fac, a_, b_):
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'FLOAT'
        _L(nt, fac, mx.inputs[0]); _L(nt, a_, mx.inputs[2]); _L(nt, b_, mx.inputs[3]); return mx.outputs[0]
    hx, hy = strands(sp.outputs['Y']), strands(sp.outputs['X'])
    top = fmix(ck.outputs['Fac'], hx, hy)
    # within each block, strands dip toward the block edges where they pass under the crossing strands
    def edge(coord):
        mth = _N(nt, 'ShaderNodeMath'); mth.operation = 'MULTIPLY'; mth.inputs[1].default_value = math.pi / 0.03
        _L(nt, coord, mth.inputs[0])
        sn = _N(nt, 'ShaderNodeMath'); sn.operation = 'SINE'; _L(nt, mth.outputs[0], sn.inputs[0])
        ab = _N(nt, 'ShaderNodeMath'); ab.operation = 'ABSOLUTE'; _L(nt, sn.outputs[0], ab.inputs[0])
        pw = _N(nt, 'ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 0.4; _L(nt, ab.outputs[0], pw.inputs[0])
        return pw.outputs[0]
    dip = fmix(ck.outputs['Fac'], edge(sp.outputs['X']), edge(sp.outputs['Y']))
    tm = _N(nt, 'ShaderNodeMath'); tm.operation = 'MULTIPLY'; _L(nt, top, tm.inputs[0]); _L(nt, dip, tm.inputs[1])
    nxa = _N(nt, 'ShaderNodeMath'); nxa.operation = 'ABSOLUTE'; _L(nt, sn_.outputs['X'], nxa.inputs[0])
    side = fmix(nxa.outputs[0], strands(sp.outputs['X']), strands(sp.outputs['Y']))
    nza = _N(nt, 'ShaderNodeMapRange'); nza.inputs['From Min'].default_value = 0.55; nza.inputs['From Max'].default_value = 0.85
    nza.interpolation_type = 'SMOOTHSTEP'
    nzz = _N(nt, 'ShaderNodeMath'); nzz.operation = 'ABSOLUTE'; _L(nt, sn_.outputs['Z'], nzz.inputs[0]); _L(nt, nzz.outputs[0], nza.inputs['Value'])
    h = fmix(nza.outputs['Result'], side, tm.outputs[0])
    fn = _N(nt, 'ShaderNodeTexNoise', Scale=700.0, Detail=3.0)
    _L(nt, tc.outputs['Object'], fn.inputs['Vector'])
    hh = _N(nt, 'ShaderNodeMath'); hh.operation = 'MULTIPLY_ADD'; hh.inputs[1].default_value = 0.18
    _L(nt, fn.outputs['Fac'], hh.inputs[0]); _L(nt, h, hh.inputs[2])
    tone = nt.nodes.new('ShaderNodeValToRGB'); cr = tone.color_ramp
    cr.elements[0].position = 0.08; cr.elements[0].color = (col[0]*0.35, col[1]*0.33, col[2]*0.30, 1)
    cr.elements[1].position = 0.92; cr.elements[1].color = (col[0]*1.12, col[1]*1.12, col[2]*1.10, 1)
    _L(nt, hh.outputs[0], tone.inputs['Fac'])
    bv = _N(nt, 'ShaderNodeTexNoise', Scale=25.0, Detail=1.0)
    _L(nt, tc.outputs['Object'], bv.inputs['Vector'])
    v = _N(nt, 'ShaderNodeMapRange'); v.inputs['To Min'].default_value = 0.92; v.inputs['To Max'].default_value = 1.06
    _L(nt, bv.outputs['Fac'], v.inputs['Value'])
    hsv = nt.nodes.new('ShaderNodeHueSaturation'); _L(nt, v.outputs['Result'], hsv.inputs['Value'])
    _L(nt, tone.outputs['Color'], hsv.inputs['Color']); _L(nt, hsv.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.75; b.inputs['Sheen Weight'].default_value = 0.12
    bp = _N(nt, 'ShaderNodeBump', Strength=0.9, Distance=0.002)
    _L(nt, hh.outputs[0], bp.inputs['Height']); _L(nt, bp.outputs['Normal'], b.inputs['Normal'])
    return m

def _mats(ctx):
    d = dict(
        oz=oak('batten_oak_z', 'Z'), ox=oak('batten_oak_x', 'X'), oy=oak('batten_oak_y', 'Y'),
        core=flat('batten_core', (0.075, 0.055, 0.038), 0.7),
        marble=volakas(), brass=brass(), cord=woven(),
        felt=flat('batten_felt', (0.05, 0.05, 0.05), 0.9),
    )
    M = _get(ctx, 'M')
    if isinstance(M, dict):
        for k, v in d.items(): M.setdefault('batten_' + k, v)
    return d

# ------------------------------------------------------------------ mesh builder
class MB:
    """Accumulates bevelled boxes into one bmesh, with material index and a per-piece 'rnd' attribute."""
    def __init__(self, seed=1):
        self.bm = bmesh.new(); self.rl = self.bm.verts.layers.float.new('rnd')
        import random; self.R = random.Random(seed)

    def box(self, x0, x1, y0, y1, z0, z1, bev=0.0, seg=2, mi=0, rnd=None):
        bm = self.bm; n0 = len(bm.verts); f0 = len(bm.faces)
        r = bmesh.ops.create_cube(bm, size=1.0)
        vs = r['verts']
        for v in vs:
            v.co.x = x0 if v.co.x < 0 else x1; v.co.y = y0 if v.co.y < 0 else y1; v.co.z = z0 if v.co.z < 0 else z1
        if bev > 0:
            es = list({e for v in vs for e in v.link_edges})
            bev = min(bev, 0.45 * min(x1 - x0, y1 - y0, z1 - z0))
            bmesh.ops.bevel(bm, geom=es, offset=bev, offset_type='OFFSET', segments=seg, profile=0.5,
                            affect='EDGES', clamp_overlap=True)
        bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
        rv = self.R.random() if rnd is None else rnd
        for v in bm.verts[n0:]: v[self.rl] = rv
        for f in bm.faces[f0:]: f.material_index = mi
        return rv

    def skew(self, p0, p1, s0, s1, bev=0.0, seg=2, mi=0, rnd=None):
        """Tapered/splayed square post from bottom centre p0 (size s0) to top centre p1 (size s1)."""
        bm = self.bm; n0 = len(bm.verts); f0 = len(bm.faces)
        r = bmesh.ops.create_cube(bm, size=1.0)
        for v in r['verts']:
            top = v.co.z > 0; p = p1 if top else p0; s = s1 if top else s0
            v.co.x = p[0] + (s/2 if v.co.x > 0 else -s/2); v.co.y = p[1] + (s/2 if v.co.y > 0 else -s/2); v.co.z = p[2]
        if bev > 0:
            es = list({e for v in r['verts'] for e in v.link_edges})
            bmesh.ops.bevel(bm, geom=es, offset=bev, offset_type='OFFSET', segments=seg, profile=0.5, affect='EDGES', clamp_overlap=True)
        bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
        rv = self.R.random() if rnd is None else rnd
        for v in bm.verts[n0:]: v[self.rl] = rv
        for f in bm.faces[f0:]: f.material_index = mi

    def obj(self, name, mats, coll, loc, rot, sharp=36):
        me = bpy.data.meshes.new(name); self.bm.normal_update(); self.bm.to_mesh(me); self.bm.free()
        me.shade_smooth()
        try: me.set_sharp_from_angle(angle=math.radians(sharp))
        except Exception: pass
        for m in mats: me.materials.append(m)
        o = bpy.data.objects.new(name, me); coll.objects.link(o)
        o.location = (loc[0], loc[1], 0.0); o.rotation_euler = (0, 0, math.radians(rot))
        return o

def _fill(L, target=0.0245, gap=0.005):
    """n boards across length L with gaps at both ends; returns (n, board width, pitch)."""
    n = max(1, round((L - gap) / (target + gap)))
    bw = (L - (n + 1) * gap) / n
    return n, bw, bw + gap

# ------------------------------------------------------------------ island
def batten(f, ctx=None):
    nm = f.get('label', 'batten'); x, y, rot = f['x'], f['y'], f.get('rot', 0)
    W = f.get('w', 2.134); D = f.get('d', 0.914); H = f.get('h', 0.914)
    C = _coll(ctx); MT = _mats(ctx)
    T = 0.03; zt = H - T                      # marble thickness, underside of top
    ov = 0.025                                # top overhang beyond the base frame (ends + pedestal sides)
    PW = min(0.42, W * 0.2)                   # pedestal width along x
    xo = W/2 - ov; xi = xo - PW; yo = D/2 - ov
    ys = min(0.15, yo - 0.22)                 # spine half-depth -> knee overhang D/2-ys
    P = 0.04                                  # corner post
    RT, RB0, RB1 = 0.045, 0.075, 0.115        # top-rail height; bottom rail z range (toe recess below)
    zb0, zb1 = RB1, zt - RT                   # batten field
    FP, FR, FB, FC = 0.0, 0.002, 0.006, 0.020 # set-backs from the outer face: post, rail, batten face, core
    BT = FC - FB                              # batten thickness 14 mm
    toe = 0.035
    OZ, OX, OY, CORE = 0, 1, 2, 3
    fr = MB(seed=_seed(nm)); bt = MB(seed=_seed(nm + 'b')); pu = MB()

    for sx in (-1, 1):
        def X(a, b):  # pedestal-local |x| range -> signed range
            return (min(sx*a, sx*b), max(sx*a, sx*b))
        # corner posts (legs), with a 3 mm ease
        for px in ((xo - P, xo), (xi, xi + P)):
            for sy in (-1, 1):
                y0, y1 = (yo - P, yo) if sy > 0 else (-yo, -yo + P)
                fr.box(*X(*px), y0, y1, 0.003, zt, 0.003, 2, OZ)
        # core (dark, shows in the shadow gaps and reveals); end face core set further back for drawer reveals
        fr.box(*X(xi + FC, xo - 0.036), -yo + FC, yo - FC, RB0, zt, 0, 1, CORE)
        # recessed plinth
        fr.box(*X(xi + toe, xo - toe), -yo + toe, yo - toe, 0.0, RB0 + 0.002, 0, 1, CORE)
        # rails: long faces (along x), end + inner faces (along y)
        for (z0, z1) in ((zt - RT, zt), (RB0, RB1)):
            for sy in (-1, 1):
                y0, y1 = (yo - 0.024, yo - FR) if sy > 0 else (-yo + FR, -yo + 0.024)
                fr.box(*X(xi + P, xo - P), y0, y1, z0, z1, 0.002, 2, OX)
            fr.box(*X(xo - 0.024, xo - FR), -yo + P, yo - P, z0, z1, 0.002, 2, OY)
            fr.box(*X(xi + FR, xi + 0.024), -yo + P, yo - P, z0, z1, 0.002, 2, OY)
        # battens on the long faces of the pedestal
        n, bw, pt = _fill(xo - xi - 2*P)
        for k in range(n):
            a = xi + P + 0.005 + k*pt
            for sy in (-1, 1):
                y0, y1 = (yo - FC, yo - FB) if sy > 0 else (-yo + FB, -yo + FC)
                bt.box(*X(a, a + bw), y0, y1, zb0, zb1, 0.0018, 2, 0)
        # battens on the inner face, either side of the spine
        n, bw, pt = _fill(yo - P - ys)
        for k in range(n):
            a = ys + 0.005 + k*pt
            for sy in (-1, 1):
                y0, y1 = (a, a + bw) if sy > 0 else (-a - bw, -a)
                bt.box(*X(xi + FB, xi + FC), y0, y1, zb0, zb1, 0.0018, 2, 0)
        # drawers on the end face: 3 graduated fronts, battened, 4 mm reveals, brass edge pulls
        rv = 0.004; avail = (zb1 - zb0) - 4*rv; ratios = (0.39, 0.33, 0.28)   # bottom -> top
        hs = [avail * r for r in ratios]; z = zb0 + rv
        dy0, dy1 = -yo + P + 0.003, yo - P - 0.003
        n, bw, pt = _fill(dy1 - dy0, gap=0.005)
        for j, hgt in enumerate(hs):
            z0, z1 = z, z + hgt
            fr.box(*X(xo - 0.034, xo - FC), dy0, dy1, z0, z1, 0.0015, 1, CORE)         # drawer front panel
            for k in range(n):
                a = dy0 + 0.005 + k*pt
                bt.box(*X(xo - FC, xo - FB), a, a + bw, z0 + 0.0015, z1 - 0.0015, 0.0018, 2, 0)
            # burnished brass edge pull, centred on the top edge: top flange + down-turned finger lip
            pw = 0.16
            pu.box(*X(xo - 0.030, xo + 0.0115), -pw/2, pw/2, z1 - 0.0025, z1, 0.0008, 2, 0)
            pu.box(*X(xo + 0.009, xo + 0.0115), -pw/2, pw/2, z1 - 0.030, z1, 0.0008, 2, 0)
            z = z1 + rv

    # spine between the pedestals
    xs = xi + FC
    fr.box(-xs, xs, -ys + FC, ys - FC, RB0, zt, 0, 1, CORE)
    fr.box(-xs, xs, -ys + toe, ys - toe, 0.0, RB0 + 0.002, 0, 1, CORE)
    for (z0, z1) in ((zt - RT, zt), (RB0, RB1)):
        for sy in (-1, 1):
            y0, y1 = (ys - 0.024, ys - FR) if sy > 0 else (-ys + FR, -ys + 0.024)
            fr.box(-xi, xi, y0, y1, z0, z1, 0.002, 2, OX)
    n, bw, pt = _fill(2*xi)
    for k in range(n):
        a = -xi + 0.005 + k*pt
        for sy in (-1, 1):
            y0, y1 = (ys - FC, ys - FB) if sy > 0 else (-ys + FB, -ys + FC)
            bt.box(a, a + bw, y0, y1, zb0, zb1, 0.0018, 2, 0)

    # felt pads under the posts are hidden; marble top with eased edges
    tb = bmesh.new(); bmesh.ops.create_cube(tb, size=1.0)
    for v in tb.verts:
        v.co.x *= W; v.co.y *= D; v.co.z = zt if v.co.z < 0 else H
    ve = [e for e in tb.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 1e-6]
    bmesh.ops.bevel(tb, geom=ve, offset=0.006, offset_type='OFFSET', segments=3, profile=0.5, affect='EDGES')
    he = [e for e in tb.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6]
    bmesh.ops.bevel(tb, geom=he, offset=0.0035, offset_type='OFFSET', segments=3, profile=0.5, affect='EDGES', clamp_overlap=True)
    me = bpy.data.meshes.new(f'{nm}_top'); tb.normal_update(); tb.to_mesh(me); tb.free()
    me.shade_smooth()
    for p in me.polygons:
        if abs(p.normal.z) > 0.999 or abs(p.normal.x) > 0.999 or abs(p.normal.y) > 0.999: p.use_smooth = False
    me.materials.append(MT['marble'])
    top = bpy.data.objects.new(f'{nm}_top', me); C.objects.link(top)
    top.location = (x, y, 0); top.rotation_euler = (0, 0, math.radians(rot))

    objs = [top,
            fr.obj(f'{nm}_frame', [MT['oz'], MT['ox'], MT['oy'], MT['core']], C, (x, y), rot),
            bt.obj(f'{nm}_battens', [MT['oz']], C, (x, y), rot),
            pu.obj(f'{nm}_pulls', [MT['brass']], C, (x, y), rot)]
    return objs

# ------------------------------------------------------------------ counter stool
def counter_stool(f, ctx=None):
    """Backless oak counter stool: splayed tapered legs, apron, oat paper-cord seat at 0.66 m, square footrest
    ring at 0.27 m with a burnished-brass wear plate on the front rail (front = local -y)."""
    nm = f.get('label', 'stool'); x, y, rot = f['x'], f['y'], f.get('rot', 0)
    S = f.get('w', 0.43); SH = f.get('h', 0.66)
    C = _coll(ctx); MT = _mats(ctx)
    fr = MB(seed=_seed(nm + 's')); br = MB()
    a = S/2 - 0.017             # foot centre half-span (footprint = S)
    b = a - 0.020               # leg-top centre half-span (splay 2 cm over the height)
    ztop = SH - 0.022           # legs stop inside the seat corners
    s0, s1 = 0.028, 0.034
    def at(z):                   # leg centre half-span at height z
        t = z / ztop; return a + (b - a) * t
    for sx in (-1, 1):
        for sy in (-1, 1):
            fr.skew((sx*a, sy*a, 0.0), (sx*b, sy*b, ztop), s0, s1, 0.004, 2, 0)
    # apron rails under the seat and the footrest ring
    for (z0, z1, th, bev) in ((SH - 0.092, SH - 0.050, 0.020, 0.003), (0.255, 0.283, 0.026, 0.007)):
        h = at((z0 + z1)/2); L = h - 0.012
        for sy in (-1, 1):   # along x
            yc = sy*h
            fr.box(-L, L, yc - th/2, yc + th/2, z0, z1, bev, 2, 1)
        for sx in (-1, 1):
            xc = sx*h
            fr.box(xc - th/2, xc + th/2, -L, L, z0, z1, bev, 2, 2)
    # brass wear plate on the front footrest rail
    h = at(0.269); L = h - 0.03
    br.box(-L, L, -h - 0.0145, -h + 0.0145, 0.283, 0.2845, 0.0006, 1, 0)
    br.box(-L, L, -h - 0.0148, -h - 0.0133, 0.268, 0.2845, 0.0006, 1, 0)
    # felt glides
    for sx in (-1, 1):
        for sy in (-1, 1):
            fr.box(sx*a - 0.012, sx*a + 0.012, sy*a - 0.012, sy*a + 0.012, -0.001, 0.003, 0.001, 1, 3)
    frame = fr.obj(f'{nm}_frame', [MT['oz'], MT['ox'], MT['oy'], MT['felt']], C, (x, y), rot)
    plate = br.obj(f'{nm}_plate', [MT['brass']], C, (x, y), rot)

    # woven seat pad: rounded cushion of wrapped cord between the leg tops, slight crown, subdivided cage
    hw = b + 0.020; z0, z1 = SH - 0.052, SH - 0.008
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= 2*hw; v.co.y *= 2*hw; v.co.z = z0 if v.co.z < 0 else z1
    ve = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 1e-6]
    bmesh.ops.bevel(bm, geom=ve, offset=0.03, offset_type='OFFSET', segments=3, profile=0.5, affect='EDGES')
    he = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6]
    bmesh.ops.bevel(bm, geom=he, offset=0.014, offset_type='OFFSET', segments=3, profile=0.5, affect='EDGES', clamp_overlap=True)
    # concentric rings on the flat top (inset, then scale toward the centre) so it can crown gently
    bm.normal_update()
    topf = [fc for fc in bm.faces if fc.normal.z > 0.999]
    for fac, dz in ((0.90, 0.0025), (0.66, 0.003), (0.38, 0.002)):
        bmesh.ops.inset_region(bm, faces=topf, thickness=0.001, depth=0.0)
        vs = {v for fc in topf for v in fc.verts}
        for v in vs:   # the seat centre is the local origin
            v.co.x *= fac; v.co.y *= fac; v.co.z += dz
    me = bpy.data.meshes.new(f'{nm}_seat'); bm.normal_update(); bm.to_mesh(me); bm.free()
    me.shade_smooth(); me.materials.append(MT['cord'])
    seat = bpy.data.objects.new(f'{nm}_seat', me); C.objects.link(seat)
    seat.location = (x, y, 0); seat.rotation_euler = (0, 0, math.radians(rot))
    return [frame, plate, seat]
