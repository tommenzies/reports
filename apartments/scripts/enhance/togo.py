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
GAP = 0.012     # keep the noisy cover inside the measured footprint (modules just kiss)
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
            r = r * (1 + var * (0.8 * noise1(x * 2.2 + i * 7.3, seed + i) + 0.2 * noise1(x * 5.1 + i * 2.1, seed + 20 + i)))
        di = np.sqrt((u - cu) ** 2 + (z - cz) ** 2) - r
        if d is None: d = di
        else:
            ki = k * (1 + 0.55 * noise1(x * 2.3 + i * 3.7, seed + 40 + i)) if (x is not None and var) else k
            hw = np.clip(0.5 + 0.5 * (di - d) / (2.5 * ki), 0, 1)   # wider crease band for gathers/shading
            d, c = smin(d, di, ki); cr = np.maximum(cr, 4 * hw * (1 - hw))
    core = poly2(u, z, [(cu, cz) for cu, cz, r in rolls] + list(base))
    d = np.minimum(d, core + 0.01)
    return d, cr

class Togo:
    """One module's field in its local frame. piece in settee/corner/footstool; w,d footprint."""
    def __init__(self, piece, w, d, seed):
        self.piece, self.w, self.d, self.seed = piece, w, d, seed
        self.h = 0.40 if piece == 'footstool' else 0.70
        self.R = 0.10 if piece != 'footstool' else 0.12   # end rounding

    def base(self, p, detail=True):
        x, y, z = p[:, 0], p[:, 1], p[:, 2]
        w, dd, R, sd = self.w, self.d, self.R, self.seed
        if self.piece == 'footstool':
            u, rolls, bse, k, var = y * 0.80 / dd, FS_ROLLS, FS_BASE, 0.025, 0.03
            e = [np.abs(x) - (w / 2 - R - GAP)]; s = x
        elif self.piece == 'settee':
            u, rolls, bse, k, var = y * D0 / dd, ROLLS, ROLL_BASE, 0.02, 0.05
            e = [np.abs(x) - (w / 2 - R - GAP)]; s = x
        else:   # corner: backs on +y and +x, open (end) faces at -y and -x
            kk = 0.12
            uu = 0.5 * (x + y) + 0.5 * np.sqrt((x - y) ** 2 + kk * kk)   # smooth max(x, y), rounds the corners of the L
            s = np.where(x > y, y, x)
            u, rolls, bse, k, var = uu * D0 / dd, ROLLS, ROLL_BASE, 0.02, 0.05
            e = [-y - (dd / 2 - R - GAP), -x - (w / 2 - R - GAP)]
        d2, cr = profile(u, z, rolls, bse, k=k, seed=sd, x=s, var=var if detail else 0)
        emax = np.maximum.reduce(e)
        # toward the ends the cover is pulled taut over the side: pleats soften into one smooth pillowy end
        wend = np.clip((emax + 0.10) / 0.10, 0, 1); wend = wend * wend * (3 - 2 * wend)
        mk = wend > 0
        if mk.any():
            d2s, _ = profile(u[mk], z[mk], rolls, bse, k=0.05, seed=sd)
            d2 = d2.copy(); cr = cr.copy()
            d2[mk] = d2[mk] * (1 - wend[mk]) + d2s * wend[mk]; cr[mk] *= (1 - 0.5 * wend[mk])
        # rounded intersection of the inset profile with the end planes
        wv = [d2 + R] + e
        pos = np.sqrt(sum(np.maximum(a, 0) ** 2 for a in wv))
        neg = np.minimum(np.maximum.reduce(wv), 0)
        self._endw = np.clip((emax + 0.06) / 0.12, 0, 1)
        return pos + neg - R, cr, s

    def field(self, p, detail=True):
        d, cr, s = self.base(p, detail); endw = self._endw
        if detail:
            m = np.abs(d) < 0.03          # surface detail only near the surface
            q = p[m]; sd = self.seed
            dm = d[m]
            # broad puffiness and irregular soft ripples
            dm = dm - 0.006 * fbm(q * 4.0, sd + 3, 2) - 0.0025 * vnoise(q * 11.0, sd + 5)
            # gathers running across the creases: irregular ridges, strong in places, absent in others
            sm = s[m]; x3 = q[:, 0] + q[:, 1]
            g = vnoise(np.stack([sm * 19.0 + 1.5 * q[:, 2], q[:, 2] * 3.0, x3 * 1.5], -1), sd + 9)
            ridge = (1 - np.abs(g)) ** 4
            amp = np.clip(0.5 + 0.7 * vnoise(np.stack([sm * 3.0, q[:, 2] * 3.0, x3], -1), sd + 11), 0, 1)
            dm = dm + 0.006 * cr[m] * ridge * amp
            # cover gathered at the rounded ends: thin folds radiating over the end faces
            ew = endw[m]
            if ew.any():
                ang = np.arctan2(q[:, 2] - 0.30, q[:, 1] - q[:, 0])
                ge = vnoise(np.stack([ang * 5.0, (q[:, 1] - q[:, 0]) * 2.0 + q[:, 2] * 2.0, sm * 2.0], -1), sd + 15)
                dm = dm + 0.0045 * ew * (1 - np.abs(ge)) ** 4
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

