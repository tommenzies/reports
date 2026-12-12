"""Furniture detail layer: dining set, desks + office chairs, TV, pendant, floor lamp, pet bed, wool rug.
Every piece is rebuilt inside its original footprint and parented to an empty at the spec position/rotation
(local frame as in build.py: back toward local +y). Originals are hidden; lamp light objects are kept."""
import bpy, bmesh, math, os, random
from mathutils import Vector, noise
from enhance import util

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.normpath(os.path.join(HERE, '..', '..', 'textures', 'furniture'))
C = None          # our collection
H = 2.74          # ceiling

# ------------------------------------------------------------------ materials
def _bsdf(m):
    return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')

def _newmat(name):
    m = bpy.data.materials.get(name)
    if m: return m, False
    m = bpy.data.materials.new(name); m.use_nodes = True
    return m, True

def P(name, col, rough=0.5, metal=0.0, sheen=0.0, coat=0.0, trans=0.0, ior=1.45, emit=None, bump=None, spec=None):
    m, new = _newmat(name)
    if not new: return m
    nt = m.node_tree; b = _bsdf(m)
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if sheen: b.inputs['Sheen Weight'].default_value = sheen; b.inputs['Sheen Roughness'].default_value = 0.4
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.03
    if trans: b.inputs['Transmission Weight'].default_value = trans; b.inputs['IOR'].default_value = ior
    if spec is not None: b.inputs['Specular IOR Level'].default_value = spec
    if emit: b.inputs['Emission Color'].default_value = (*emit[0], 1); b.inputs['Emission Strength'].default_value = emit[1]
    if bump: _bump(nt, b, *bump)
    return m

def _bump(nt, b, scale, strength, detail=4.0, extra=None):
    tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = detail
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength; bp.inputs['Distance'].default_value = 0.002
    if extra is not None:
        ad = nt.nodes.new('ShaderNodeMath'); ad.operation = 'ADD'
        nt.links.new(nz.outputs['Fac'], ad.inputs[0]); nt.links.new(extra, ad.inputs[1]); nt.links.new(ad.outputs[0], bp.inputs['Height'])
    else:
        nt.links.new(nz.outputs['Fac'], bp.inputs['Height'])
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return nz

