"""Architectural trim: skirting boards, door casings, lever handles, light switches, sprinkler heads, smoke alarm."""
import bpy, bmesh, math
from shapely.geometry import Polygon, Point
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from enhance import util

def _mat(name, col, rough, metal=0.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m

class Mesh:
    """Accumulate many boxes/cylinders into one object (cheap to render, one draw)."""
    def __init__(self, name, m, c): self.bm, self.name, self.m, self.c = bmesh.new(), name, m, c
    def box(self, cx, cy, cz, w, d, h, rot=0.0):   # rot in radians about z; w along local x
        r = bmesh.ops.create_cube(self.bm, size=1)['verts']
        ca, sa = math.cos(rot), math.sin(rot)
        for v in r:
            x, y, z = v.co.x * w, v.co.y * d, v.co.z * h
            v.co = (cx + x*ca - y*sa, cy + x*sa + y*ca, cz + z)
    def cyl(self, cx, cy, cz, r, h, axis=(0, 0, 1), seg=20):
        res = bmesh.ops.create_cone(self.bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=h)['verts']
        from mathutils import Vector
        q = Vector((0, 0, 1)).rotation_difference(Vector(axis))
        for v in res: v.co = q @ v.co + Vector((cx, cy, cz))
    def done(self):
        me = bpy.data.meshes.new(self.name); self.bm.to_mesh(me); self.bm.free()
        o = bpy.data.objects.new(self.name, me); o.data.materials.append(self.m); self.c.objects.link(o); return o

def apply(ctx):
    spec = ctx['spec']; c = util.coll('Arch')
    white = _mat('trim_white', (0.90, 0.90, 0.88), 0.32)
    nickel = _mat('nickel', (0.62, 0.60, 0.57), 0.28, 1.0)
    plate = _mat('switch_plate', (0.93, 0.93, 0.91), 0.25)
    walls = [Polygon(p).buffer(0) for p in spec['walls']]
    for w in spec['windows']:
        walls.append(Polygon(_seg(w['a'], w['b'], w.get('t', 0.21))))
    walls = unary_union(walls)
    boxes = []
    for b in spec['boxes']:
        if b.get('z', 0) > 0.05: continue
        if b.get('shape') == 'cyl': boxes.append(Point(b['x'], b['y']).buffer(b['w']/2)); continue
        hw, hd, r = b['w']/2, b['d']/2, math.radians(b.get('rot', 0))
        boxes.append(Polygon([util.local(b['x'], b['y'], b.get('rot', 0), sx*hw, sy*hd) for sx, sy in ((-1,-1),(1,-1),(1,1),(-1,1))]))
    boxes = unary_union(boxes) if boxes else Polygon()
    floor = unary_union([Polygon(f['poly']).buffer(0) for f in spec['floors'] if f.get('mat') != 'tile'])
    free = floor.difference(walls).difference(boxes)
    # ---- skirting: a 10 cm board along every wall face, not along cabinets or across doorways
    T, HS = 0.014, 0.10
    sk = Mesh('skirting', white, c)
    polys = list(free.geoms) if hasattr(free, 'geoms') else [free]
    for poly in polys:
        if poly.area < 0.3: continue
        poly = orient(poly, 1.0)
        for ring in [poly.exterior] + list(poly.interiors):
            pts = list(ring.coords)
            for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                L = math.hypot(bx-ax, by-ay)
                if L < 0.03: continue
                ux, uy = (bx-ax)/L, (by-ay)/L; nx, ny = -uy, ux      # interior on the left
                mx, my = (ax+bx)/2 + nx*0.04, (ay+by)/2 + ny*0.04
                if boxes.distance(Point(mx, my)) < 0.05: continue
                if walls.distance(Point((ax+bx)/2 - nx*0.02, (ay+by)/2 - ny*0.02)) > 0.01: continue   # edge not on a wall (doorway, floor edge)
                sk.box((ax+bx)/2 + nx*T/2, (ay+by)/2 + ny*T/2, HS/2, L + T, T, HS, math.atan2(uy, ux))
    sk.done()
    # ---- door casings (both faces) and handles
    cas = Mesh('door_casings', white, c); hdl = Mesh('door_handles', nickel, c); sw = Mesh('switches', plate, c)
    for i, d in enumerate(spec['doors']):
        a, b = d['a'], d['b']; L = math.dist(a, b); ux, uy = (b[0]-a[0])/L, (b[1]-a[1])/L; nx, ny = -uy, ux
        head = d.get('head', 2.13); rot = math.atan2(uy, ux); W, D = 0.07, 0.016
        for sg in (1, -1):
            face = _face(walls, a, b, ux, uy, nx*sg, ny*sg)
            if face is None: continue
            off = face + D/2
            for (px, py), e in ((a, -1), (b, 1)):
                cx, cy = px + ux*e*W/2 + nx*sg*off, py + uy*e*W/2 + ny*sg*off
                cas.box(cx, cy, (head + W)/2, W, D, head + W, rot)
            mx, my = (a[0]+b[0])/2 + nx*sg*off, (a[1]+b[1])/2 + ny*sg*off
            cas.box(mx, my, head + W/2, L + 2*W, D, W, rot)
            # light switch on the latch side of the face the door opens into
            if d.get('type', 'swing') == 'swing' and sg == d.get('side', 1) and i not in (8, 9):
                lx, ly = (b if d.get('hinge', 'a') == 'a' else a); e = 1 if d.get('hinge', 'a') == 'a' else -1
                px, py = lx + ux*e*(W + 0.09), ly + uy*e*(W + 0.09)
                if walls.contains(Point(px - nx*sg*0.03, py - ny*sg*0.03)) and walls.contains(Point(px + ux*e*0.05 - nx*sg*0.03, py + uy*e*0.05 - ny*sg*0.03)):
                    sw.box(px + nx*sg*(face + 0.004), py + ny*sg*(face + 0.004), 1.22, 0.075, 0.008, 0.12, rot)
        if d.get('type', 'swing') != 'swing': continue
        # leaf position: shut (walkthrough) or open as build.py placed it
        hinge = a if d.get('hinge', 'a') == 'a' else b
        shut = bpy.data.objects.get(f'door{i}_shut')
        if shut:
            far = b if hinge is a else a; dx, dy = far[0]-hinge[0], far[1]-hinge[1]
        else:
            sd = d.get('side', 1); ang = math.radians(d.get('open', 85)); s = 1 if hinge is a else -1
            dx = (nx*sd)*math.cos(math.pi/2 - ang) + ux*s*math.cos(ang); dy = (ny*sd)*math.cos(math.pi/2 - ang) + uy*s*math.cos(ang)
            k = (L - 0.02) / math.hypot(dx, dy); dx, dy = dx*k, dy*k
        LL = math.hypot(dx, dy); lx, ly = dx/LL, dy/LL; px, py = -ly, lx
        hx, hy = hinge[0] + lx*(LL - 0.07), hinge[1] + ly*(LL - 0.07)
        for sg in (1, -1):
            ox, oy = hx + px*sg*0.0225, hy + py*sg*0.0225
            hdl.cyl(ox + px*sg*0.006, oy + py*sg*0.006, 0.96, 0.026, 0.012, axis=(px*sg, py*sg, 0))
            hdl.cyl(ox + px*sg*0.035, oy + py*sg*0.035, 0.96, 0.009, 0.06, axis=(px*sg, py*sg, 0), seg=12)
            hdl.box(ox + px*sg*0.062 - lx*0.055, oy + py*sg*0.062 - ly*0.055, 0.96, 0.13, 0.018, 0.016, math.atan2(ly, lx))
        # hinges: three knuckles on the hinge edge
        for z in (0.25, 1.05, 2.05):
            hdl.cyl(hinge[0] + lx*0.005, hinge[1] + ly*0.005, z, 0.008, 0.10, seg=10)
    cas.done(); hdl.done(); sw.done()
    # ---- ceiling: pendant sprinkler heads and a smoke alarm
    H = spec.get('ceiling', 2.74); sp = Mesh('sprinklers', nickel, c); sm = Mesh('smoke_alarm', plate, c)
    for x, y in ((5.6, 1.4), (6.4, 3.62), (8.4, 3.4), (10.6, 3.3), (12.8, 3.3), (8.8, 5.6), (11.6, 5.4), (13.6, 4.4)):
        if not floor.contains(Point(x, y)): continue
        sp.cyl(x, y, H - 0.004, 0.032, 0.008); sp.cyl(x, y, H - 0.03, 0.006, 0.05, seg=10); sp.cyl(x, y, H - 0.058, 0.016, 0.004, seg=14)
    sm.cyl(*spec.get('smoke_alarm', (5.62, 2.6)), H - 0.018, 0.065, 0.036, seg=32)
    sp.done(); sm.done()

def _seg(a, b, t):
    ax, ay = a; bx, by = b; dx, dy = bx-ax, by-ay; L = math.hypot(dx, dy); nx, ny = -dy/L*t/2, dx/L*t/2
    return [(ax+nx, ay+ny), (bx+nx, by+ny), (bx-nx, by-ny), (ax-nx, ay-ny)]

def _face(walls, a, b, ux, uy, nx, ny):
    """Distance from the door line to the wall face on side n, measured beside each jamb."""
    best = None
    for (px, py), e in ((a, -1), (b, 1)):
        bx, by = px + ux*e*0.06, py + uy*e*0.06
        if not walls.contains(Point(bx, by)): continue
        for k in range(1, 60):
            dd = k * 0.005
            if not walls.contains(Point(bx + nx*dd, by + ny*dd)):
                best = dd if best is None else max(best, dd); break
    return best