def scatter_add(idx, vals, n):
    """Fast np.add.at replacement for (m,3) values."""
    return np.stack([np.bincount(idx, vals[:, k], n) for k in range(vals.shape[1])], -1)

def relax(verts, faces, fn, it=2, lam=0.5):
    """Laplacian smoothing followed by re-projection onto the field (keeps detail, removes stair noise)."""
    n = len(verts)
    a = np.concatenate([faces[:, k] for k in range(4)]); b = np.concatenate([faces[:, (k + 1) % 4] for k in range(4)])
    src = np.concatenate([a, b]); dst = np.concatenate([b, a])
    cnt = np.bincount(src, minlength=n).astype(float)
    for _ in range(it):
        acc = scatter_add(src, verts[dst], n)
        verts = verts + lam * (acc / np.maximum(cnt, 1)[:, None] - verts)
        verts = project(verts, fn, 1)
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
    nt.links.new(mott.outputs['Fac'], ramp.inputs['Fac'])
    at = nt.nodes.new('ShaderNodeAttribute'); at.location = (-500, 450); at.attribute_name = 'crease'
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.location = (-300, 450)
    mr.inputs['To Min'].default_value = 1.0; mr.inputs['To Max'].default_value = 0.72
    nt.links.new(at.outputs['Fac'], mr.inputs['Value'])
    mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.location = (-150, 300)
    mul.inputs['Factor'].default_value = 1.0
    nt.links.new(ramp.outputs['Color'], mul.inputs['A']); nt.links.new(mr.outputs['Result'], mul.inputs['B'])
    nt.links.new(mul.outputs['Result'], b.inputs['Base Color'])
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
    cr = t.base(v)[1]
    a = o.data.attributes.new('crease', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.clip(cr, 0, 1).astype(np.float32))
    o.location = (f['x'], f['y'], 0.0); o.rotation_euler = (0, 0, math.radians(f.get('rot', 0)))
    return o, t

# ------------------------------------------------------------------ world-space field over the modules
class Group:
    def __init__(self, mods):
        self.mods = mods   # list of (f, Togo)
    def to_local(self, f, P):
        c, s = math.cos(math.radians(f.get('rot', 0))), math.sin(math.radians(f.get('rot', 0)))
        dx, dy = P[:, 0] - f['x'], P[:, 1] - f['y']
        return np.stack([dx * c + dy * s, -dx * s + dy * c, P[:, 2]], -1)
    def to_world(self, f, L):
        c, s = math.cos(math.radians(f.get('rot', 0))), math.sin(math.radians(f.get('rot', 0)))
        return np.stack([f['x'] + L[:, 0] * c - L[:, 1] * s, f['y'] + L[:, 0] * s + L[:, 1] * c, L[:, 2]], -1)
    def near(self, P, pad=0.15):
        out = []
        for f, t in self.mods:
            L = self.to_local(f, P)
            if (np.abs(L[:, 0]) < f['w'] / 2 + pad).any() and (np.abs(L[:, 1]) < f['d'] / 2 + pad).any() and (L[:, 2] < t.h + pad).any():
                out.append((f, t))
        return out or self.mods
    def field(self, P, mods=None, detail=True):
        d = np.full(len(P), 9.0)
        for f, t in (mods or self.mods):
            d = np.minimum(d, t.field(self.to_local(f, P), detail))
        return d
    def by_label(self, label):
        return next((f, t) for f, t in self.mods if f.get('label') == label)

