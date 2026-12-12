"""Togo layer: sculpted Ligne Roset Togo-style modules (settees, corner, footstool) in grey microfibre,
replacing build.py's cylinders-and-boxes version, plus rental decor (cushions, knit throw, tray on the footstool).

Each module is a signed distance field in its local frame (x across the width, y depth with the back at +y,
z up): a chain of horizontal pleat rolls smooth-unioned into one body (soft creases), rounded ends, and puckered
wrinkles that run into the creases. The field is meshed with naive surface nets on a ~1 cm grid (all quads,
smooth shaded), so there are no primitive seams. The same fields are used to seat the decor on the surfaces."""
import bpy, bmesh, math
import numpy as np
from mathutils import Vector
from enhance import util

# ------------------------------------------------------------------ noise (vectorised value noise)
def _hash(ix, iy, iz, seed):
    h = (ix.astype(np.int64) * 73856093) ^ (iy.astype(np.int64) * 19349663) ^ (iz.astype(np.int64) * 83492791) ^ (seed * 2654435761)
    h = (h & 0xFFFFFFFF).astype(np.uint64)
    h ^= h >> np.uint64(13); h = (h * np.uint64(0x5bd1e995)) & np.uint64(0xFFFFFFFF); h ^= h >> np.uint64(15)
    return (h & np.uint64(0xFFFF)).astype(np.float64) / 32767.5 - 1.0

def vnoise(p, seed=0):
    """Smooth value noise in [-1,1] at points p (N,3) (unit lattice)."""
    f = np.floor(p); t = p - f; i = f.astype(np.int64)
    t = t * t * t * (t * (t * 6 - 15) + 10)
    out = 0.0
    for dx in (0, 1):
        wx = t[:, 0] if dx else 1 - t[:, 0]
        for dy in (0, 1):
            wy = t[:, 1] if dy else 1 - t[:, 1]
            for dz in (0, 1):
                wz = t[:, 2] if dz else 1 - t[:, 2]
                out = out + wx * wy * wz * _hash(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz, seed)
    return out

def fbm(p, seed=0, octaves=3):
    s, a, tot = 1.0, 1.0, 0.0
    for o in range(octaves):
        s_ = vnoise(p * s, seed + 17 * o); tot = tot + a * s_; s *= 2.03; a *= 0.5
    return tot / 1.75

# ------------------------------------------------------------------ SDF helpers
def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b * (1 - h) + a * h - k * h * (1 - h), 4 * h * (1 - h)

def poly2(u, v, pts):
    """Signed distance to a closed 2D polygon (pts list of (u,v)), negative inside."""
    pts = np.asarray(pts, float); n = len(pts)
    d = (u - pts[0, 0]) ** 2 + (v - pts[0, 1]) ** 2; s = np.ones_like(u)
    for i in range(n):
        a = pts[i - 1]; b = pts[i]; e = b - a
        wu, wv = u - a[0], v - a[1]
        h = np.clip((wu * e[0] + wv * e[1]) / (e @ e), 0, 1)
        bu, bv = wu - e[0] * h, wv - e[1] * h
        d = np.minimum(d, bu * bu + bv * bv)
        c1 = v >= a[1]; c2 = v < b[1]; c3 = e[0] * wv > e[1] * wu
        flip = (c1 & c2 & c3) | (~c1 & ~c2 & ~c3)
        s = np.where(flip, -s, s)
    return s * np.sqrt(d)

# Side profile of a settee / the back of the corner, in (u = depth toward the back, z).
# Rolls (u, z, r) in order around the outline: front roll (2 pleats), seat, back bolster pleats rolling
# up and back, the rounded top, then the sloping rear down to the floor.
D0 = 1.02
ROLLS = [(-0.340, 0.150, 0.160), (-0.300, 0.285, 0.130),          # front roll: lower and upper pleat
         (-0.120, 0.235, 0.135),                                    # seat
         (0.040, 0.330, 0.120), (0.110, 0.470, 0.110), (0.170, 0.590, 0.095), (0.245, 0.610, 0.090),  # back pleats + top
         (0.330, 0.520, 0.110), (0.380, 0.370, 0.125), (0.385, 0.200, 0.125), (0.380, 0.125, 0.125)]  # rear