def wood(name, c0, c1, axis='Z', rough=0.42, s=7.0, coat=0.0):
    """Procedural wood with grain running along the object's local `axis`."""
    m, new = _newmat(name)
    if not new: return m
    nt = m.node_tree; b = _bsdf(m)
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    k = {'X': (s*0.05, s, s), 'Y': (s, s*0.05, s), 'Z': (s, s, s*0.05)}[axis]
    mp.inputs['Scale'].default_value = k
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'DIAGONAL'
    wv.inputs['Scale'].default_value = 1.0; wv.inputs['Distortion'].default_value = 7.0
    wv.inputs['Detail'].default_value = 3.0; wv.inputs['Detail Scale'].default_value = 1.2
    nt.links.new(mp.outputs['Vector'], wv.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 3
    nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MULTIPLY_ADD'
    nt.links.new(wv.outputs['Fac'], mx.inputs[0]); mx.inputs[1].default_value = 0.65
    nt.links.new(nz.outputs['Fac'], mx.inputs[2])
    mx2 = nt.nodes.new('ShaderNodeMath'); mx2.operation = 'MULTIPLY'; mx2.inputs[1].default_value = 0.75
    nt.links.new(mx.outputs[0], mx2.inputs[0])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (*c0, 1); ramp.color_ramp.elements[1].color = (*c1, 1)
    ramp.color_ramp.elements[0].position = 0.25; ramp.color_ramp.elements[1].position = 0.85
    nt.links.new(mx2.outputs[0], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.15
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.08; bp.inputs['Distance'].default_value = 0.001
    nt.links.new(wv.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m

def shade_mat(name, col, glow, trans=0.55):
    """Linen lamp shade: diffuse + translucency, a little self-glow so it reads as lit."""
    m, new = _newmat(name)
    if not new: return m
    nt = m.node_tree; b = _bsdf(m); out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 0.9
    b.inputs['Emission Color'].default_value = (1.0, 0.80, 0.55, 1); b.inputs['Emission Strength'].default_value = glow
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Z'
    wv.inputs['Scale'].default_value = 90; wv.inputs['Distortion'].default_value = 2.0; wv.inputs['Detail'].default_value = 2
    tcw = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tcw.outputs['Object'], wv.inputs['Vector'])
    _bump(nt, b, 700, 0.35, 3.0, extra=wv.outputs['Fac'])
    tl = nt.nodes.new('ShaderNodeBsdfTranslucent'); tl.inputs['Color'].default_value = (1.0, 0.86, 0.66, 1)
    mix = nt.nodes.new('ShaderNodeMixShader'); mix.inputs['Fac'].default_value = trans
    nt.links.new(b.outputs['BSDF'], mix.inputs[1]); nt.links.new(tl.outputs['BSDF'], mix.inputs[2])
    nt.links.new(mix.outputs['Shader'], out.inputs['Surface'])
    return m

def mesh_mat(name):
    """Office-chair mesh: dark woven grid, partly see-through."""
    m, new = _newmat(name)
    if not new: return m
    nt = m.node_tree; b = _bsdf(m); out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    b.inputs['Base Color'].default_value = (0.025, 0.025, 0.028, 1); b.inputs['Roughness'].default_value = 0.6
    b.inputs['Sheen Weight'].default_value = 0.3
    tc = nt.nodes.new('ShaderNodeTexCoord'); br = nt.nodes.new('ShaderNodeTexChecker'); br.inputs['Scale'].default_value = 260
    br.inputs['Color1'].default_value = (1, 1, 1, 1); br.inputs['Color2'].default_value = (0.55, 0.55, 0.55, 1)
    nt.links.new(tc.outputs['Object'], br.inputs['Vector'])
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(br.outputs['Color'], mix.inputs['Fac'])
    nt.links.new(tr.outputs['BSDF'], mix.inputs[1]); nt.links.new(b.outputs['BSDF'], mix.inputs[2])
    nt.links.new(mix.outputs['Shader'], out.inputs['Surface'])
    return m

def screen_mat(name, on=False):
    """Glossy black panel; with on=True a dim desktop-wallpaper gradient glows under the gloss."""
    m, new = _newmat(name)
    if not new: return m
    nt = m.node_tree; b = _bsdf(m)
    b.inputs['Base Color'].default_value = (0.004, 0.0045, 0.006, 1); b.inputs['Roughness'].default_value = 0.04
    b.inputs['Specular IOR Level'].default_value = 0.6
    if on:
        tc = nt.nodes.new('ShaderNodeTexCoord'); gr = nt.nodes.new('ShaderNodeTexGradient'); gr.gradient_type = 'LINEAR'
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, math.radians(35))
        nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], gr.inputs['Vector'])
        rp = nt.nodes.new('ShaderNodeValToRGB')
        rp.color_ramp.elements[0].color = (0.05, 0.09, 0.20, 1); rp.color_ramp.elements[1].color = (0.55, 0.38, 0.30, 1)
        nt.links.new(gr.outputs['Fac'], rp.inputs['Fac']); nt.links.new(rp.outputs['Color'], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = 1.2
    return m

def fur_mat(name, col):
    """Shaggy faux fur via bump only: tufty high-frequency noise, colour mottling, soft sheen."""
    m, new = _newmat(name)
    if not new: return m
    nt = m.node_tree; b = _bsdf(m)
    b.inputs['Roughness'].default_value = 1.0; b.inputs['Sheen Weight'].default_value = 0.35
    b.inputs['Sheen Roughness'].default_value = 0.7; b.inputs['Specular IOR Level'].default_value = 0.2
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n1 = nt.nodes.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 22; n1.inputs['Detail'].default_value = 3
    nt.links.new(tc.outputs['Object'], n1.inputs['Vector'])
    rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color = (*[c*0.7 for c in col], 1); rp.color_ramp.elements[1].color = (*[min(1, c*1.25) for c in col], 1)
    nt.links.new(n1.outputs['Fac'], rp.inputs['Fac']); nt.links.new(rp.outputs['Color'], b.inputs['Base Color'])
    n2 = nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 260; n2.inputs['Detail'].default_value = 12
    n2.inputs['Roughness'].default_value = 0.7; n2.inputs['Distortion'].default_value = 1.5
    nt.links.new(tc.outputs['Object'], n2.inputs['Vector'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 1.0; bp.inputs['Distance'].default_value = 0.006
    nt.links.new(n2.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m

def rug_mat(name):
    m, new = _newmat(name)
    if not new: return m
    nt = m.node_tree; b = _bsdf(m)
    path = os.path.join(TEX, 'rug_wool.png')
    if not os.path.exists(path): make_rug_texture(path)
    tc = nt.nodes.new('ShaderNodeTexCoord'); im = nt.nodes.new('ShaderNodeTexImage')
    im.image = bpy.data.images.load(path, check_existing=True); im.interpolation = 'Cubic'
    nt.links.new(tc.outputs['Generated'], im.inputs['Vector'])
    nt.links.new(im.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 1.0; b.inputs['Sheen Weight'].default_value = 0.5; b.inputs['Sheen Roughness'].default_value = 0.6
    b.inputs['Specular IOR Level'].default_value = 0.3
    bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(im.outputs['Color'], bw.inputs['Color'])
    sc = nt.nodes.new('ShaderNodeMath'); sc.operation = 'MULTIPLY'; sc.inputs[1].default_value = 0.6
    nt.links.new(bw.outputs['Val'], sc.inputs[0])
    nz = _bump(nt, b, 420, 0.45, 6.0, extra=sc.outputs[0])
    return m

def make_rug_texture(path):
    """Beni Ourain style: ivory wool, irregular hand-drawn charcoal lozenge lattice, mottled pile."""
    import numpy as np
    from PIL import Image
    os.makedirs(os.path.dirname(path), exist_ok=True)
    W, Hh = 1600, 1000                      # 2.44 x 1.52 m -> ~1.5 mm/px
    rng = np.random.default_rng(7)
    def smooth(n, sx, sy):
        a = rng.random((sy, sx)).astype(np.float32)
        return np.asarray(Image.fromarray((a*255).astype(np.uint8)).resize((W, Hh), Image.BICUBIC), np.float32)/255
    u = np.linspace(0, 2.44, W)[None, :].repeat(Hh, 0); v = np.linspace(0, 1.52, Hh)[:, None].repeat(W, 1)
    wob = (smooth(0, 9, 6) - 0.5) * 0.10 + (smooth(0, 30, 19) - 0.5) * 0.03
    p = 0.44
    a = ((u + v*1.15 + wob) / p) % 1.0; bb = ((u - v*1.15 + wob*0.8) / p) % 1.0
    thick = 0.018 + (smooth(0, 14, 9) - 0.5) * 0.02
    d = np.minimum(np.minimum(a, 1-a), np.minimum(bb, 1-bb)) * p
    line = np.clip(1 - (d - thick/2) / 0.006, 0, 1)
    gaps = smooth(0, 40, 25) > 0.18                          # broken, hand-knotted lines
    line *= gaps
    # sparse diamond motifs in some cells
    ca = np.floor((u + v*1.15 + wob)/p); cb = np.floor((u - v*1.15 + wob*0.8)/p)
    cellr = (np.sin(ca*12.9898 + cb*78.233) * 43758.5453) % 1.0
    ctr = np.maximum(np.abs(a-0.5), np.abs(bb-0.5)) * p
    dots = ((cellr > 0.78) & (ctr < 0.028)).astype(np.float32)
    ink = np.clip(line + dots, 0, 1) * (0.75 + 0.2*smooth(0, 20, 12))
    mott = smooth(0, 120, 75)*0.06 + smooth(0, 25, 16)*0.05 + rng.random((Hh, W)).astype(np.float32)*0.05
    base = np.stack([0.68, 0.63, 0.54])[None, None, :] * (0.93 + mott[..., None])
    dark = np.array([0.19, 0.17, 0.15])[None, None, :] * (0.9 + mott[..., None])
    img = base*(1-ink[..., None]) + dark*ink[..., None]
    # slightly darker soft border band at the selvedge
    e = np.minimum(np.minimum(u, 2.44-u), np.minimum(v, 1.52-v))
    img *= (0.94 + 0.06*np.clip(e/0.03, 0, 1))[..., None]
    srgb = np.where(img <= 0.0031308, img*12.92, 1.055*np.power(np.clip(img, 0, 1), 1/2.4) - 0.055)
    Image.fromarray((np.clip(srgb, 0, 1)*255).astype(np.uint8)[::-1]).save(path)

# ------------------------------------------------------------------ geometry helpers
def root(name, x, y, rot, z=0.0):
    e = bpy.data.objects.new(name, None); C.objects.link(e)
    e.location = (x, y, z); e.rotation_euler = (0, 0, math.radians(rot)); e.empty_display_size = 0.2
    return e

def obj(name, bm, mats, parent, loc=(0, 0, 0), rot=(0, 0, 0), smooth=True, mat_idx=None):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if smooth:
        me.shade_smooth()
        try: me.set_sharp_from_angle(angle=math.radians(36))
        except Exception: pass
    o = bpy.data.objects.new(name, me); C.objects.link(o)
    for m in (mats if isinstance(mats, (list, tuple)) else [mats]): me.materials.append(m)
    o.parent = parent; o.location = loc; o.rotation_euler = rot
    return o

def rbox(w, d, h, bev=0.0, seg=2, z0=0.0, x=0.0, y=0.0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(w, d, h), verts=bm.verts); bmesh.ops.translate(bm, vec=(x, y, z0 + h/2), verts=bm.verts)
    if bev > 0: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bev, offset_type='OFFSET', segments=seg, profile=0.5, affect='EDGES', clamp_overlap=True)
    return bm

def tbox(wb, db, wt, dt, h, bev=0.0, seg=2):
    """Tapered box: bottom wb x db, top wt x dt, z 0..h."""
    bm = rbox(1, 1, h)
    for v in bm.verts:
        if v.co.z > h/2: v.co.x *= wt; v.co.y *= dt
        else: v.co.x *= wb; v.co.y *= db
    if bev > 0: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bev, offset_type='OFFSET', segments=seg, profile=0.5, affect='EDGES', clamp_overlap=True)
    return bm

def lathe(prof, n=32, closed=False):
    """Revolve (r, z) profile around local z."""
    bm = bmesh.new(); vs = [bm.verts.new((max(r, 0.0), 0, z)) for r, z in prof]
    es = [bm.edges.new((vs[i], vs[i+1])) for i in range(len(vs)-1)]
    if closed: es.append(bm.edges.new((vs[-1], vs[0])))
    bmesh.ops.spin(bm, geom=vs + es, cent=(0, 0, 0), axis=(0, 0, 1), angle=2*math.pi, steps=n, use_merge=True)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    return bm

def cylb(r, h, n=24, z0=0.0, r2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=n, radius1=r, radius2=r if r2 is None else r2, depth=h)
    bmesh.ops.translate(bm, vec=(0, 0, z0 + h/2), verts=bm.verts)
    return bm

def rod(name, p0, p1, r0, r1, mat, parent, n=12):
    p0, p1 = Vector(p0), Vector(p1); L = (p1 - p0).length
    o = obj(name, cylb(r0, L, n, 0.0, r1), mat, parent, loc=p0)
    o.rotation_euler = (p1 - p0).to_track_quat('Z', 'Y').to_euler()
    return o

def tube(name, pts, r, mat, parent, closed=False, kind='POLY', res=2):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = res
    cu.use_fill_caps = True; cu.resolution_u = 6
    sp = cu.splines.new(kind); sp.points.add(len(pts) - 1)
    for p, c in zip(sp.points, pts): p.co = (*c, 1)
    sp.use_cyclic_u = closed
    if kind == 'NURBS': sp.order_u = 3; sp.use_endpoint_u = not closed
    o = bpy.data.objects.new(name, cu); C.objects.link(o); cu.materials.append(mat); o.parent = parent
    return o

def torus_bm(R, r, nu=48, nv=16, sz=1.0):
    bm = bmesh.new(); rows = []
    for i in range(nu):
        a = 2*math.pi*i/nu; row = []
        for j in range(nv):
            b = 2*math.pi*j/nv
            row.append(bm.verts.new(((R + r*math.cos(b))*math.cos(a), (R + r*math.cos(b))*math.sin(a), r*math.sin(b)*sz)))
        rows.append(row)
    for i in range(nu):
        for j in range(nv):
            bm.faces.new((rows[i][j], rows[(i+1) % nu][j], rows[(i+1) % nu][(j+1) % nv], rows[i][(j+1) % nv]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm

def catenary(a, b, sag, n=24):
    a, b = Vector(a), Vector(b)
    return [tuple(a + (b - a)*t - Vector((0, 0, sag*4*t*(1 - t)))) for t in (k/n for k in range(n + 1))]

# ------------------------------------------------------------------ materials used
def mats():
    return dict(
        wz=wood('fd_walnut_z', (0.11, 0.058, 0.03), (0.23, 0.125, 0.066), 'Z', 0.45, coat=0.2),
        wx=wood('fd_walnut_x', (0.11, 0.058, 0.03), (0.23, 0.125, 0.066), 'X', 0.45, coat=0.2),
        wy=wood('fd_walnut_y', (0.11, 0.058, 0.03), (0.23, 0.125, 0.066), 'Y', 0.45, coat=0.2),
        oak=wood('fd_oak_x', (0.50, 0.35, 0.21), (0.66, 0.50, 0.33), 'X', 0.4, s=6.0, coat=0.25),
        glass=P('fd_glass', (0.93, 0.985, 0.955), 0.0, trans=1.0, ior=1.52),
        gedge=P('fd_glass_edge', (0.30, 0.62, 0.48), 0.06, trans=1.0, ior=1.52),
        uph=P('fd_upholstery', (0.40, 0.345, 0.28), 0.88, sheen=0.5, bump=(380, 0.25, 6.0)),
        bsteel=P('fd_black_steel', (0.025, 0.025, 0.027), 0.42, metal=0.6),
        alu=P('fd_alu', (0.78, 0.78, 0.80), 0.25, metal=1.0, bump=(2000, 0.02)),
        chrome=P('fd_chrome', (0.9, 0.9, 0.92), 0.06, metal=1.0),
        brass=P('fd_brass', (0.80, 0.60, 0.33), 0.28, metal=1.0),
        plastic=P('fd_black_plastic', (0.03, 0.03, 0.032), 0.45),
        cfab=P('fd_chair_fabric', (0.045, 0.047, 0.052), 0.9, sheen=0.4, bump=(500, 0.3)),
        mesh=mesh_mat('fd_mesh'),
        bezel=P('fd_tv_bezel', (0.015, 0.015, 0.017), 0.3, metal=0.4),
        tvscr=screen_mat('fd_tv_screen'),
        monscr=screen_mat('fd_monitor_screen', on=True),
        cord=P('fd_cord', (0.02, 0.02, 0.02), 0.45),
        wcord=P('fd_cord_white', (0.85, 0.85, 0.83), 0.4),
        socket=P('fd_socket', (0.92, 0.92, 0.90), 0.3),
        linen=shade_mat('fd_linen_shade', (0.78, 0.72, 0.62), 0.5),
        diff=P('fd_diffuser', (0.95, 0.93, 0.90), 0.5, emit=((1.0, 0.82, 0.6), 4.0)),
        fur=fur_mat('fd_fur', (0.36, 0.33, 0.30)),
        fur2=fur_mat('fd_fur_inner', (0.44, 0.40, 0.36)),
        rug=rug_mat('fd_rug_wool'),
        white=P('fd_white_ceramic', (0.90, 0.89, 0.86), 0.12, coat=0.3),
        coffee=P('fd_coffee', (0.06, 0.03, 0.015), 0.05),
        keys=P('fd_keys', (0.82, 0.82, 0.80), 0.45),
        paper=P('fd_paper', (0.90, 0.88, 0.82), 0.8),
        cover=P('fd_notebook', (0.10, 0.18, 0.16), 0.6, sheen=0.2),
        lamp=P('fd_lamp_black', (0.03, 0.03, 0.03), 0.35),
        bulb=P('fd_bulb', (1, 1, 1), 0.2, emit=((1.0, 0.85, 0.62), 12.0)),
    )

# ------------------------------------------------------------------ pieces
def dining_table(f, M):
    w, d, hh = f['w'], f['d'], f.get('h', 0.75); R = root('FD Dining table', f['x'], f['y'], f.get('rot', 0))
    t = 0.012; z0 = hh - t
    bm = rbox(w, d, t, z0=z0)
    # rounded corners, then a polished bevel on the top arris and a small one below
    vert_e = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 1e-4]
    bmesh.ops.bevel(bm, geom=vert_e, offset=0.02, offset_type='OFFSET', segments=4, profile=0.5, affect='EDGES')
    top_e = [e for e in bm.edges if all(abs(v.co.z - hh) < 1e-5 for v in e.verts) and any(len(fc.verts) and abs(fc.normal.z) < 0.5 for fc in e.link_faces)]
    bmesh.ops.bevel(bm, geom=top_e, offset=0.006, offset_type='OFFSET', segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
    bot_e = [e for e in bm.edges if all(abs(v.co.z - z0) < 1e-5 for v in e.verts) and any(abs(fc.normal.z) < 0.5 for fc in e.link_faces)]
    bmesh.ops.bevel(bm, geom=bot_e, offset=0.002, offset_type='OFFSET', segments=1, profile=0.5, affect='EDGES', clamp_overlap=True)
    bm.normal_update()
    for fc in bm.faces: fc.material_index = 0 if abs(fc.normal.z) > 0.999 else 1
    o = obj('FD Dining table glass', bm, [M['glass'], M['gedge']], R, smooth=True)
    for pl in o.data.polygons:
        if abs(pl.normal.z) > 0.999: pl.use_smooth = False    # flat faces stay optically flat
    # brown-wood frame: tapered legs set at the corners (clear of the chairs), shaped aprons
    lx, ly, ah = w/2 - 0.045, d/2 - 0.05, 0.085
    for sx in (-1, 1):
        for sy in (-1, 1):
            o = obj(f'FD Dining table leg{sx}{sy}', tbox(0.032, 0.032, 0.048, 0.048, z0 - 0.003, 0.004), M['wz'], R, loc=(sx*lx, sy*ly, 0))
            o.rotation_euler = (sy*math.radians(-1.2), sx*math.radians(1.2), 0)   # slight splay
            obj(f'FD Dining table pad{sx}{sy}', cylb(0.012, 0.003, 12, z0 - 0.003), M['chrome'], R, loc=(sx*(lx - 0.01), sy*(ly - 0.01), 0))
    def apron(name, L, along_x, pos):
        bm = rbox(L, 0.024, ah, 0.003, 2, z0 - 0.003 - ah)
        for v in bm.verts:        # gentle arch on the lower edge
            if v.co.z < z0 - 0.003 - ah/2: v.co.z += 0.022 * (1 - (2*v.co.x/L)**2)
        o = obj(name, bm, M['wx'], R, loc=pos)
        if not along_x: o.rotation_euler = (0, 0, math.pi/2)
    for sy in (-1, 1): apron(f'FD Dining table apronL{sy}', 2*lx - 0.04, True, (0, sy*ly, 0))
    for sx in (-1, 1): apron(f'FD Dining table apronE{sx}', 2*ly - 0.04, False, (sx*lx, 0, 0))
    obj('FD Dining table rail', rbox(0.04, 2*ly - 0.03, 0.03, 0.004, 2, z0 - 0.033), M['wy'], R)

def dining_chair(f, M):
    w, d = f['w'], f['d']; nm = f['label']; R = root(f'FD {nm}', f['x'], f['y'], f.get('rot', 0))
    fx, fy, by = w/2 - 0.035, -d/2 + 0.04, d/2 - 0.075
    sh = 0.385; tilt = math.radians(-8)
    for sx in (-1, 1):
        obj(f'FD {nm} legF{sx}', tbox(0.024, 0.024, 0.036, 0.036, sh, 0.003), M['wz'], R, loc=(sx*fx, fy, 0))
        o = obj(f'FD {nm} legB{sx}', tbox(0.024, 0.026, 0.034, 0.036, sh + 0.01, 0.003), M['wz'], R, loc=(sx*fx, by - 0.012, 0))
        o.rotation_euler = (math.radians(3), 0, 0)        # back legs rake backwards slightly
        o = obj(f'FD {nm} post{sx}', tbox(0.034, 0.034, 0.028, 0.026, 0.44, 0.003), M['wz'], R, loc=(sx*fx, by, sh - 0.01))
        o.rotation_euler = (tilt, 0, 0)
        # side rail + low stretcher
        obj(f'FD {nm} rail{sx}', rbox(0.02, by - fy - 0.02, 0.06, 0.003, 2, sh - 0.065), M['wy'], R, loc=(sx*fx, (fy + by)/2, 0))
        obj(f'FD {nm} str{sx}', rbox(0.016, by - fy, 0.018, 0.003, 2, 0.13), M['wy'], R, loc=(sx*fx, (fy + by)/2 - 0.005, 0))
    obj(f'FD {nm} railF', rbox(2*fx - 0.02, 0.02, 0.06, 0.003, 2, sh - 0.065), M['wx'], R, loc=(0, fy, 0))
    obj(f'FD {nm} railB', rbox(2*fx - 0.02, 0.02, 0.06, 0.003, 2, sh - 0.065), M['wx'], R, loc=(0, by, 0))
    # upholstered seat with a slight crown
    bm = rbox(w - 0.025, d - 0.075, 0.07, 0.024, 4, sh - 0.005)
    for v in bm.verts:
        if v.co.z > sh + 0.04: v.co.z += 0.008 * (1 - (2*v.co.x/w)**2) * (1 - (2*v.co.y/d)**2)
    obj(f'FD {nm} seat', bm, M['uph'], R, loc=(0, -0.01, 0))
    # curved upholstered back pad between the posts + wooden crest rail
    for k, (zc, hgt, thk, mat, bev) in enumerate([(0.24, 0.20, 0.035, M['uph'], 0.014), (0.415, 0.035, 0.022, M['wx'], 0.006)]):
        bm = rbox(2*fx + (0.0 if k else -0.02), thk, hgt, bev, 3, -hgt/2)
        for v in bm.verts: v.co.y -= 0.35 * v.co.x**2
        s = math.sin(-tilt); c = math.cos(tilt)
        obj(f'FD {nm} back{k}', bm, mat, R, loc=(0, by + zc*s + 0.004, sh - 0.01 + zc*c), rot=(tilt, 0, 0))

def desk(f, M, kit=True):
    w, d, hh = f['w'], f['d'], f.get('h', 0.75); nm = f['label']; R = root(f'FD {nm}', f['x'], f['y'], f.get('rot', 0))
    t = 0.026
    obj(f'FD {nm} top', rbox(w, d, t, 0.005, 3, hh - t), M['oak'], R)
    # black steel sled legs
    lx = w/2 - 0.08; yy = d/2 - 0.06
    for sx in (-1, 1):
        for sy in (-1, 1):
            obj(f'FD {nm} up{sx}{sy}', rbox(0.02, 0.04, hh - t - 0.04, 0.003, 2, 0.02), M['bsteel'], R, loc=(sx*lx, sy*yy, 0))
        obj(f'FD {nm} foot{sx}', rbox(0.02, 2*yy + 0.04, 0.02, 0.003, 2, 0.0), M['bsteel'], R, loc=(sx*lx, 0, 0))
        obj(f'FD {nm} bar{sx}', rbox(0.02, 2*yy + 0.04, 0.02, 0.003, 2, hh - t - 0.02), M['bsteel'], R, loc=(sx*lx, 0, 0))
        for sy in (-1, 1): obj(f'FD {nm} glide{sx}{sy}', rbox(0.022, 0.03, 0.004, 0.001, 1, -0.002), M['plastic'], R, loc=(sx*lx, sy*yy, 0))
    obj(f'FD {nm} back', rbox(2*lx, 0.02, 0.04, 0.003, 2, hh - t - 0.12), M['bsteel'], R, loc=(0, yy, 0))
    # slim drawer under the top, front at local -y
    dw = min(0.56, w*0.4); obj(f'FD {nm} drawer', rbox(dw, d - 0.16, 0.065, 0.002, 1, hh - t - 0.065), M['oak'], R, loc=(0, 0.02, 0))
    obj(f'FD {nm} drawerfront', rbox(dw + 0.01, 0.018, 0.068, 0.003, 2, hh - t - 0.07), M['oak'], R, loc=(0, -d/2 + 0.07, 0))
    obj(f'FD {nm} pull', rbox(0.12, 0.012, 0.01, 0.002, 1, hh - t - 0.06), M['brass'], R, loc=(0, -d/2 + 0.056, 0))
    if not kit: return
    z = hh
    # monitor on a clamp arm
    cy = d/2 - 0.04
    obj(f'FD {nm} clamp', rbox(0.06, 0.07, 0.03, 0.004, 2, z), M['bsteel'], R, loc=(0, cy, 0))
    obj(f'FD {nm} clampjaw', rbox(0.05, 0.07, 0.02, 0.003, 2, z - t - 0.035), M['bsteel'], R, loc=(0, cy, 0))
    obj(f'FD {nm} pole', cylb(0.016, 0.36, 20, z + 0.03), M['bsteel'], R, loc=(0, cy, 0))
    rod(f'FD {nm} arm', (0, cy, z + 0.33), (0, cy - 0.12, z + 0.33), 0.014, 0.014, M['bsteel'], R)
    mz = z + 0.33; my = cy - 0.15; mw, mh = 0.615, 0.36
    obj(f'FD {nm} vesa', rbox(0.1, 0.03, 0.1, 0.005, 2, mz - 0.05), M['bsteel'], R, loc=(0, my + 0.025, 0))
    obj(f'FD {nm} monback', rbox(mw*0.7, 0.02, mh*0.6, 0.008, 3, mz - mh*0.3), M['plastic'], R, loc=(0, my + 0.012, 0))
    obj(f'FD {nm} monitor', rbox(mw, 0.008, mh, 0.002, 1, mz - mh/2), M['plastic'], R, loc=(0, my, 0))
    bm = rbox(mw - 0.012, 0.001, mh - 0.03, 0, 1, mz - mh/2 + 0.02)
    obj(f'FD {nm} monscreen', bm, M['monscr'], R, loc=(0, my - 0.0045, 0), smooth=False)
    # keyboard: aluminium tray + key grid
    kx, ky = 0.0, -0.08
    obj(f'FD {nm} kbd', rbox(0.36, 0.12, 0.008, 0.003, 2, z), M['alu'], R, loc=(kx, ky, 0))
    bm = bmesh.new()
    for r_ in range(5):
        for c_ in range(15):
            ww = 0.019 if not (r_ == 0 and 4 <= c_ <= 9) else 0.0
            if r_ == 0 and c_ == 5: ww = 0.12
            if ww == 0: continue
            kb = rbox(ww, 0.0175, 0.004, 0.0012, 1, z + 0.008, -0.165 + 0.0225*c_ + (ww - 0.019)/2, ky - 0.045 + 0.0225*r_)
            me = bpy.data.meshes.new('tmp'); kb.to_mesh(me); kb.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    obj(f'FD {nm} keys', bm, M['keys'], R, loc=(kx, 0, 0), smooth=False)
    # mouse
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=1.0)
    for v in bm.verts:
        v.co.x *= 0.031; v.co.y *= 0.058; v.co.z = max(v.co.z, 0.0) * 0.034
    obj(f'FD {nm} mouse', bm, M['plastic'], R, loc=(0.30, -0.07, z))
    obj(f'FD {nm} mousepad', rbox(0.22, 0.18, 0.003, 0.001, 1, z), M['cfab'], R, loc=(0.30, -0.07, 0))
    # notebook + pen
    nb = root(f'FD {nm} nb', 0, 0, 0); nb.parent = R; nb.location = (-0.42, -0.10, z); nb.rotation_euler = (0, 0, math.radians(9))
    obj(f'FD {nm} nbcover', rbox(0.152, 0.212, 0.003, 0.001, 1, 0.0), M['cover'], nb)
    obj(f'FD {nm} nbpages', rbox(0.146, 0.206, 0.009, 0.0, 1, 0.003), M['paper'], nb, loc=(0.002, 0, 0))
    obj(f'FD {nm} nbtop', rbox(0.152, 0.212, 0.002, 0.0008, 1, 0.012), M['cover'], nb)
    rod(f'FD {nm} pen', (0.09, -0.08, 0.004), (0.10, 0.06, 0.004), 0.004, 0.004, M['brass'], nb)
    # mug
    mug = lathe([(0, 0.0), (0.04, 0.0), (0.042, 0.004), (0.042, 0.094), (0.039, 0.096), (0.037, 0.092), (0.037, 0.075), (0, 0.075)], 28)
    m = obj(f'FD {nm} mug', mug, M['white'], R, loc=(0.52, 0.10, z))
    obj(f'FD {nm} coffee', cylb(0.0368, 0.002, 24, 0.074), M['coffee'], R, loc=(0.52, 0.10, z))
    hb = torus_bm(0.026, 0.0055, 20, 8)
    o = obj(f'FD {nm} handle', hb, M['white'], R, loc=(0.562, 0.10, z + 0.05), rot=(math.pi/2, 0, 0))
    o.scale = (0.75, 1, 1)
    # architect desk lamp at the left-back corner
    lx_, ly_ = -w/2 + 0.14, d/2 - 0.13
    L = root(f'FD {nm} lamp', 0, 0, 0); L.parent = R; L.location = (lx_, ly_, z); L.rotation_euler = (0, 0, math.radians(-35))
    obj(f'FD {nm} lampbase', lathe([(0, 0), (0.075, 0), (0.075, 0.012), (0.06, 0.024), (0, 0.024)], 32), M['lamp'], L)
    j1 = (0, 0.0, 0.03); j2 = (0, 0.07, 0.40); j3 = (0, -0.22, 0.47)
    for s_ in (-1, 1):
        rod(f'FD {nm} lampA{s_}', (s_*0.012, j1[1], j1[2]), (s_*0.012, j2[1], j2[2]), 0.0045, 0.0045, M['lamp'], L, 8)
        rod(f'FD {nm} lampB{s_}', (s_*0.012, j2[1], j2[2]), (s_*0.012, j3[1], j3[2]), 0.004, 0.004, M['lamp'], L, 8)
    for jn, j in (('j1', j1), ('j2', j2)):
        o = obj(f'FD {nm} lamp{jn}', cylb(0.012, 0.034, 16, -0.017), M['brass'], L, loc=j, rot=(0, math.pi/2, 0))
    head = lathe([(0.012, 0.03), (0.022, 0.02), (0.03, 0.0), (0.062, -0.075), (0.059, -0.076), (0.027, -0.004), (0.02, 0.016), (0.0, 0.02)], 28)
    obj(f'FD {nm} lamphead', head, M['lamp'], L, loc=(0, j3[1] - 0.02, j3[2] - 0.01), rot=(math.radians(18), 0, 0))
    obj(f'FD {nm} lampbulb', cylb(0.035, 0.003, 20, -0.07), M['bulb'], L, loc=(0, j3[1] - 0.042, j3[2] - 0.01), rot=(math.radians(18), 0, 0))
    # cables dropping behind the desk
    tube(f'FD {nm} cable', [(0.02, my + 0.03, mz - 0.05), (0.03, cy + 0.01, z + 0.15), (0.03, d/2 + 0.02, z - 0.02), (0.05, d/2 + 0.03, 0.3), (0.1, d/2 + 0.03, 0.01)], 0.003, M['cord'], R, kind='NURBS')

def office_chair(f, M):
    nm = f['label']; R = root(f'FD {nm}', f['x'], f['y'], f.get('rot', 0))
    # five-star aluminium base with twin-wheel casters
    for k in range(5):
        a = math.radians(90 + 72*k + 36)
        bm = rbox(0.25, 1, 1)
        for v in bm.verts:   # beam from hub (x=0) to tip (x=0.25), tapering, drooping toward the tip
            u = v.co.x/0.25 + 0.5
            v.co.x = 0.03 + u*0.24
            v.co.y = (0.045 - 0.02*u) * (1 if v.co.y > 0 else -1) / 2
            v.co.z = (0.11 - 0.025*u) if v.co.z > 0 else (0.085 - 0.012*u)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.005, offset_type='OFFSET', segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
        obj(f'FD {nm} spoke{k}', bm, M['alu'], R, rot=(0, 0, a))
        tx, ty = 0.265*math.cos(a), 0.265*math.sin(a)
        obj(f'FD {nm} stem{k}', cylb(0.008, 0.03, 10, 0.045), M['chrome'], R, loc=(tx, ty, 0))
        obj(f'FD {nm} hood{k}', rbox(0.035, 0.05, 0.02, 0.006, 2, 0.038), M['plastic'], R, loc=(tx, ty, 0), rot=(0, 0, a + math.pi/2))
        for s in (-1, 1):
            wx_, wy_ = tx + s*0.012*math.cos(a + math.pi/2), ty + s*0.012*math.sin(a + math.pi/2)
            o = obj(f'FD {nm} wheel{k}{s}', cylb(0.025, 0.014, 18, -0.007), M['plastic'], R, loc=(wx_, wy_, 0.025))
            o.rotation_euler = (0, math.pi/2, a + math.pi/2)
    obj(f'FD {nm} hub', lathe([(0, 0.08), (0.05, 0.08), (0.05, 0.11), (0.032, 0.125), (0, 0.125)], 24), M['alu'], R)
    obj(f'FD {nm} sleeve', cylb(0.028, 0.18, 24, 0.12), M['plastic'], R)
    obj(f'FD {nm} piston', cylb(0.015, 0.09, 20, 0.29), M['chrome'], R)
    obj(f'FD {nm} mech', rbox(0.22, 0.26, 0.04, 0.008, 2, 0.375), M['plastic'], R, loc=(0, 0.01, 0))
    rod(f'FD {nm} lever', (0.1, -0.06, 0.39), (0.2, -0.1, 0.385), 0.006, 0.006, M['plastic'], R)
    obj(f'FD {nm} leverknob', cylb(0.012, 0.03, 12, -0.015), M['plastic'], R, loc=(0.2, -0.1, 0.385), rot=(0, math.pi/2, 0.4))
    # contoured seat cushion
    bm = rbox(0.49, 0.47, 0.07, 0.03, 4, 0.415)
    for v in bm.verts:
        if v.co.z > 0.45: v.co.z += 0.015*(2*v.co.x/0.49)**2 - 0.008*(1 - (2*v.co.y/0.47)**2)
        if v.co.y < -0.18 and v.co.z > 0.45: v.co.z -= 0.012*((-v.co.y - 0.18)/0.055)   # waterfall front
    obj(f'FD {nm} seat', bm, M['cfab'], R, loc=(0, -0.02, 0))
    obj(f'FD {nm} seatpan', rbox(0.46, 0.44, 0.02, 0.01, 2, 0.405), M['plastic'], R, loc=(0, -0.02, 0))
    # mesh back on a curved frame, slight recline and lumbar bulge
    z0, z1, y0, tl = 0.60, 1.10, 0.20, math.tan(math.radians(11))
    def by(x, zz): return y0 + (zz - z0)*tl - 0.55*x*x - 0.018*math.exp(-((zz - 0.72)/0.07)**2)
    def hw(zz):
        base = 0.205 + 0.025*(zz - z0)/(z1 - z0); rr = 0.07
        if zz > z1 - rr: base -= rr - math.sqrt(max(0, rr*rr - (zz - (z1 - rr))**2))
        if zz < z0 + rr: base -= rr - math.sqrt(max(0, rr*rr - ((z0 + rr) - zz)**2))
        return base
    nx, nz = 14, 20; bm = bmesh.new(); grid = []
    for j in range(nz + 1):
        zz = z0 + 0.004 + (z1 - z0 - 0.008)*j/nz; row = []
        for i in range(nx + 1):
            x = (2*i/nx - 1) * hw(zz); row.append(bm.verts.new((x, by(x, zz), zz)))
        grid.append(row)
    for j in range(nz):
        for i in range(nx): bm.faces.new((grid[j][i], grid[j][i+1], grid[j+1][i+1], grid[j+1][i]))
    obj(f'FD {nm} mesh', bm, M['mesh'], R)
    loop = []
    for j in range(nz + 1): zz = z0 + (z1 - z0)*j/nz; loop.append((hw(zz), by(hw(zz), zz) + 0.004, zz))
    for j in range(nz, -1, -1): zz = z0 + (z1 - z0)*j/nz; loop.append((-hw(zz), by(-hw(zz), zz) + 0.004, zz))
    tube(f'FD {nm} frame', loop, 0.013, M['plastic'], R, closed=True)
    tube(f'FD {nm} spine', [(0, 0.08, 0.40), (0, 0.24, 0.42), (0, 0.27, 0.55), (0, by(0, 0.66) + 0.03, 0.66), (0, by(0, 0.80) + 0.02, 0.80)], 0.02, M['plastic'], R, kind='NURBS')
    obj(f'FD {nm} lumbar', rbox(0.30, 0.02, 0.07, 0.008, 2, 0.70), M['plastic'], R, loc=(0, by(0, 0.735) + 0.018, 0))
    # adjustable armrests
    for s in (-1, 1):
        ax = s*0.255
        tube(f'FD {nm} armbr{s}', [(s*0.09, 0.03, 0.40), (s*0.2, 0.03, 0.40), (ax, 0.03, 0.43), (ax, 0.03, 0.47)], 0.012, M['plastic'], R, kind='NURBS')
        obj(f'FD {nm} armpost{s}', rbox(0.025, 0.05, 0.19, 0.006, 2, 0.46), M['plastic'], R, loc=(ax, 0.03, 0))
        obj(f'FD {nm} armpad{s}', rbox(0.07, 0.24, 0.026, 0.011, 3, 0.645), M['cfab'], R, loc=(ax, 0.0, 0))

def tv(f, M):
    w = f['w']; z = f.get('z', 1.0); hh = w*0.5625; R = root('FD 55in TV', f['x'], f['y'], f.get('rot', 0))
    fy = -0.0225
    obj('FD TV panel', rbox(w, 0.006, hh, 0.002, 2, z), M['bezel'], R, loc=(0, fy + 0.003, 0))
    obj('FD TV screen', rbox(w - 0.014, 0.0008, hh - 0.014, 0, 1, z + 0.007), M['tvscr'], R, loc=(0, fy - 0.0002, 0), smooth=False)
    obj('FD TV body', rbox(w*0.78, 0.022, hh*0.62, 0.008, 3, z + 0.03), M['bezel'], R, loc=(0, fy + 0.017, 0))
    obj('FD TV logo', rbox(0.04, 0.001, 0.006, 0, 1, z + 0.002), M['alu'], R, loc=(0, fy - 0.0002, 0), smooth=False)
    # slim wall mount: plate on the wall + two arms (visible only from the side)
    obj('FD TV wallplate', rbox(0.42, 0.006, 0.26, 0.002, 1, z + 0.22), M['bsteel'], R, loc=(0, 0.031, 0))
    for s in (-1, 1): obj(f'FD TV mountarm{s}', rbox(0.03, 0.012, 0.36, 0.003, 1, z + 0.17), M['bsteel'], R, loc=(s*0.18, 0.023, 0))

def pendant(f, M, ctx):
    x, y, z = f['x'], f['y'], f.get('z', 1.6); R = root('FD Plug-in pendant', x, y, 0)
    r, h = 0.225, 0.23; zb = z - 0.10
    obj('FD pendant shade', lathe([(r, zb), (r, zb + h), (r - 0.003, zb + h), (r - 0.003, zb)], 64, closed=True), M['linen'], R)
    for zz in (zb + 0.002, zb + h - 0.002):
        obj(f'FD pendant ring{zz:.2f}', torus_bm(r - 0.004, 0.0025, 64, 6), M['brass'], R, loc=(0, 0, zz))
    obj('FD pendant diffuser', cylb(r - 0.006, 0.002, 48, zb + 0.012), M['diff'], R)
    for k in range(3):
        a = 2*math.pi*k/3 + 0.3
        rod(f'FD pendant spider{k}', (0, 0, zb + h - 0.03), ((r - 0.006)*math.cos(a), (r - 0.006)*math.sin(a), zb + h - 0.004), 0.002, 0.002, M['brass'], R, 6)
    obj('FD pendant holder', cylb(0.018, 0.06, 20, zb + h - 0.06), M['brass'], R)
    obj('FD pendant bulb', lathe([(0, z - 0.06), (0.03, z - 0.04), (0.032, z - 0.01), (0.014, z + 0.02), (0, z + 0.02)], 20), M['bulb'], R)
    # fabric cord: up to a ceiling swag hook, swagged across the ceiling to the NE corner, down to a wall socket
    cz = H - 0.03
    pts = [(x, y, zb + h), (x, y, cz)]
    hooks = [(x, y), (12.85, 5.78), (14.24, 5.955)]
    for (a, b) in zip(hooks, hooks[1:]):
        pts += catenary((a[0], a[1], cz - 0.01), (b[0], b[1], cz - 0.01), 0.12, 20)[1:]
    sx, sy = 14.27, 5.93
    pts += [(sx, sy, cz - 0.12), (sx, sy, 1.15)]
    for i, (hx, hy) in enumerate(hooks):
        bm = torus_bm(0.012, 0.0025, 16, 6)
        obj(f'FD pendant hook{i}', bm, M['brass'], None, loc=(hx, hy, H - 0.015), rot=(math.pi/2, 0, 0))
        obj(f'FD pendant hookbase{i}', cylb(0.008, 0.008, 12, H - 0.008), M['brass'], None, loc=(hx, hy, 0))
    o = tube('FD pendant cord', [(p[0] - x, p[1] - y, p[2]) for p in pts], 0.0035, M['cord'], R)
    o.data.splines[0].use_smooth = True
    # inline rocker switch and the run to a low socket on the east wall
    obj('FD pendant switch', rbox(0.024, 0.016, 0.07, 0.006, 2, 1.08), M['cord'], R, loc=(sx - x, sy - y, 0))
    tube('FD pendant cord2', [(sx - x, sy - y, 1.08), (sx - x, sy - y, 0.42), (sx - x, sy - y - 0.03, 0.34), (14.29 - x, 5.86 - y, 0.31)], 0.0035, M['cord'], R, kind='NURBS')
    obj('FD pendant socket', rbox(0.006, 0.07, 0.115, 0.0015, 1, 0.255), M['socket'], None, loc=(14.311, 5.86, 0))
    obj('FD pendant plug', rbox(0.02, 0.035, 0.045, 0.006, 2, 0.285), M['cord'], None, loc=(14.30, 5.86, 0))

def floor_lamp(f, M):
    x, y = f['x'], f['y']; R = root('FD Floor lamp', x, y, 0)
    apex = (0, 0, 1.12); fr = 0.17
    for k in range(3):
        a = math.radians(90 + 120*k + 20)
        p0 = (fr*math.cos(a), fr*math.sin(a), 0.0); p1 = (0.02*math.cos(a), 0.02*math.sin(a), 1.12)
        rod(f'FD Floor lamp leg{k}', p0, p1, 0.011, 0.014, M['wz'], R, 12)
        obj(f'FD Floor lamp foot{k}', cylb(0.012, 0.012, 12, 0.0), M['brass'], R, loc=p0)
    obj('FD Floor lamp collar', cylb(0.03, 0.05, 24, 1.10), M['brass'], R)
    obj('FD Floor lamp stem', cylb(0.008, 0.16, 12, 1.15), M['brass'], R)
    r, zb, h = 0.20, 1.28, 0.30
    obj('FD Floor lamp shade', lathe([(r, zb), (r, zb + h), (r - 0.003, zb + h), (r - 0.003, zb)], 64, closed=True), M['linen'], R)
    for zz in (zb + 0.002, zb + h - 0.002): obj(f'FD Floor lamp ring{zz:.2f}', torus_bm(r - 0.004, 0.0025, 64, 6), M['brass'], R, loc=(0, 0, zz))
    for k in range(3):
        a = 2*math.pi*k/3 + 0.5
        rod(f'FD Floor lamp spider{k}', (0, 0, zb + h - 0.06), ((r - 0.006)*math.cos(a), (r - 0.006)*math.sin(a), zb + h - 0.004), 0.002, 0.002, M['brass'], R, 6)
    obj('FD Floor lamp holder', cylb(0.018, 0.05, 20, 1.31), M['brass'], R)
    obj('FD Floor lamp bulb', lathe([(0, 1.36), (0.03, 1.38), (0.032, 1.41), (0.014, 1.44), (0, 1.44)], 20), M['bulb'], R)
    # cord down one leg and away across the floor, under the Togo
    a = math.radians(90 + 120*1 + 20)
    tube('FD Floor lamp cord', [(0, 0, 1.12), (0.12*math.cos(a), 0.12*math.sin(a), 0.35), (fr*math.cos(a) + 0.01, fr*math.sin(a), 0.004),
                                (-0.45, 0.10, 0.004), (-0.75, 0.25, 0.004)], 0.003, M['cord'], R, kind='NURBS')

def pet_bed(f, M):
    w = f['w']; R = root('FD Pet bed', f['x'], f['y'], 0)
    Rr, rr = w/2 - 0.095, 0.095
    bm = torus_bm(Rr, rr, 64, 20, 1.0)
    for v in bm.verts:
        n = noise.noise(Vector(v.co)*8.0) * 0.016 + noise.noise(Vector(v.co)*28.0) * 0.006
        c = Vector((v.co.x, v.co.y, 0)); c = c.normalized()*Rr if c.length > 1e-6 else c
        dvec = (Vector(v.co) - c); dl = dvec.length
        v.co = c + dvec*(1 + n/max(dl, 1e-6))
        v.co.z = v.co.z*0.92 + rr*0.92
        if v.co.z < 0.01: v.co.z = 0.01 + (v.co.z - 0.01)*0.15   # flattened underside
    obj('FD Pet bed rim', bm, M['fur'], R)
    prof = [(0, 0.085), (0.06, 0.083), (0.12, 0.076), (0.16, 0.066), (Rr, 0.05), (Rr + 0.02, 0.02), (Rr + 0.02, 0.0), (0, 0.0)]
    bm = lathe(prof, 48)
    for v in bm.verts:
        if v.co.z > 0.03: v.co.z += noise.noise(Vector(v.co)*14.0)*0.008
    obj('FD Pet bed cushion', bm, M['fur2'], R)

def rug(f, M):
    w, d = f['w'], f['d']; R = root('FD Wool rug', f['x'], f['y'], f.get('rot', 0))
    bm = rbox(w, d, 0.013, 0.0, 1, 0.0)
    top = [e for e in bm.edges if all(v.co.z > 0.01 for v in e.verts)]
    bmesh.ops.bevel(bm, geom=top, offset=0.008, offset_type='OFFSET', segments=3, profile=0.5, affect='EDGES', clamp_overlap=True)
    obj('FD Wool rug', bm, M['rug'], R)

# ------------------------------------------------------------------ entry
def apply(ctx):
    global C
    C = util.coll('FurnitureDetail')
    M = mats()
    F = {f.get('label'): f for f in ctx['spec']['furniture']}
    done = []
    def do(label, fn, *a, hide=None):
        f = F.get(label)
        if not f: return
        util.hide(*(hide or [label + '_*']))
        fn(f, M, *a); done.append(label)
    do('Dining table', dining_table)
    for i in range(1, 5): do(f'Dining chair {i}', dining_chair)
    do('Desk 2 (60x24 in)', desk); do('Office chair 2', office_chair)
    do('Desk 1', desk); do('Office chair 1', office_chair)
    do('55in TV', tv)
    do('Plug-in pendant', pendant, ctx, hide=['Plug-in pendant_cord', 'Plug-in pendant_globe'])
    do('Floor lamp', floor_lamp, hide=['Floor lamp_base', 'Floor lamp_pole', 'Floor lamp_shade'])
    do('Pet bed', pet_bed); do('Wool rug 8x5 ft', rug)
    print('furniture layer:', ', '.join(done), flush=True)