# ------------------------------------------------------------------ decor
def simple_mat(name, col, rough=0.8, sheen=0.0, bump=None):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    if sheen: b.inputs['Sheen Weight'].default_value = sheen; b.inputs['Sheen Roughness'].default_value = 0.5
    if bump:
        tc = _node(nt, 'ShaderNodeTexCoord', (-700, -200))
        nz = _node(nt, 'ShaderNodeTexNoise', (-500, -200), Scale=bump[0], Detail=3.0)
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        bp = _node(nt, 'ShaderNodeBump', (-250, -200), Strength=bump[1], Distance=0.001)
        nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m

def linen_mat(name, col):
    """Slubby linen cushion cover: woven bump from two crossed wave textures."""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.88; b.inputs['Sheen Weight'].default_value = 0.35
    tc = _node(nt, 'ShaderNodeTexCoord', (-900, 0))
    w1 = _node(nt, 'ShaderNodeTexWave', (-650, 0), Scale=160.0, Distortion=2.0, Detail=1.0)
    w2 = _node(nt, 'ShaderNodeTexWave', (-650, -250), Scale=160.0, Distortion=2.0, Detail=1.0); w2.bands_direction = 'Y'
    for w in (w1, w2): nt.links.new(tc.outputs['UV'], w.inputs['Vector'])
    ad = nt.nodes.new('ShaderNodeMath'); ad.operation = 'ADD'; ad.location = (-450, -100)
    nt.links.new(w1.outputs['Fac'], ad.inputs[0]); nt.links.new(w2.outputs['Fac'], ad.inputs[1])
    bp = _node(nt, 'ShaderNodeBump', (-250, -150), Strength=0.25, Distance=0.0008)
    nt.links.new(ad.outputs['Value'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    nz = _node(nt, 'ShaderNodeTexNoise', (-650, 300), Scale=14.0, Detail=4.0)
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.location = (-450, 300)
    ramp.color_ramp.elements[0].position = 0.35; ramp.color_ramp.elements[0].color = (*[c * 0.88 for c in col], 1)
    ramp.color_ramp.elements[1].position = 0.65; ramp.color_ramp.elements[1].color = (*col, 1)
    nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    return m

def knit_mat():
    """Chunky knit: columns of V stitches (chevron ridges) from UVs, darkened in the grooves."""
    m = bpy.data.materials.get('togo_knit')
    if m: return m
    m = bpy.data.materials.new('togo_knit'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.95; b.inputs['Sheen Weight'].default_value = 0.5; b.inputs['Sheen Roughness'].default_value = 0.6
    L = nt.links.new
    tc = _node(nt, 'ShaderNodeTexCoord', (-1400, 0))
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); sep.location = (-1200, 0); L(tc.outputs['UV'], sep.inputs[0])
    def M(op, a, bb=None, loc=(0, 0)):
        n = nt.nodes.new('ShaderNodeMath'); n.operation = op; n.location = loc
        if isinstance(a, float): n.inputs[0].default_value = a
        else: L(a, n.inputs[0])
        if bb is not None:
            if isinstance(bb, float): n.inputs[1].default_value = bb
            else: L(bb, n.inputs[1])
        return n.outputs[0]
    cols = M('MULTIPLY', sep.outputs['X'], 19.0, (-1000, 100))     # stitch columns (UV x spans the throw width)
    rows = M('MULTIPLY', sep.outputs['Y'], 26.0, (-1000, -100))    # stitch rows
    cx = M('FRACT', cols, None, (-850, 100))
    off = M('ABSOLUTE', M('SUBTRACT', cx, 0.5, (-700, 100)), None, (-550, 100))
    yy = M('ADD', rows, M('MULTIPLY', off, 1.6, (-400, 150)), (-250, 0))
    ry = M('FRACT', yy, None, (-100, 0))
    ridge = M('SINE', M('MULTIPLY', ry, math.pi, (50, 0)), None, (200, 0))
    colsep = M('SUBTRACT', 1.0, M('POWER', M('MULTIPLY', off, 2.0, (-400, 300)), 6.0, (-250, 300)), (-100, 300))
    h = M('MULTIPLY', ridge, colsep, (350, 100))
    bp = _node(nt, 'ShaderNodeBump', (550, -200), Strength=1.0, Distance=0.01)
    L(h, bp.inputs['Height']); L(bp.outputs['Normal'], b.inputs['Normal'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.location = (550, 200)
    ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (0.40, 0.34, 0.26, 1)
    ramp.color_ramp.elements[1].position = 0.6; ramp.color_ramp.elements[1].color = (0.80, 0.72, 0.60, 1)
    L(h, ramp.inputs['Fac']); L(ramp.outputs['Color'], b.inputs['Base Color'])
    return m

def wood_mat():
    m = bpy.data.materials.get('togo_tray_wood')
    if m: return m
    m = bpy.data.materials.new('togo_tray_wood'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.45
    tc = _node(nt, 'ShaderNodeTexCoord', (-900, 0)); mp = _node(nt, 'ShaderNodeMapping', (-700, 0))
    mp.inputs['Scale'].default_value = (1.0, 14.0, 1.0); nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    wv = _node(nt, 'ShaderNodeTexWave', (-500, 0), Scale=6.0, Distortion=7.0, Detail=3.0); wv.bands_direction = 'Y'
    nt.links.new(mp.outputs['Vector'], wv.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.location = (-300, 0)
    ramp.color_ramp.elements[0].color = (0.16, 0.085, 0.04, 1); ramp.color_ramp.elements[1].color = (0.26, 0.15, 0.075, 1)
    nt.links.new(wv.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    return m

def pillow_geom(W, H, T, n=26, seed=0):
    """Closed throw-pillow mesh in its own frame (x width, y height, z thickness), pinched corners."""
    u = np.linspace(-1, 1, n)
    U, V = np.meshgrid(u, u, indexing='ij')
    f = np.clip(1 - np.abs(U) ** 2.5, 0, 1) ** 0.38 * np.clip(1 - np.abs(V) ** 2.5, 0, 1) ** 0.38
    rng = np.random.default_rng(seed)
    wob = 1 + 0.06 * np.sin(3.0 * U + rng.uniform(0, 6)) * np.sin(2.5 * V + rng.uniform(0, 6))
    # edges bow inward a little where the cover is pulled (classic pillow silhouette)
    bow = 1 - 0.06 * (1 - np.abs(V) ** 2) * np.abs(U) ** 6, 1 - 0.06 * (1 - np.abs(U) ** 2) * np.abs(V) ** 6
    X = U * W / 2 * bow[0]; Y = V * H / 2 * bow[1]
    Zt = T / 2 * f * wob
    top = np.stack([X, Y, Zt], -1).reshape(-1, 3); bot = np.stack([X, Y, -Zt], -1).reshape(-1, 3)
    verts = np.concatenate([top, bot]); uv = np.concatenate([np.stack([(U + 1) / 2, (V + 1) / 2], -1).reshape(-1, 2)] * 2)
    idx = np.arange(n * n).reshape(n, n)
    q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    faces = np.concatenate([q, (q + n * n)[:, ::-1]])
    # weld the rim: bottom rim vertices map onto top rim vertices
    rim = np.zeros((n, n), bool); rim[0, :] = rim[-1, :] = rim[:, 0] = rim[:, -1] = True
    remap = np.arange(2 * n * n); remap[n * n + idx[rim]] = idx[rim]
    faces = remap[faces]
    keep = np.unique(faces); newi = -np.ones(2 * n * n, int); newi[keep] = np.arange(len(keep))
    return verts[keep], newi[faces], uv[keep]

def mesh_uv(name, verts, faces, uv, coll, mat):
    o = make_mesh(name, verts, faces, coll, mat)
    me = o.data; ul = me.uv_layers.new(name='UVMap')
    loops = np.array([v for f in faces for v in f]); ul.data.foreach_set('uv', uv[loops].ravel().astype(np.float32))
    return o

def rot_axis(v, axis, ang):
    axis = axis / np.linalg.norm(axis); c, s = math.cos(ang), math.sin(ang)
    return v * c + np.cross(axis, v) * s + np.outer(v @ axis, axis) * (1 - c)

def place_cushion(G, label, x_local, name, mat, coll, seed, lean=63.0, yaw=0.0, size=(0.45, 0.45, 0.19)):
    """Lean a pillow against the back of a settee: slide it back/down until it sinks ~1.5 cm, then squash
    the overlapping part out onto the Togo surface (soft contact, no intersection)."""
    f, t = G.by_label(label)
    v, fc, uv = pillow_geom(*size, seed=seed)
    a = math.radians(lean)
    ex = np.array([1.0, 0, 0]); ey = np.array([0, math.cos(a), math.sin(a)]); ez = np.cross(ex, ey)
    ex, ey = rot_axis(np.stack([ex, ey]), ez, math.radians(yaw))
    L0 = v[:, :1] * ex + v[:, 1:2] * ey + v[:, 2:3] * ez
    start = np.array([x_local, -0.30, 0.95]); dirv = np.array([0.0, 0.50, -0.866])
    fld = lambda L: t.field(L)
    lo_, hi_ = 0.0, 1.2
    for _ in range(30):
        mid = (lo_ + hi_) / 2
        if fld(L0 + start + dirv * mid).min() > -0.012: lo_ = mid
        else: hi_ = mid
    L = L0 + start + dirv * lo_
    for _ in range(6):
        d = fld(L); m = d < 0.007
        if not m.any(): break
        g = grad(fld, L[m]); g /= np.linalg.norm(g, axis=1, keepdims=True) + 1e-9
        L[m] += (0.007 - d[m])[:, None] * g
    W = G.to_world(f, L)
    return mesh_uv(name, W, fc, uv, coll, mat)

def drape_throw(G, label, xr, yr, name, coll, mat, z0=0.82, h=0.022, thick=0.022, steps=320, seed=0):
    """Tiny position-based cloth sim: a folded throw dropped over a module, colliding with the Togo fields
    and the floor. xr, yr: local rectangle (x across the settee, y front-back) of the starting sheet."""
    f, t = G.by_label(label)
    nx = int(round((xr[1] - xr[0]) / h)) + 1; ny = int(round((yr[1] - yr[0]) / h)) + 1
    xs = np.linspace(*xr, nx); ys = np.linspace(*yr, ny)
    X, Y = np.meshgrid(xs, ys, indexing='ij')
    rng = np.random.default_rng(seed)
    Z = z0 + 0.004 * rng.standard_normal(X.shape) + 0.035 * np.sin(X * 7 + Y * 5 + 1.0) + 0.02 * np.sin(Y * 11 - X * 3)
    P = G.to_world(f, np.stack([X, Y, Z], -1).reshape(-1, 3))
    idx = np.arange(nx * ny).reshape(nx, ny)
    E = []; K = []
    for (a, b, k) in [((slice(None, -1), slice(None)), (slice(1, None), slice(None)), 1.0),
                      ((slice(None), slice(None, -1)), (slice(None), slice(1, None)), 1.0),
                      ((slice(None, -1), slice(None, -1)), (slice(1, None), slice(1, None)), 0.7),
                      ((slice(1, None), slice(None, -1)), (slice(None, -1), slice(1, None)), 0.7),
                      ((slice(None, -2), slice(None)), (slice(2, None), slice(None)), 0.12),
                      ((slice(None), slice(None, -2)), (slice(None), slice(2, None)), 0.12)]:
        e = np.stack([idx[a].ravel(), idx[b].ravel()], -1); E.append(e); K.append(np.full(len(e), k))
    E = np.concatenate(E); K = np.concatenate(K)
    rest = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1) * 0.995
    mods = G.near(P, 0.4)
    fld = lambda Q: G.field(Q, mods)
    fldg = lambda Q: G.field(Q, mods, False)     # cheaper field for collision normals
    prev = P.copy(); dt = 1 / 100.0; gvec = np.array([0, 0, -9.81]) * dt * dt
    off = thick / 2 + 0.003
    cnt = np.bincount(E.ravel(), minlength=len(P)).astype(float); E2 = np.concatenate([E[:, 0], E[:, 1]])
    for step in range(steps):
        vel = (P - prev) * 0.985
        prev = P.copy(); P = P + vel + gvec
        for it in range(6):
            dv = P[E[:, 1]] - P[E[:, 0]]; ln = np.linalg.norm(dv, axis=1) + 1e-9
            corr = (dv * ((ln - rest) / ln * 0.5 * K)[:, None])
            acc = scatter_add(E2, np.concatenate([corr, -corr]), len(P))
            P = P + 1.6 * acc / cnt[:, None]
        d = fld(P); m = d < off
        if m.any():
            g = grad(fldg, P[m]); g /= np.linalg.norm(g, axis=1, keepdims=True) + 1e-9
            P[m] += (off - d[m])[:, None] * g
            prev[m] = P[m] - (P[m] - prev[m]) * 0.02     # friction: contacts stick
        fl = P[:, 2] < thick / 2
        P[fl, 2] = thick / 2; prev[fl] = P[fl] - (P[fl] - prev[fl]) * 0.1
    q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    # light smoothing then a final collision pass
    for _ in range(2):
        E1 = E[K == 1.0]; acc = scatter_add(np.concatenate([E1[:, 0], E1[:, 1]]), np.concatenate([P[E1[:, 1]], P[E1[:, 0]]]), len(P))
        c1 = np.bincount(E[K == 1.0].ravel(), minlength=len(P))[:, None]
        P = 0.5 * P + 0.5 * acc / c1
        d = fld(P); m = d < off
        if m.any():
            g = grad(fld, P[m]); g /= np.linalg.norm(g, axis=1, keepdims=True) + 1e-9; P[m] += (off - d[m])[:, None] * g
        P[:, 2] = np.maximum(P[:, 2], thick / 2)
    uv = np.stack([(X - xr[0]) / (xr[1] - xr[0]), (Y - yr[0]) / (xr[1] - xr[0])], -1).reshape(-1, 2)
    o = mesh_uv(name, P, q, uv, coll, mat)
    so = o.modifiers.new('thick', 'SOLIDIFY'); so.thickness = thick; so.offset = 0.0; so.use_even_offset = False
    sd = o.modifiers.new('smooth', 'SUBSURF'); sd.levels = 1; sd.render_levels = 1
    return o

def surface_top(G, mods, pts_xy, z_hi=0.6):
    """Highest z of the Togo surface above each (x,y) (world), by bisection on the field."""
    lo = np.zeros(len(pts_xy)); hi = np.full(len(pts_xy), z_hi)
    for _ in range(28):
        mid = (lo + hi) / 2
        inside = G.field(np.column_stack([pts_xy, mid]), mods) < 0
        lo = np.where(inside, mid, lo); hi = np.where(inside, hi, mid)
    return lo

def box_obj(name, coll, mat, size, loc, rot, bevel=0.0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2] + size[2] / 2))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    o.location = loc; o.rotation_euler = (0, 0, rot)
    if bevel:
        bv = o.modifiers.new('bv', 'BEVEL'); bv.width = bevel; bv.segments = 2; bv.limit_method = 'ANGLE'
        for p in me.polygons: p.use_smooth = True
        if hasattr(me, "set_sharp_from_angle"): me.set_sharp_from_angle(angle=math.radians(40))
    return o

def cyl_obj(name, coll, mat, r, hgt, loc, verts=32, r_top=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r_top or r, depth=hgt)
    for v in bm.verts: v.co.z += hgt / 2
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    for p in me.polygons: p.use_smooth = len(p.vertices) == 4
    o = bpy.data.objects.new(name, me); coll.objects.link(o); o.location = loc
    return o

def tray_set(G, label, coll):
    """Walnut tray with two books and a candle in an amber jar, resting on the footstool's pleat crowns."""
    f, t = G.by_label(label)
    tw, td, th, wall = 0.44, 0.30, 0.035, 0.012
    ang = math.radians(f.get('rot', 0) + 7.0)
    c, s = math.cos(ang), math.sin(ang)
    cx, cy = G.to_world(f, np.array([[0.02, -0.02, 0]]))[0, :2]
    gx, gy = np.meshgrid(np.linspace(-tw / 2, tw / 2, 12), np.linspace(-td / 2, td / 2, 9))
    pts = np.column_stack([cx + gx.ravel() * c - gy.ravel() * s, cy + gx.ravel() * s + gy.ravel() * c])
    z = surface_top(G, [(f, t)], pts).max() + 0.002
    wood = wood_mat()
    objs = [box_obj('Togo tray base', coll, wood, (tw - 2 * wall, td - 2 * wall, 0.008), (cx, cy, z), ang)]
    for i, (dx, dy, w_, d_) in enumerate([(0, td / 2 - wall / 2, tw, wall), (0, -td / 2 + wall / 2, tw, wall),
                                          (tw / 2 - wall / 2, 0, wall, td - 2 * wall), (-tw / 2 + wall / 2, 0, wall, td - 2 * wall)]):
        objs.append(box_obj(f'Togo tray rim{i}', coll, wood, (w_, d_, th), (cx + dx * c - dy * s, cy + dx * s + dy * c, z), ang, 0.003))
    zb = z + 0.008
    covers = [simple_mat('togo_book_a', (0.62, 0.55, 0.44), 0.7), simple_mat('togo_book_b', (0.10, 0.17, 0.20), 0.6)]
    pages = simple_mat('togo_pages', (0.85, 0.82, 0.74), 0.8)
    for i, (bw, bd, bh, dx, dy, da) in enumerate([(0.235, 0.175, 0.026, -0.065, 0.0, 0.0), (0.205, 0.150, 0.020, -0.070, 0.004, -5.0)]):
        a2 = ang + math.radians(da); c2, s2 = math.cos(a2), math.sin(a2)
        px, py = cx + dx * c - dy * s, cy + dx * s + dy * c
        at = lambda ox: (px + ox * c2, py + ox * s2)
        bd_ = 0.0025   # board thickness; pages inset 3 mm on the three open sides
        objs.append(box_obj(f'Togo book{i} cover lower', coll, covers[i], (bw, bd, bd_), (*at(0), zb), a2))
        objs.append(box_obj(f'Togo book{i} pages', coll, pages, (bw - 0.007, bd - 0.006, bh - 2 * bd_ - 0.0004), (*at(0.0005), zb + bd_ + 0.0002), a2))
        objs.append(box_obj(f'Togo book{i} cover upper', coll, covers[i], (bw, bd, bd_), (*at(0), zb + bh - bd_), a2))
        objs.append(box_obj(f'Togo book{i} spine', coll, covers[i], (0.003, bd, bh - 2 * bd_ - 0.0002), (*at(-bw / 2 + 0.0015), zb + bd_ + 0.0001), a2))
        zb += bh + 0.0005
    jar = bpy.data.materials.get('togo_amber')
    if not jar:
        jar = simple_mat('togo_amber', (0.55, 0.28, 0.08), 0.08)
        bsdf = jar.node_tree.nodes['Principled BSDF']; bsdf.inputs['Transmission Weight'].default_value = 0.85; bsdf.inputs['IOR'].default_value = 1.5
    wax = simple_mat('togo_wax', (0.88, 0.85, 0.78), 0.5)
    jx, jy = cx + 0.13 * c - 0.03 * s, cy + 0.13 * s + 0.03 * c
    objs.append(cyl_obj('Togo candle jar', coll, jar, 0.042, 0.095, (jx, jy, z + 0.008)))
    objs.append(cyl_obj('Togo candle wax', coll, wax, 0.037, 0.07, (jx, jy, z + 0.012)))
    bowl = simple_mat('togo_stone', (0.70, 0.68, 0.64), 0.6)
    objs.append(cyl_obj('Togo matches dish', coll, bowl, 0.035, 0.018, (cx + 0.12 * c + 0.09 * s, cy + 0.12 * s - 0.09 * c, z + 0.008), r_top=0.045))
    return objs

def apply(ctx):
    togos = [f for f in ctx['spec']['furniture'] if f.get('type') == 'togo']
    util.hide(*[f.get('label', 'togo') + '_*' for f in togos])
    c = util.coll('Togo'); mat = velvet_mat()
    mods = []
    for i, f in enumerate(togos):
        o, t = build_module(f, c, mat, seed=11 + 7 * i)
        mods.append((f, t))
    G = Group(mods)
    labels = {f.get('piece', 'settee'): f['label'] for f in togos}
    settees = [f['label'] for f in togos if f.get('piece', 'settee') == 'settee']
    if settees:
        a = settees[0]; b = settees[-1]
        place_cushion(G, a, -0.24, 'Togo cushion rust', linen_mat('togo_cushion_rust', (0.42, 0.16, 0.08)), c, 1, lean=62, yaw=-6)
        place_cushion(G, b, -0.385, 'Togo cushion oat', linen_mat('togo_cushion_oat', (0.46, 0.40, 0.31)), c, 2, lean=64, yaw=5)
        place_cushion(G, b, 0.15, 'Togo cushion sage', linen_mat('togo_cushion_sage', (0.24, 0.29, 0.21)), c, 3, lean=60, yaw=-4, size=(0.50, 0.32, 0.16))
        drape_throw(G, a, (0.08, 0.56), (-0.80, 0.12), 'Togo throw', c, knit_mat(), z0=0.62)
    if 'footstool' in labels:
        tray_set(G, labels['footstool'], c)