ROLL_BASE = [(0.33, -0.01), (-0.29, -0.01)]
FS_ROLLS = [(-0.230, 0.190, 0.170), (0.0, 0.215, 0.175), (0.230, 0.190, 0.170)]
FS_BASE = [(0.25, -0.01), (-0.25, -0.01)]

def noise1(x, seed=0):
    """Smooth 1D value noise in [-1,1]."""
    f = np.floor(x); t = x - f; i = f.astype(np.int64); z = np.zeros_like(i)
    t = t * t * t * (t * (t * 6 - 15) + 10)
    return (1 - t) * _hash(i, z, z, seed) + t * _hash(i + 1, z, z, seed)

def profile(u, z, rolls, base, k=0.02, seed=0, x=None, var=0.0):
    """2D profile field (d, crease weight). x (same shape) varies the roll radii along the width."""
    d = None; cr = np.zeros_like(u)
    for i, (cu, cz, r) in enumerate(rolls):
        if x is not None and var:
            r = r * (1 + var * (0.7 * noise1(x * 2.2 + i * 7.3, seed + i) + 0.3 * noise1(x * 6.1 + i * 2.1, seed + 20 + i)))
        di = np.sqrt((u - cu) ** 2 + (z - cz) ** 2) - r
        if d is None: d = di
        else:
            ki = k * (1 + 0.55 * noise1(x * 2.3 + i * 3.7, seed + 40 + i)) if (x is not None and var) else k
            d, c = smin(d, di, ki); cr = np.maximum(cr, c)
    core = poly2(u, z, [(cu, cz) for cu, cz, r in rolls] + list(base))
    d = np.minimum(d, core + 0.01)
    return d, cr

class Togo:
    """One module's field in its local frame. piece in settee/corner/footstool; w,d footprint."""
    def __init__(self, piece, w, d, seed):
        self.piece, self.w, self.d, self.seed = piece, w, d, seed
        self.h = 0.40 if piece == 'footstool' else 0.70
        self.R = 0.09 if piece != 'footstool' else 0.12   # end rounding

    def base(self, p, detail=True):
        x, y, z = p[:, 0], p[:, 1], p[:, 2]
        w, dd, R, sd = self.w, self.d, self.R, self.seed
        if self.piece == 'footstool':
            d2, cr = profile(y * 0.80 / dd, z, FS_ROLLS, FS_BASE, k=0.025, seed=sd, x=x, var=0.03 if detail else 0)
            e = [np.abs(x) - (w / 2 - R)]; s = x
        elif self.piece == 'settee':
            d2, cr = profile(y * D0 / dd, z, ROLLS, ROLL_BASE, seed=sd, x=x, var=0.06 if detail else 0)
            e = [np.abs(x) - (w / 2 - R)]; s = x
        else:   # corner: backs on +y and +x, open (end) faces at -y and -x
            k = 0.12
            u = 0.5 * (x + y) + 0.5 * np.sqrt((x - y) ** 2 + k * k)   # smooth max(x, y), rounds the corners of the L
            s = np.where(x > y, y, x)
            d2, cr = profile(u * D0 / dd, z, ROLLS, ROLL_BASE, seed=sd, x=s, var=0.06 if detail else 0)
            e = [-y - (dd / 2 - R), -x - (w / 2 - R)]
        # rounded intersection of the inset profile with the end planes
        wv = [d2 + R] + e
        pos = np.sqrt(sum(np.maximum(a, 0) ** 2 for a in wv))
        neg = np.minimum(np.maximum.reduce(wv), 0)
        return pos + neg - R, cr, s

    def field(self, p, detail=True):
        d, cr, s = self.base(p, detail)
        if detail:
            m = np.abs(d) < 0.03          # surface detail only near the surface
            q = p[m]; sd = self.seed
            dm = d[m]
            # broad puffiness and irregular soft ripples
            dm = dm - 0.006 * fbm(q * 4.0, sd + 3, 2) - 0.0025 * vnoise(q * 11.0, sd + 5)
            # gathers running across the creases: irregular ridges, strong in places, absent in others
            sm = s[m]; x3 = q[:, 0] + q[:, 1]
            g = vnoise(np.stack([sm * 16.0, q[:, 2] * 5.0, x3 * 2.5], -1), sd + 9)
            ridge = (1 - np.abs(g)) ** 3
            amp = np.clip(0.55 + 0.6 * vnoise(np.stack([sm * 3.0, q[:, 2] * 3.0, x3], -1), sd + 11), 0, 1)
            dm = dm + 0.009 * cr[m] * ridge * amp
            # long soft folds on the big rolls
            dm = dm - 0.0025 * vnoise(np.stack([sm * 6.0 + q[:, 2] * 4.0, q[:, 2] * 3.0, x3 * 1.5], -1), sd + 13)
            # near the floor the cover is gathered: slightly fuller toward the base
            dm = dm - 0.006 * np.clip(1 - q[:, 2] / 0.12, 0, 1)
            d = d.copy(); d[m] = dm
        return np.maximum(d, -p[:, 2])

# ------------------------------------------------------------------ surface nets mesher
def surface_nets(fn, lo, hi, h):
    nx, ny, nz = (np.ceil((np.array(hi) - lo) / h).astype(int) + 1)
    xs = lo[0] + h * np.arange(nx); ys = lo[1] + h * np.arange(ny); zs = lo[2] + h * np.arange(nz)
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing='ij')
    F = fn(np.stack([X.ravel(), Y.ravel(), Z.ravel()], -1)).reshape(X.shape)
    inside = F < 0
    # cells: vertex at mean of edge crossings
    corners = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    cs = [F[i:nx - 1 + i, j:ny - 1 + j, k:nz - 1 + k] for i, j, k in corners]
    ins = np.stack([c < 0 for c in cs], -1)
    cnt = ins.sum(-1); active = (cnt > 0) & (cnt < 8)
    idx = -np.ones((nx - 1, ny - 1, nz - 1), np.int64)
    ai = np.argwhere(active); idx[active] = np.arange(len(ai))
    acc = np.zeros((len(ai), 3)); num = np.zeros(len(ai))
    edges = [(a, b) for a in range(8) for b in range(a + 1, 8) if sum(abs(corners[a][t] - corners[b][t]) for t in range(3)) == 1]
    for a, b in edges:
        fa = cs[a][active]; fb = cs[b][active]
        m = (fa < 0) != (fb < 0)
        t = fa / np.where(m, fa - fb, 1.0)
        pa = np.array(corners[a], float); pb = np.array(corners[b], float)
        pt = pa[None] + t[:, None] * (pb - pa)[None]
        acc[m] += pt[m]; num[m] += 1
    verts = (ai + acc / num[:, None]) * h + np.array(lo)
    faces = []
    for ax in range(3):
        # grid edges along axis ax between point (i,j,k) and its +ax neighbour
        sl0 = [slice(None)] * 3; sl1 = [slice(None)] * 3
        sl0[ax] = slice(0, -1); sl1[ax] = slice(1, None)
        a = inside[tuple(sl0)]; b = inside[tuple(sl1)]
        cross = a != b
        o1, o2 = [t for t in range(3) if t != ax]
        # need the 4 cells around the edge: offsets (0/-1) in o1 and o2
        e = np.argwhere(cross)
        ok = (e[:, o1] > 0) & (e[:, o2] > 0) & (e[:, o1] < [nx, ny, nz][o1] - 1) & (e[:, o2] < [nx, ny, nz][o2] - 1)
        e = e[ok]; flip = a[tuple(e.T)]
        def cell(d1, d2):
            c = e.copy(); c[:, o1] -= d1; c[:, o2] -= d2
            return idx[c[:, 0], c[:, 1], c[:, 2]]
        q = np.stack([cell(1, 1), cell(0, 1), cell(0, 0), cell(1, 0)], -1)
        if ax == 1: flip = ~flip
        q[flip] = q[flip][:, ::-1]
        faces.append(q[(q >= 0).all(1)])
    return verts, np.concatenate(faces)

def relax(verts, faces, fn, it=2, lam=0.5):
    """Laplacian smoothing followed by re-projection onto the field (keeps detail, removes stair noise)."""
    n = len(verts)
    for _ in range(it):
        acc = np.zeros_like(verts); cnt = np.zeros(n)
        for k in range(4):
            a = faces[:, k]; b = faces[:, (k + 1) % 4]
            np.add.at(acc, a, verts[b]); np.add.at(cnt, a, 1)
            np.add.at(acc, b, verts[a]); np.add.at(cnt, b, 1)
        verts = verts + lam * (acc / np.maximum(cnt, 1)[:, None] - verts)
        verts = project(verts, fn)
    return verts

def grad(fn, p, e=1e-3):
    g = np.zeros_like(p)
    for i in range(3):
        o = np.zeros(3); o[i] = e
        g[:, i] = (fn(p + o) - fn(p - o)) / (2 * e)
    return g

def project(p, fn, steps=2):
    for _ in range(steps):
        d = fn(p); g = grad(fn, p); gn = np.linalg.norm(g, axis=1, keepdims=True) + 1e-9
        p = p - (d[:, None] * g / gn ** 2)
    return p

# ------------------------------------------------------------------ Blender helpers
def make_mesh(name, verts, faces, coll, mat, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts.tolist(), [], faces.tolist())
    me.validate(clean_customdata=False)
    if smooth: me.shade_smooth()
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    return o

def _node(nt, kind, loc, **inputs):
    n = nt.nodes.new(kind); n.location = loc
    for k, v in inputs.items(): n.inputs[k].default_value = v
    return n

def velvet_mat():
    """Mid-grey matte microfibre: soft sheen at grazing angles, faint mottling, fine noise bump."""
    m = bpy.data.materials.get('togo_velvet')
    if m: return m
    m = bpy.data.materials.new('togo_velvet'); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.9
    b.inputs['Specular IOR Level'].default_value = 0.15
    b.inputs['Sheen Weight'].default_value = 0.6
    b.inputs['Sheen Roughness'].default_value = 0.35
    b.inputs['Sheen Tint'].default_value = (0.75, 0.75, 0.74, 1)
    tc = _node(nt, 'ShaderNodeTexCoord', (-900, 0))
    mott = _node(nt, 'ShaderNodeTexNoise', (-700, 250), Scale=9.0, Detail=3.0, Roughness=0.55)
    nt.links.new(tc.outputs['Object'], mott.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.location = (-500, 250)
    ramp.color_ramp.elements[0].position = 0.3; ramp.color_ramp.elements[0].color = (0.135, 0.135, 0.132, 1)
    ramp.color_ramp.elements[1].position = 0.7; ramp.color_ramp.elements[1].color = (0.165, 0.165, 0.161, 1)
    nt.links.new(mott.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    fine = _node(nt, 'ShaderNodeTexNoise', (-700, -150), Scale=380.0, Detail=2.0, Roughness=0.6)
    nt.links.new(tc.outputs['Object'], fine.inputs['Vector'])
    crush = _node(nt, 'ShaderNodeTexNoise', (-700, -400), Scale=28.0, Detail=4.0, Roughness=0.6)
    nt.links.new(tc.outputs['Object'], crush.inputs['Vector'])
    b1 = _node(nt, 'ShaderNodeBump', (-400, -150), Strength=0.12, Distance=0.0006)
    b2 = _node(nt, 'ShaderNodeBump', (-200, -300), Strength=0.08, Distance=0.002)
    nt.links.new(fine.outputs['Fac'], b1.inputs['Height']); nt.links.new(crush.outputs['Fac'], b2.inputs['Height'])
    nt.links.new(b1.outputs['Normal'], b2.inputs['Normal']); nt.links.new(b2.outputs['Normal'], b.inputs['Normal'])
    return m

def build_module(f, coll, mat, seed, h=0.01):
    piece = f.get('piece', 'settee'); w, d = f['w'], f['d']
    t = Togo(piece, w, d, seed)
    fn = lambda p: t.field(p)
    lo = (-w / 2 - 0.03, -d / 2 - 0.03, -0.015); hi = (w / 2 + 0.03, d / 2 + 0.03, t.h + 0.05)
    v, fc = surface_nets(fn, lo, hi, h)
    v = project(v, fn, 1); v = relax(v, fc, fn, it=2)
    v[:, 2] = np.maximum(v[:, 2], 0.0)
    o = make_mesh('Sculpted ' + f.get('label', 'Togo'), v, fc, coll, mat)
    o.location = (f['x'], f['y'], 0.0); o.rotation_euler = (0, 0, math.radians(f.get('rot', 0)))
    return o, t

def apply(ctx):
    togos = [f for f in ctx['spec']['furniture'] if f.get('type') == 'togo']
    util.hide(*[f.get('label', 'togo') + '_*' for f in togos])
    # build.py's rolls are named '{label}_s0' etc. too: hide all '{label}_' objects
    c = util.coll('Togo'); mat = velvet_mat()
    mods = []
    for i, f in enumerate(togos):
        o, t = build_module(f, c, mat, seed=11 + 7 * i)
        mods.append((f, t, o))
    return mods
