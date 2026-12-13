"""Exterior layer for Verde #1505 (15th floor, about 45 m up, Mission Rock, Mission Bay SF).

What the panoramas show (LIVING_ROOM, LIVING_ROOM_WINDOW_1..3, BEDROOM_WINDOW_1/2):
  * the plan-"north" windows (living x 8.9-11.6 and both bedrooms, y 7.96; LIVING_ROOM_WINDOW_3,
    BEDROOM_WINDOW_1/2) actually face true east-north-east (bearing ~75): Terry A. Francois Blvd
    right below, Pier 48 straight ahead (white arched headhouses, a grey-roofed north shed and a
    white barrel-roofed south shed running 250 m out), Pier 50 with its sheds and a big grey
    RO-RO ship on the right, a marina behind a breakwater on the left, open Bay, container ships at
    anchor, Oakland low on the horizon with its port cranes, the East Bay hills, and Yerba Buena
    Island with the Bay Bridge's eastern span at the far left (the western span lies further left);
  * the plan-"east" windows (x 12.1, LIVING_ROOM_WINDOW_2) and the angled window
    (LIVING_ROOM_WINDOW_1) face true south-south-east (bearing ~165): the big surface car park
    filling the foreground, Terry Francois and the Pier 50 sheds on the left with the Bay and the
    piers further down the shore, Pier 70's cranes far off, Mission Bay mid-rises (a white block
    with an orange top, a grey office, glass towers) beyond the car park, Potrero Hill on the right.

So the plan's +y is true ~75 degrees and its +x true ~165 degrees (the building grid follows the
shoreline), not plain north/east.  Everything is built in that site-grid frame under the empty
'ext_root' (X = out of the plan-north windows, Y = plan -x, z = 0 at the street, origin at the
corner of the living room, root rotated +90 degrees in plan).  Far things (Bay Bridge, Oakland,
hills) are placed from real bearings and distances, brought in to 880-935 m (cameras clip at
1000 m) and scaled so their angular size from the 46.6 m eye is kept.  Materials, the mesh
builder, haze and many helpers come from the 402 and #1208 layers (enhance/exterior.py and
exterior_v1208.py, same neighbourhood seen from the other side of the building).

Animated over ctx['frames'] at ctx['fps'], keyframes only: traffic on Terry Francois and the
streets round the car park, a car pulling into a stall and one hunting for a space, the airport
shuttle leaving the lot, walkers and cyclists, a ferry, a tug, a launch and sailboats with wakes,
one ship under way on the horizon, gulls, drifting clouds and rippling water.  Hides the spec's
'ground'; nothing else original is touched."""
import bpy, math, random
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
from shapely.geometry import Polygon, Point
from enhance import util
from enhance import exterior as E
from enhance import exterior_v1208 as V
from enhance.exterior import MB, plain, foliage, linearize, ico, cylv, NEAR_D

EYE = 46.6          # eye height above the street (floor 45 m up)
WZ = -1.8           # water level
GB = 75.0           # true bearing of grid +X (out of the plan-north windows)
MID_D = 5000.0      # haze distance for the Mission Bay blocks
LAT0, LON0 = 37.7738, -122.3876    # the unit, roughly
TF = (58.0, 74.0)   # Terry Francois Blvd, grid X
SHORE_S = [(80, 78), (80, -330), (110, -420), (140, -650), (190, -1000)]
CP = dict(x0=-56.0, x1=150.0, y0=14.0, mod=18.0, n=11, aisle_x=(60.0, 67.0))   # main car park, #1208 convention
CP2 = dict(x0=0.0, x1=22.0, y0=2.0, mod=18.0, n=2, aisle_x=(99.0, 100.0))       # small lot under the windows
BODY = V.BODY


# ---------------------------------------------------------------- geometry helpers
def ll(lat, lon):
    """Latitude/longitude to grid metres."""
    n = (lat - LAT0) * 111000.0; e = (lon - LON0) * 87800.0; a = math.radians(GB)
    return e * math.sin(a) + n * math.cos(a), -e * math.cos(a) + n * math.sin(a)

def bear(b, d):
    """Grid point at true bearing b (degrees), distance d."""
    a = math.radians(GB - b); return d * math.cos(a), d * math.sin(a)

def bring(x, y, h, R):
    """Real point (grid x, y, height h above the street) brought in to radius R, keeping its angle."""
    D = math.hypot(x, y)
    if D <= R: return x, y, h, 1.0
    s = R / D; return x * s, y * s, EYE + (h - EYE) * s, s

def fill(mb, pts, z, mi=0):
    """Concave polygon as triangles."""
    tris = tessellate_polygon([[Vector((x, y, 0)) for x, y in pts]])
    b = len(mb.v); mb.v += [(x, y, z) for x, y in pts]
    for t in tris: mb.face([b + t[0], b + t[1], b + t[2]], mi)

def clip(pts, r=936.0):
    p = Polygon(pts).intersection(Point(0, 0).buffer(r, 48))
    return [list(g.exterior.coords)[:-1] for g in (p.geoms if hasattr(p, 'geoms') else [p])]

def rect(mb, x0, y0, x1, y1, z, mi=0):
    mb.quad([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], mi)

def shore_x(y):
    for (xa, ya), (xb, yb) in zip(SHORE_S, SHORE_S[1:]):
        if yb <= y <= ya: return xa + (xb - xa) * (y - ya) / (yb - ya)
    return 80.0 if y > 78 else 190.0

def frame(name, loc, rot):
    """Empty under ext_root giving a sub-frame (for the car parks, which use #1208's conventions)."""
    o = bpy.data.objects.new(name, None); E.COL.objects.link(o); o.parent = E.ROOT
    o.location = (*loc, 0); o.rotation_euler = (0, 0, math.radians(rot)); return o

def reparent(o, f):
    o.parent = f; return o


# ---------------------------------------------------------------- ground, water, streets
def water_mat(fps, nf):
    """#1208's Bay water (exterior_v1208.water_mat) a little greener and less mirror-like, so the
    clear sky does not turn the slips cyan: ripples evolve and drift with a west wind, wind patches."""
    G = E.G; m = bpy.data.materials.new('ext_bay_v1505'); g = G(m)
    tc = g.n('ShaderNodeTexCoord')
    mp = g.n('ShaderNodeMapping', {'Vector': tc.outputs['Object']}); mp.inputs['Scale'].default_value = (0.8, 0.8, 1.0)
    n1 = g.n('ShaderNodeTexNoise', {'Vector': mp.outputs[0], 'Scale': 0.55, 'Detail': 4.0, 'Roughness': 0.55}, noise_dimensions='4D')
    n2 = g.n('ShaderNodeTexNoise', {'Vector': mp.outputs[0], 'Scale': 2.2, 'Detail': 2.0}, noise_dimensions='4D')
    hgt = g.m('ADD', n1.outputs['Fac'], g.m('MULTIPLY', n2.outputs['Fac'], 0.35))
    patch = g.n('ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': 0.006, 'Detail': 2.0}, noise_dimensions='4D')
    pf = g.n('ShaderNodeMapRange', {'Value': patch.outputs['Fac'], 'From Min': 0.42, 'From Max': 0.62, 'To Min': 0.0, 'To Max': 1.0})
    bump = g.n('ShaderNodeBump', {'Height': hgt, 'Strength': g.fmix(pf.outputs[0], 0.3, 0.5), 'Distance': 0.4})
    rough = g.fmix(pf.outputs[0], 0.11, 0.2)
    col = g.mix(pf.outputs[0], (0.012, 0.045, 0.05), (0.018, 0.055, 0.058))
    b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': rough, 'IOR': 1.33, 'Normal': bump.outputs[0]})
    E.finish(g, b.outputs[0], 6000.0, hmax=0.3)
    T = nf / fps
    for n, rate in ((n1, 0.3), (n2, 0.8), (patch, 0.03)):
        w = n.inputs['W']; w.default_value = 0.0; w.keyframe_insert('default_value', frame=1)
        w.default_value = rate * T; w.keyframe_insert('default_value', frame=nf)
    loc = mp.inputs['Location']; wx, wy = math.cos(math.radians(GB - 90)), math.sin(math.radians(GB - 90))
    loc.default_value = (0, 0, 0); loc.keyframe_insert('default_value', frame=1)
    loc.default_value = (-0.4 * T * wx, -0.4 * T * wy, 0); loc.keyframe_insert('default_value', frame=nf)
    linearize(m.node_tree)
    return m

def ground(fps, nf):
    mb = MB(); n = 120
    mb.quad([(945 * math.cos(2 * math.pi * i / n), 945 * math.sin(2 * math.pi * i / n), WZ) for i in range(n)])
    mb.build('ext_water', [water_mat(fps, nf)])
    V.EYE = EYE
    mb = MB(); n = 96
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        mb.quad([(938 * math.cos(a0), 938 * math.sin(a0), WZ - 0.5), (938 * math.cos(a1), 938 * math.sin(a1), WZ - 0.5),
                 (938 * math.cos(a1), 938 * math.sin(a1), EYE + 0.3), (938 * math.cos(a0), 938 * math.sin(a0), EYE + 0.3)])
    o = mb.build('ext_horizon', [V.horizon_mat()]); o.visible_shadow = False; o.visible_diffuse = False; o.visible_glossy = False
    land = plain('land_v1505', (0.075, 0.074, 0.068), 0.9, noise=0.3, nscale=0.03, D=MID_D)
    mb = MB()
    south = [(-1000, -1000), (200, -1000)] + list(reversed(SHORE_S)) + [(130, 78), (130, 140), (-1000, 140)]
    north = [(-1000, 300), (250, 300), (250, 1000), (-1000, 1000)]
    for pts in clip(south) + clip(north): fill(mb, pts, 0.0)
    mb.build('ext_land', [land], loc=(0, 0, -0.03))
    # seawalls along the waterfront, the park and the channel
    sea = plain('seawall', (0.15, 0.145, 0.13), 0.9, noise=0.3, nscale=0.6)
    mb = MB()
    edges = list(zip(SHORE_S[::-1], SHORE_S[::-1][1:])) + [((80, 78), (130, 78)), ((130, 78), (130, 140)), ((130, 140), (-930, 140)),
                                                           ((250, 300), (-930, 300)), ((250, 300), (250, 900))]
    for (xa, ya), (xb, yb) in edges:
        mb.quad([(xa, ya, 0.0), (xb, yb, 0.0), (xb, yb, WZ - 0.6), (xa, ya, WZ - 0.6)])
    mb.build('ext_seawall', [sea])

def streets():
    asph = plain('asphalt', (0.035, 0.035, 0.038), 0.9, noise=0.25, nscale=0.5)
    walk = plain('sidewalk', (0.13, 0.125, 0.115), 0.85, noise=0.15, nscale=0.3)
    apron = plain('apron_v1505', (0.19, 0.185, 0.17), 0.85, noise=0.2, nscale=0.15)
    lawn = plain('lawn', (0.03, 0.05, 0.018), 1.0, noise=0.35, nscale=0.15)
    lane = plain('lanepaint', (0.4, 0.4, 0.38), 0.7)
    red = plain('barrier', (0.35, 0.1, 0.03), 0.7)
    mb = MB()
    R = [(TF[0], -940, TF[1], 140, 0),                    # Terry Francois Blvd
         (TF[0] - 2.5, -940, TF[0], 140, 1), (TF[1], -330, 80, 78, 2),   # sidewalk, apron along the water
         (-600, 22, TF[0] - 2.5, 34, 0), (-600, 19.5, TF[0] - 2.5, 22, 1), (-600, 34, TF[0] - 2.5, 37, 1),   # street north of the building
         (-600, 37, -20, 41, 3), (8, 37, TF[0] - 2.5, 41, 3),
         (-800, -240, TF[0] - 2.5, -228, 0), (-800, -228, TF[0] - 2.5, -225.5, 1), (-800, -243, TF[0] - 2.5, -240, 1),   # south of the car park
         (-176, -900, -162, 19.5, 0), (-179, -900, -176, 19.5, 1), (-162, -225.5, -159, 19.5, 1),     # west of the car park
         (8, 14, 56, 20, 0),                                # exit lane of the small lot
         (2, -14, 8, 19.5, 1), (-156, -14, 2, -10, 1),     # walk along the building
         (80, 78, 130, 92, 2), (82, 92, 130, 138, 3), (80, 92, 82, 140, 1)]   # China Basin Park
    for x0, y0, x1, y1, mi in R:
        rect(mb, x0, y0, x1, y1, 0.01 if mi == 0 else 0.02, mi)
    for y in range(-930, 140, 9): rect(mb, 65.9, y, 66.1, y + 4, 0.015, 4)          # centre line, Terry Francois
    for y in range(-930, 140, 6):
        rect(mb, 61.7, y, 61.85, y + 2.5, 0.015, 4); rect(mb, 70.15, y, 70.3, y + 2.5, 0.015, 4)
    for x in range(-590, 50, 9): rect(mb, x, 27.9, x + 4, 28.1, 0.015, 4); rect(mb, x, -234.1, x + 4, -233.9, 0.015, 4)
    for y in range(-890, 10, 9): rect(mb, -169.1, y, -168.9, y + 4, 0.015, 4)
    for k in range(10):                                  # crosswalks at the north street and the Pier 48 gate
        rect(mb, TF[0] + 0.5, 22.5 + k * 1.2, TF[1] - 0.5, 23.1 + k * 1.2, 0.016, 4)
        rect(mb, 44 + k * 1.2, 21.5, 44.6 + k * 1.2, 34.5, 0.016, 4)
        rect(mb, TF[0] + 0.5, -2 + k * 1.2, TF[1] - 0.5, -1.4 + k * 1.2, 0.016, 4)
    mb.build('ext_streets', [asph, walk, apron, lawn, lane])
    # orange water-filled barriers along the Pier 50 apron (seen in the panoramas)
    mb = MB()
    for y in range(-48, -110, -2): mb.box(TF[1] + 1.5, y - 0.95, 0, TF[1] + 2.0, y, 0.8)
    for x in range(76, 120, 2): mb.box(x, 14.5, 0, x + 1.9, 15.0, 0.8)
    mb.build('ext_barriers', [red])

def lot(name, fr, cp, seed, fill_fn, reserved=(), z=0.012):
    """A car park in a sub-frame using #1208's conventions (rows along local x, modules along y):
    painted surface plus parked cars (copied from exterior_v1208.parked_cars)."""
    V.CP = cp
    mb = MB(); rect(mb, cp['x0'], cp['y0'] - 2, cp['x1'], cp['y0'] + cp['mod'] * cp['n'] + 2, z)
    reparent(mb.build(name, [V.carpark_mat()]), fr)
    rnd = random.Random(seed)
    cols = [(0.55, 0.55, 0.54), (0.03, 0.03, 0.035), (0.28, 0.29, 0.30), (0.42, 0.04, 0.03), (0.62, 0.62, 0.6),
            (0.05, 0.09, 0.2), (0.16, 0.16, 0.17), (0.66, 0.66, 0.64), (0.6, 0.6, 0.6), (0.4, 0.41, 0.42)]
    bodies = [plain(f'pcar{i}', c, 0.3, spec=0.7) for i, c in enumerate(cols)]
    glassm = plain('carglass', (0.01, 0.012, 0.015), 0.1, spec=0.9); tyre = plain('tyre', (0.015, 0.015, 0.015), 0.8)
    mb = MB(); NB = len(bodies); ax0, ax1 = cp['aisle_x']
    for k in range(cp['n']):
        for row, (ya, yb) in enumerate(((0, 5.5), (12.5, 18))):
            y0 = cp['y0'] + cp['mod'] * k + ya
            for i in range(int((cp['x1'] - cp['x0']) / 2.7)):
                x = cp['x0'] + 2.7 * (i + 0.5)
                if ax0 - 1 < x < ax1 + 1 or x > cp['x1'] - 1.5 or (k, row, i) in reserved: continue
                if rnd.random() > fill_fn(x, k): continue
                kind = rnd.choices(['car', 'suv', 'van', 'pickup'], [0.55, 0.32, 0.06, 0.07])[0]
                nose_in = rnd.random() < 0.8
                hd = (90 if row == 0 else -90) if nose_in else (-90 if row == 0 else 90)
                V.car_into(mb, x + rnd.uniform(-0.15, 0.15), y0 + 2.75 + rnd.uniform(-0.25, 0.25), hd + rnd.uniform(-3, 3), kind,
                           rnd.choices(range(NB), [3, 3, 3, 0.4, 3, 1, 2, 2, 2, 3])[0], NB, NB + 1, wheels=False)
    reparent(mb.build(name + '_cars', bodies + [glassm, tyre]), fr)

def car_parks():
    # main lot south of the building: local x = grid -X, local y = grid -Y
    f1 = frame('ext_cp_frame', (0, 0), 180)
    lot('ext_carpark', f1, CP, 12, lambda x, k: 0.9 - 0.35 * (x - CP['x0']) / (CP['x1'] - CP['x0']) - 0.035 * k,
        reserved={(4, 0, 30), (4, 0, 31)})
    # small lot under the plan-north windows, rows running along grid Y
    f2 = frame('ext_cp2_frame', (56, -14), 90)
    lot('ext_carpark2', f2, CP2, 5, lambda x, k: 0.3, z=0.016)
    V.CP = CP
    # pay booth, shuttle and a box truck by the exit, lot fence, light poles
    mb = MB()
    mb.box(40, 10.4, 0, 43.5, 13.6, 2.9, 0); mb.box(39.6, 10.0, 2.9, 43.9, 14.0, 3.1, 1)
    mb.box(47, 10.6, 0, 50.5, 13.4, 2.6, 2); mb.box(46.8, 10.4, 2.6, 50.7, 13.6, 2.75, 1)
    o = mb.build('ext_booths', [plain('booth_navy', (0.02, 0.04, 0.10), 0.5), plain('booth_roof', (0.4, 0.4, 0.38), 0.6),
                                plain('booth_white', (0.5, 0.5, 0.48), 0.6)])
    gl = plain('carglass', (0.01, 0.012, 0.015), 0.1, spec=0.9); ty = plain('tyre', (0.015, 0.015, 0.015), 0.8)
    mb = MB(); V.car_into(mb, 18, 11.5, 180, 'truck', 0, 1, 2)
    mb.build('ext_lot_truck', [plain('truck_white', (0.6, 0.6, 0.58), 0.4), gl, ty])
    pole = plain('pole_v1208', (0.25, 0.25, 0.24), 0.5, metal=0.4); head = plain('lamphead', (0.5, 0.5, 0.48), 0.4)
    fence = plain('fence_v1505', (0.05, 0.05, 0.05), 0.6)
    mb = MB(); hm = MB()
    for k in range(1, CP['n']):
        y = -(CP['y0'] + CP['mod'] * k)
        for x in range(-140, 50, 34):
            cylv(mb, x, y, 0, 9.0, 0.12, 6, 0, r1=0.08); hm.box(x - 0.9, y - 0.2, 9.0, x + 0.9, y + 0.2, 9.25)
    for y in range(-930, 140, 30):
        for x in (TF[0] - 1.2, TF[1] + 1.2):
            cylv(mb, x, y, 0, 8.5, 0.1, 6, 0, r1=0.07); hm.box(x - 0.3, y - 0.2, 8.5, x + 0.3, y + 0.2, 8.7)
    for x in range(-560, 50, 28):
        for y in (20.5, 35.5, -226.5, -241.5):
            cylv(mb, x, y, 0, 7.0, 0.1, 6, 0, r1=0.07); hm.box(x - 0.2, y - 0.2, 7.0, x + 0.2, y + 0.2, 7.2)
    mb.build('ext_poles', [pole]); hm.build('ext_lampheads', [head])
    mb = MB()
    for (xa, ya), (xb, yb) in (((56.5, -226), (56.5, 14)), ((76, 14), (76, -48)), ((76, -48), (110, -48))):
        mb.quad([(xa, ya, 0), (xb, yb, 0), (xb, yb, 1.8), (xa, ya, 1.8)])
    mb.build('ext_lotfence', [fence])


# ---------------------------------------------------------------- the piers
def piers():
    deck = plain('pierdeck_v1505', (0.17, 0.165, 0.15), 0.9, noise=0.25, nscale=0.1)
    head = V.facade('p48head', ((0.42, 0.42, 0.40), (0.46, 0.46, 0.44)), ((0.025, 0.03, 0.035), (0.05, 0.055, 0.06)),
                    bay=3.6, floor=4.4, wx=(0.22, 0.78), wz=(0.28, 0.82), roof=(0.3, 0.3, 0.29), blinds=(0.3, 0.3, 0.29), blind_p=0.05)
    grey = V.roof_ribs('p48grey', (0.22, 0.22, 0.21), pitch=1.6)
    white = V.roof_ribs('p48white', (0.48, 0.48, 0.46), pitch=0.9)
    shed50 = V.roof_ribs('p50shed', (0.25, 0.25, 0.24), pitch=1.2)
    shed50b = V.roof_ribs('p50shed2', (0.19, 0.19, 0.185), pitch=1.2)
    mb = MB()
    mb.box(80, -20, WZ - 0.4, 362, 80, 0.4, 0)                  # Pier 48
    mb.box(80, -330, WZ - 0.4, 520, -50, 0.4, 0)                # Pier 50
    mb.box(470, -430, WZ - 0.4, 545, -330, 0.4, 0)              # Pier 50 east berth
    mb.box(110, -440, WZ - 0.4, 420, -418, 0.4, 0)              # long narrow pier further south
    mb.box(140, -600, WZ - 0.4, 330, -560, 0.4, 0)
    mb.build('ext_pierdecks', [deck])
    # Pier 48: north shed (grey roof, skylights), south shed (white double barrel roof), headhouses
    mb = MB()
    mb.box(96, 38, 0.4, 338, 72, 10.5, 0); V.gable(mb, 96, 338, 38, 72, 10.5, 12.8, 0)
    mb.box(98, -12, 0.4, 334, 24, 10.0, 1)
    V.gable(mb, 98, 334, -12, 6, 10.0, 13.2, 1); V.gable(mb, 98, 334, 6, 24, 10.0, 13.2, 1)
    mb.box(110, -60, 0.4, 470, -82, 9.5, 2); V.gable(mb, 110, 470, -82, -60, 9.5, 11.5, 2)       # Pier 50 sheds
    mb.box(100, -118, 0.4, 460, -150, 8.5, 3); V.gable(mb, 100, 460, -150, -118, 8.5, 10.8, 3)
    mb.box(130, -185, 0.4, 420, -215, 8.0, 2); V.gable(mb, 130, 420, -215, -185, 8.0, 10.0, 2)
    mb.box(84, -90, 0.4, 200, -112, 7.0, 3)                     # the "Port of San Francisco" shed by the car park
    mb.box(150, -255, 0.4, 380, -300, 6.5, 2)
    mb.box(150, -436, 0.4, 330, -422, 5.0, 3)
    mb.build('ext_piersheds', [grey, white, shed50, shed50b])
    mb = MB()
    mb.box(84, 36, 0.4, 97, 74, 12.0, 0); mb.box(86, -14, 0.4, 99, 26, 12.6, 0)    # headhouses
    mb.box(83.6, 52, 9.0, 84.2, 58, 14.5, 0); mb.box(85.6, 3, 9.0, 86.2, 9, 15.0, 0)   # raised centre parapets
    o = mb.build('ext_p48_head', [head]); o['ext_k'] = 1.0
    # dark arched gates in the headhouse fronts
    dk = plain('gate_dark', (0.03, 0.03, 0.03), 0.6)
    mb = MB()
    for y0, y1 in ((51.5, 58.5), (2.5, 9.5)):
        x = 84 - 0.05 if y0 > 30 else 86 - 0.05
        mb.quad([(x, y0, 0.4), (x, y1, 0.4), (x, y1, 5.5), (x, y0, 5.5)])
    mb.build('ext_p48_gates', [dk])
    # skylight strips on the grey roof, a blue container on the apron, floating docks in the slip
    mb = MB()
    for x in range(110, 330, 24): mb.quad([(x, 44, 12.05), (x + 10, 44, 12.05), (x + 10, 50, 12.25), (x, 50, 12.25)])
    mb.build('ext_skylights', [plain('skylight', (0.35, 0.37, 0.38), 0.3)])
    mb = MB(); mb.box(140, 28.5, 0.4, 146, 31, 3.0)
    mb.build('ext_container', [plain('cont3', (0.05, 0.08, 0.16), 0.6)])
    mb = MB()
    mb.box(180, -36, WZ - 0.2, 214, -24, WZ + 0.9); mb.box(200, -24, WZ + 0.4, 203, -20, 0.6)
    for y in (-35, -25): cylv(mb, 186, y, WZ - 1, WZ + 4.5, 0.3, 6); cylv(mb, 210, y, WZ - 1, WZ + 4.5, 0.3, 6)
    mb.build('ext_floatdock', [plain('floatdock', (0.4, 0.4, 0.38), 0.7)])
    pil = plain('pilings', (0.04, 0.04, 0.035), 0.9)
    mb = MB()
    for (x0, y0, x1, y1) in ((80, -20, 362, 80), (80, -330, 520, -50), (470, -430, 545, -330)):
        mb.box(x0, y0 - 0.3, WZ - 0.5, x1, y0 + 0.3, -0.2); mb.box(x0, y1 - 0.3, WZ - 0.5, x1, y1 + 0.3, -0.2)
        mb.box(x1 - 0.3, y0, WZ - 0.5, x1 + 0.3, y1, -0.2)
    mb.build('ext_pilings', [pil])
    # parked trucks and cars on the aprons
    gl = plain('carglass', (0.01, 0.012, 0.015), 0.1, spec=0.9); ty = plain('tyre', (0.015, 0.015, 0.015), 0.8)
    bodies = [plain(f'car{i}', c, 0.3, spec=0.7) for i, c in enumerate(BODY)]
    mb = MB(); rnd = random.Random(3)
    for i in range(26):
        x = rnd.uniform(110, 440); y = rnd.choice((-56, -104, -110, -170, -178, 30))
        V.car_into(mb, x, y, 0, rnd.choice(['car', 'suv', 'van', 'truck', 'pickup']), i % len(BODY), len(BODY), len(BODY) + 1, wheels=False)
    mb.build('ext_pier_vehicles', bodies + [gl, ty])

def ship():
    """Grey RO-RO ship moored along the east end of Pier 50, superstructure aft (north)."""
    hull = plain('roro_hull', (0.075, 0.08, 0.085), 0.55); top = plain('roro_house', (0.5, 0.5, 0.49), 0.6)
    red = plain('ship_red', (0.2, 0.04, 0.03), 0.6); dk = plain('boat_glass', (0.03, 0.035, 0.04), 0.15, spec=0.9)
    mb = MB(); x0, x1 = 552, 584; y0, y1 = -410, -210
    mb.prism([(x0, y0 + 14), ((x0 + x1) / 2, y0), (x1, y0 + 14), (x1, y1), (x0, y1)], WZ - 0.6, WZ + 0.4, 2)
    mb.prism([(x0, y0 + 14), ((x0 + x1) / 2, y0), (x1, y0 + 14), (x1, y1), (x0, y1)], WZ + 0.4, WZ + 18, 0)
    mb.prism([(x0 + 0.5, y0 + 15), ((x0 + x1) / 2, y0 + 2), (x1 - 0.5, y0 + 15), (x1 - 0.5, y1 - 1), (x0 + 0.5, y1 - 1)], WZ + 18, WZ + 21, 1)
    mb.box(x0 + 1, y1 - 42, WZ + 21, x1 - 1, y1 - 4, WZ + 33, 1)            # superstructure
    mb.box(x0 + 3, y1 - 38, WZ + 33, x1 - 3, y1 - 18, WZ + 37, 1)
    mb.box(x0 + 0.6, y1 - 30, WZ + 34, x0 + 0.8, y1 - 20, WZ + 35.5, 3); mb.box(x1 - 0.8, y1 - 30, WZ + 34, x1 - 0.6, y1 - 20, WZ + 35.5, 3)
    cylv(mb, (x0 + x1) / 2, y1 - 28, WZ + 37, WZ + 45, 1.0, 6, 1)
    for yc in (y1 - 70, y1 - 120):                                          # deck cranes
        cylv(mb, x0 + 8, yc, WZ + 21, WZ + 34, 1.0, 6, 1)
        mb.box(x0 + 7.5, yc - 0.5, WZ + 32, x0 + 26, yc + 0.5, WZ + 33, 1)
    mb.build('ext_roro', [hull, top, red, dk])


# ---------------------------------------------------------------- marina, park, trees
def marina():
    white = plain('boat_white', (0.6, 0.6, 0.58), 0.3); dockm = plain('marina_dock', (0.3, 0.3, 0.28), 0.8)
    rock = plain('breakwater', (0.12, 0.115, 0.1), 1.0, noise=0.3, nscale=0.3)
    mb = MB()
    mb.prism([(418, 330), (430, 330), (432, 640), (420, 640)], WZ - 1, 1.6)       # breakwater
    mb.prism([(250, 640), (432, 640), (432, 652), (250, 652)], WZ - 1, 1.6)
    mb.build('ext_breakwater', [rock])
    mb = MB(); bm = MB(); rnd = random.Random(14)
    for y in range(320, 630, 26):
        mb.box(250, y - 1.2, WZ + 0.1, 400, y + 1.2, WZ + 0.6)
        for x in range(256, 398, 5):
            for side in (-1, 1):
                if rnd.random() < 0.25: continue
                L = rnd.uniform(8, 14); bx = x + rnd.uniform(-0.3, 0.3); by = y + side * (1.4 + L / 2)
                bm.box(bx - 1.6, by - L / 2, WZ - 0.2, bx + 1.6, by + L / 2, WZ + 1.1)
                if rnd.random() < 0.5: bm.box(bx - 0.9, by - L * 0.1, WZ + 1.1, bx + 0.9, by + L * 0.2, WZ + 2.0)
                if rnd.random() < 0.6: bm.box(bx - 0.06, by - 0.06, WZ + 1.1, bx + 0.06, by + 0.06, WZ + 1.1 + L * 1.2)
    mb.build('ext_marina_docks', [dockm]); bm.build('ext_marina_boats', [white])

def trees():
    leaf = [foliage('leaf' + str(i), c) for i, c in enumerate(((0.018, 0.04, 0.014), (0.028, 0.048, 0.016), (0.022, 0.038, 0.02)))]
    bark = plain('bark', (0.06, 0.045, 0.035), 0.9)
    rnd = random.Random(7)
    spots = [(x + rnd.uniform(-1, 1), 39.0, 0.65) for x in range(-300, 54, 9) if not (-22 < x < 8)]     # north street
    spots += [(x + rnd.uniform(-1, 1), 18.5, 0.6) for x in range(-300, 2, 11)]
    spots += [(TF[0] - 1.2, y + rnd.uniform(-1, 1), 0.7) for y in range(-920, -230, 14)]
    spots += [(rnd.uniform(86, 126), rnd.uniform(94, 134), rnd.uniform(0.7, 1.1)) for _ in range(22)]   # China Basin Park
    spots += [(x + rnd.uniform(-1, 1), -242, 0.8) for x in range(-560, 50, 13)]
    spots += [(-160.5, y + rnd.uniform(-1, 1), 0.8) for y in range(-220, 18, 13)]
    mb = MB()
    for x, y, sc in spots:
        h = rnd.uniform(6.0, 8.0) * sc; r = rnd.uniform(1.6, 2.1) * sc; mi = rnd.randrange(3) + 1
        cylv(mb, x, y, 0, h * 0.6, 0.14 * sc + 0.03, 5, 0, r1=0.09 * sc + 0.02)
        for k in range(3):
            a = rnd.uniform(0, 6.28); rr = r * rnd.uniform(0.2, 0.5)
            ico(mb, (x + rr * math.cos(a), y + rr * math.sin(a), h * 0.6 + r * rnd.uniform(0.1, 0.9)), r * rnd.uniform(0.55, 0.7), 0.85, mi)
    mb.build('ext_trees', [bark] + leaf, smooth=True)


# ---------------------------------------------------------------- buildings
def city():
    """Mission Bay blocks beyond the car park (landmarks from the panoramas), Mission Rock and SoMa
    to the north, low port buildings along the shore.  One mesh per facade material."""
    rnd = random.Random(17)
    pal = [((0.2, 0.2, 0.195), (0.24, 0.24, 0.23)), ((0.13, 0.13, 0.125), (0.16, 0.155, 0.145)),
           ((0.16, 0.145, 0.12), (0.2, 0.18, 0.15)), ((0.13, 0.065, 0.045), (0.17, 0.085, 0.055)),
           ((0.27, 0.27, 0.26), (0.31, 0.31, 0.3)), ((0.11, 0.11, 0.115), (0.14, 0.14, 0.145))]
    glass = ((0.03, 0.045, 0.06), (0.07, 0.085, 0.10))
    mats = [V.facade(f'mb{i}', pal[i], glass, D=MID_D) for i in range(len(pal))]
    cw = V.facade('mbcw', ((0.08, 0.09, 0.1), (0.11, 0.12, 0.13)), ((0.05, 0.065, 0.08), (0.08, 0.1, 0.12)), bay=1.5, floor=3.6,
                  wx=(0.04, 0.96), wz=(0.1, 0.95), spandrel=(0.1, 0.11, 0.12), D=MID_D)
    whiteb = V.facade('mbwhite15', ((0.42, 0.42, 0.41), (0.45, 0.45, 0.44)), glass, bay=2.2, floor=3.3, wx=(0.3, 0.7), wz=(0.2, 0.85), D=MID_D)
    orange = V.facade('mborange', ((0.38, 0.13, 0.04), (0.42, 0.15, 0.05)), glass, bay=2.2, floor=3.3, wx=(0.3, 0.7), wz=(0.2, 0.85), D=MID_D)
    blue = V.facade('mbblue15', ((0.04, 0.12, 0.3), (0.06, 0.16, 0.36)), ((0.02, 0.04, 0.08), (0.04, 0.07, 0.12)), bay=1.8, floor=3.2,
                    wx=(0.1, 0.9), wz=(0.15, 0.9), D=MID_D)
    towerg = V.facade('mbtower', ((0.16, 0.19, 0.22), (0.19, 0.22, 0.25)), ((0.09, 0.12, 0.15), (0.13, 0.16, 0.19)), bay=1.5, floor=3.2,
                      wx=(0.05, 0.95), wz=(0.08, 0.95), spandrel=(0.2, 0.22, 0.24), D=MID_D)
    allm = mats + [cw, whiteb, orange, blue, towerg]
    MBS = [MB() for _ in allm]; roof = MB()
    def bld(x, y, w, d, h, mi, rot=0.0):
        MBS[mi].obox(x, y, 0, w, d, h, rot)
        roof.obox(x, y, h, w + 0.4, d + 0.4, 1.1, rot, top=False)                       # parapet band
        for _ in range(rnd.randrange(1, 4)):                                             # rooftop plant boxes
            roof.obox(x + rnd.uniform(-w, w) * 0.3, y + rnd.uniform(-d, d) * 0.3, h, rnd.uniform(3, 9), rnd.uniform(3, 7), rnd.uniform(1.5, 3.5), rot)
    W, O, B, T = len(mats) + 1, len(mats) + 2, len(mats) + 3, len(mats) + 4
    # landmarks beyond the car park
    bld(-15, -272, 40, 40, 28.0, W); MBS[O].box(-35, -292, 28.0, 5, -270, 31.5)
    bld(32, -275, 34, 40, 24.0, 4)
    bld(-122, -280, 84, 56, 33.0, 5); MBS[len(mats)].box(-150, -300, 33, -100, -262, 36.0)
    bld(-210, -182, 50, 64, 20.0, B)
    for x, y, w, d, h in ((-80, -488, 38, 34, 58), (-188, -505, 36, 30, 56), (-134, -495, 30, 30, 50), (-30, -560, 36, 28, 48)):
        bld(x, y, w, d, h, T if h > 50 else 1)
    bld(-90, -360, 60, 44, 26, 0); bld(10, -350, 46, 40, 22, 2); bld(70, -365, 30, 50, 14, 4)
    keep = [(-260, -330, 70, -150), (-230, -540, 0, -455), (-60, -590, 0, -535), (-200, -400, 100, -300)]
    def free(x, y, w, d, gap=8):
        for x0, y0, x1, y1 in keep:
            if x + w / 2 > x0 and x - w / 2 < x1 and y + d / 2 > y0 and y - d / 2 < y1: return False
        if x + w / 2 > shore_x(y) - gap or x + w / 2 > shore_x(y - d / 2) - gap: return False
        return math.hypot(x, y) < 880
    # south of the car park: Mission Bay, then Dogpatch and the Central Waterfront
    for y in range(-280, -900, -56):
        for x in range(-880, 260, 54):
            xx, yy = x + rnd.uniform(-5, 5), y + rnd.uniform(-6, 6); w, d = rnd.uniform(28, 44), rnd.uniform(26, 40)
            if not free(xx, yy, w, d) or (yy > -330 and xx > -250): continue
            h = rnd.choice([10, 14, 18, 22, 26, 30]) + rnd.uniform(-1.5, 1.5)
            if rnd.random() < 0.06 and yy < -420: h += 24
            bld(xx, yy, w, d, h, rnd.choice([0, 1, 2, 3, 4, 5, len(mats), W]))
    # west of the car park (Mission Bay north, 3rd Street)
    for y in range(-210, 20, 52):
        for x in range(-880, -200, 54):
            xx, yy = x + rnd.uniform(-5, 5), y + rnd.uniform(-6, 6); w, d = rnd.uniform(28, 42), rnd.uniform(26, 38)
            if not free(xx, yy, w, d): continue
            bld(xx, yy, w, d, rnd.choice([18, 22, 26, 30, 36]), rnd.choice(range(len(mats) + 1)))
    # Mission Rock north of the street, the rest of the site behind Verde, SoMa across the channel
    bld(-50, 76, 70, 60, 42.0, len(mats)); bld(-130, 78, 60, 56, 70.0, 3)
    for y in range(330, 900, 56):
        for x in range(-880, 230, 54):
            xx, yy = x + rnd.uniform(-5, 5), y + rnd.uniform(-6, 6); w, d = rnd.uniform(28, 44), rnd.uniform(26, 40)
            if math.hypot(xx, yy) > 870 or xx + w / 2 > 0.27 * (yy - d / 2): continue   # north of bearing ~0 only (the ballpark side)
            bld(xx, yy, w, d, rnd.choice([14, 20, 26, 34, 44]), rnd.choice(range(len(mats) + 1)))
    # low port buildings along Terry Francois south of Pier 50
    for i, y in enumerate(range(-350, -900, -42)):
        xx = shore_x(y) - 16
        if math.hypot(xx, y) < 880: bld(xx, y, 18, 26, rnd.choice([6, 8, 10]), 4 if i % 2 else 0)
    for mb, m in zip(MBS, allm):
        if mb.f: o = mb.build('ext_city_' + m.name[8:], [m]); o['ext_k'] = 1.0
    roof.build('ext_city_roofs', [plain('roofplant', (0.2, 0.2, 0.19), 0.7, D=MID_D)])


# ---------------------------------------------------------------- the far Bay
def far_bay():
    """Bay Bridge (west span, Yerba Buena Island, east span), Oakland with its port cranes, the East
    Bay hills, Alameda and the far shores, Hunters Point, Potrero Hill and San Bruno Mountain."""
    steel = plain('baybridge_v1505', (0.13, 0.14, 0.15), 0.5, D=2600.0, hmin=0.25)
    white = plain('sasbridge', (0.42, 0.43, 0.44), 0.5, D=2600.0, hmin=0.3)
    def bridge(name, pts, mat, R0, R1, cable=None):
        """Deck through real (lat, lon, height) points; towers [(i, height)]; brought in to R0..R1."""
        mb = MB(); P = []
        n = len(pts)
        for i, (lat, lon, h) in enumerate(pts):
            x, y = ll(lat, lon); R = R0 + (R1 - R0) * i / max(1, n - 1)
            P.append((x, y, h, R))
        dense = []
        for (xa, ya, ha, Ra), (xb, yb, hb, Rb) in zip(P, P[1:]):
            for k in range(12):
                t = k / 12; dense.append((xa + (xb - xa) * t, ya + (yb - ya) * t, ha + (hb - ha) * t, Ra + (Rb - Ra) * t))
        dense.append(P[-1])
        Q = []
        for x, y, h, R in dense:
            bx, by, bz, s = bring(x, y, h, R); bz0 = bring(x, y, h - 9.0, R)[2]; Q.append((bx, by, bz, bz0, s))
        for (xa, ya, za, za0, sa), (xb, yb, zb, zb0, sb) in zip(Q, Q[1:]):
            dx, dy = xb - xa, yb - ya; L = math.hypot(dx, dy) or 1; nx, ny = -dy / L * 14 * sa, dx / L * 14 * sa
            mb.quad([(xa - nx, ya - ny, za0), (xb - nx, yb - ny, zb0), (xb - nx, yb - ny, zb), (xa - nx, ya - ny, za)])
            mb.quad([(xa - nx, ya - ny, za), (xb - nx, yb - ny, zb), (xb + nx, yb + ny, zb), (xa + nx, ya + ny, za)])
        return mb, Q
    # west span: SF anchorage to the Yerba Buena anchorage, two suspension spans
    A, B = (37.7865, -122.3890), (37.8075, -122.3690)
    def lerp(t): return (A[0] + (B[0] - A[0]) * t, A[1] + (B[1] - A[1]) * t)
    pts = [(*lerp(t), 58 + 8 * math.sin(math.pi * t)) for t in (0, 0.13, 0.25, 0.37, 0.5, 0.63, 0.75, 0.87, 1.0)]
    mb, Q = bridge('w', pts, steel, 900, 925)
    tops = {}
    for t, h in ((0.13, 160), (0.37, 160), (0.5, 95), (0.63, 160), (0.87, 160)):
        x, y = ll(*lerp(t)); R = 900 + 25 * t
        bx, by, bz, s = bring(x, y, h, R); b0 = bring(x, y, 0, R)[2]
        mb.box(bx - 9 * s, by - 9 * s, b0, bx + 9 * s, by + 9 * s, bz); tops[t] = (bx, by, bz, s)
    for t in (0.0, 1.0):                                   # anchorages
        xx, yy = ll(*lerp(t)); tops[t] = bring(xx, yy, 64, 900 + 25 * t)
    keys = sorted(tops)
    for ta, tb in zip(keys, keys[1:]):
        (xa, ya, za, sa), (xb, yb, zb, sb) = tops[ta], tops[tb]
        mid_low = bring(*ll(*lerp((ta + tb) / 2)), 70 if ta not in (0.37, 0.5) else 90, 900 + 25 * (ta + tb) / 2)[2]
        for k in range(10):
            u0, u1 = k / 10, (k + 1) / 10
            def cz(u): return za + (zb - za) * u - ((za + zb) / 2 - mid_low) * 4 * u * (1 - u)
            mb.quad([(xa + (xb - xa) * u0, ya + (yb - ya) * u0, cz(u0)), (xa + (xb - xa) * u1, ya + (yb - ya) * u1, cz(u1)),
                     (xa + (xb - xa) * u1, ya + (yb - ya) * u1, cz(u1) + 0.35), (xa + (xb - xa) * u0, ya + (yb - ya) * u0, cz(u0) + 0.35)])
    mb.build('ext_baybridge_w', [steel]).visible_shadow = False
    # east span: tunnel portal, the white self-anchored tower, the skyway to Oakland
    pts = [(37.8128, -122.3600, 52), (37.8156, -122.3570, 50), (37.8185, -122.3500, 46), (37.8210, -122.3350, 36),
           (37.8232, -122.3200, 22), (37.8245, -122.3100, 10)]
    mb, Q = bridge('e', pts, white, 905, 930)
    x, y = ll(37.8156, -122.3570); bx, by, bz, s = bring(x, y, 160, 906); b0 = bring(x, y, 0, 906)[2]
    for d in (-1, 1): mb.box(bx - 6 * s, by + d * 10 * s - 3 * s, b0, bx + 6 * s, by + d * 10 * s + 3 * s, bz)
    for k, (lat, lon) in enumerate(((37.8128, -122.3600), (37.8185, -122.3500))):   # suspension cables from the tower
        xa, ya = ll(lat, lon); ax, ay, az, _ = bring(xa, ya, 54, 905 + 6 * k)
        for j in range(8):
            u0, u1 = j / 8, (j + 1) / 8
            z0 = bz + (az - bz) * u0 - (bz - az) * 0.25 * math.sin(math.pi * u0); z1 = bz + (az - bz) * u1 - (bz - az) * 0.25 * math.sin(math.pi * u1)
            mb.quad([(bx + (ax - bx) * u0, by + (ay - by) * u0, z0), (bx + (ax - bx) * u1, by + (ay - by) * u1, z1),
                     (bx + (ax - bx) * u1, by + (ay - by) * u1, z1 + 0.3), (bx + (ax - bx) * u0, by + (ay - by) * u0, z0 + 0.3)])
    mb.build('ext_baybridge_e', [white]).visible_shadow = False
    # Yerba Buena Island and Treasure Island
    isl = plain('ybi', (0.05, 0.065, 0.035), 1.0, D=2200.0, noise=0.35, nscale=0.06)
    mb = MB(); n = 24; cx, cy = ll(37.8100, -122.3640); D = math.hypot(cx, cy)
    b0 = GB - math.degrees(math.atan2(cy, cx))   # true bearing of the island centre
    for i in range(n):
        t = i / (n - 1); b = b0 - 7.5 + 15 * t
        h = 8 + 100 * max(0.0, math.sin(math.pi * t)) ** 0.8 * (1 + 0.12 * math.sin(9 * t))
        x, y = bear(b, D); bx, by, bz, s = bring(x, y, h, 915); bw = bring(x, y, WZ, 915)[2]
        mb.v += [(bx, by, bw), (bx, by, bz)]
    for i in range(n - 1): mb.face([2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1])
    mb.build('ext_ybi', [isl]).visible_shadow = False
    # Oakland: downtown blocks, port cranes, the flat shore
    oak = [V.facade(f'oak{i}', c, ((0.08, 0.1, 0.12), (0.12, 0.14, 0.16)), D=2000.0) for i, c in
           enumerate((((0.3, 0.3, 0.29), (0.34, 0.34, 0.33)), ((0.1, 0.11, 0.12), (0.13, 0.14, 0.15))))]
    rnd = random.Random(23); mbs = [MB(), MB()]
    for k in range(26):
        b = rnd.uniform(66.5, 74.5); D = rnd.uniform(10300, 11300); h = rnd.choice([30, 45, 60, 80, 100, 120, 140]) * rnd.uniform(0.8, 1.1)
        if abs(b - 71) > 2.5: h *= 0.5
        x, y = bear(b, D); bx, by, bz, s = bring(x, y, h, 920); b0 = bring(x, y, 0, 920)[2]
        w = rnd.uniform(30, 60) * s; mbs[k % 2].box(bx - w / 2, by - w / 2, b0, bx + w / 2, by + w / 2, bz)
    for i, mb in enumerate(mbs): o = mb.build(f'ext_oakland{i}', [oak[i]]); o['ext_k'] = 12.0; o.visible_shadow = False
    crane = plain('crane_far', (0.2, 0.09, 0.06), 0.6, D=2500.0, hmin=0.2)
    mb = MB()
    for k in range(16):
        b = 54.0 + k * 0.75 + rnd.uniform(-0.2, 0.2); D = 6400 + 900 * math.sin(k * 1.3) ** 2
        x, y = bear(b, D); s = 918 / D; bx, by = x * s, y * s; z = lambda h: EYE + (h - EYE) * s
        for d in (-8, 8): mb.box(bx - 1.2 * s, by + d * s - 1.2 * s, z(0), bx + 1.2 * s, by + d * s + 1.2 * s, z(48))
        mb.box(bx - 2 * s, by - 10 * s, z(46), bx + 2 * s, by + 10 * s, z(52))
        if k % 3: mb.box(bx - 40 * s, by - 1.5 * s, z(50), bx + 30 * s, by + 1.5 * s, z(54))
        else: mb.box(bx - 2 * s, by - 1.5 * s, z(50), bx + 6 * s, by + 1.5 * s, z(98))         # boom raised
    mb.build('ext_oak_cranes', [crane]).visible_shadow = False
    # far shores (Emeryville to the airport) and the East Bay hills, hazy strips
    shore = plain('farshore_v1505', (0.07, 0.075, 0.07), 1.0, D=2000.0, noise=0.2, nscale=0.02)
    hillm = plain('eb_hills', (0.05, 0.06, 0.05), 1.0, D=1350.0, noise=0.3, nscale=0.02)
    def strip(name, b0, b1, n, R, elev, mat, seed, base=None):
        """Profile strip at radius R; base: elevation (deg) of its foot over the water, None = down to the water."""
        r = random.Random(seed); mb = MB()
        for i in range(n):
            b = b0 + (b1 - b0) * i / (n - 1); x, y = bear(b, R)
            zb = WZ - 1 if base is None else EYE + R * math.tan(math.radians(base))
            mb.v += [(x, y, zb), (x, y, EYE + R * math.tan(math.radians(elev(b) + r.uniform(0, 0.03))))]
        for i in range(n - 1): mb.face([2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1])
        o = mb.build(name, [mat]); o.visible_shadow = False; o.visible_diffuse = False; return o
    def eb(b):
        e = 0.35 + 0.25 * math.sin(math.radians(b) * 5.0 + 1.0)
        e += 0.95 * math.exp(-((b - 40) / 14) ** 2) + 1.05 * math.exp(-((b - 72) / 16) ** 2) + 0.55 * math.exp(-((b - 108) / 12) ** 2)
        e += 0.45 * math.exp(-((b - 126) / 6) ** 2)
        return e * (1.0 if b < 135 else max(0.15, 1 - (b - 135) / 25))
    strip('ext_eb_hills', 10, 165, 140, 934, eb, hillm, 5, base=-0.2)
    strip('ext_farshore', 28, 158, 70, 930, lambda b: -0.12 + 0.07 * math.sin(b * 0.7) ** 2, shore, 6, base=-0.26)
    # south: Hunters Point (with its gantry crane), Bayview Hill, San Bruno Mountain, Potrero Hill
    hm = V.hills_mat(1800.0)
    strip('ext_hunters', 150, 186, 30, 928, lambda b: -0.05 + 0.25 * math.exp(-((b - 172) / 6) ** 2), shore, 7, base=-0.7)
    strip('ext_sanbruno', 186, 222, 30, 933, lambda b: 0.4 + 1.7 * math.exp(-((b - 203) / 9) ** 2), hillm, 8)
    strip('ext_bayview', 176, 196, 16, 931, lambda b: 0.05 + 0.75 * math.exp(-((b - 185) / 4) ** 2), hm, 9)
    strip('ext_potrero', 192, 250, 46, 926, lambda b: 0.2 + 1.35 * math.exp(-((b - 214) / 13) ** 2) + 0.3 * math.exp(-((b - 238) / 8) ** 2), hm, 10)
    mb = MB(); x, y = bear(163, 4600); s = 925 / 4600; bx, by = x * s, y * s; z = lambda h: EYE + (h - EYE) * s
    mb.box(bx - 3 * s, by - 20 * s, z(0), bx + 3 * s, by - 14 * s, z(110)); mb.box(bx - 3 * s, by + 14 * s, z(0), bx + 3 * s, by + 20 * s, z(110))
    mb.box(bx - 6 * s, by - 26 * s, z(108), bx + 6 * s, by + 26 * s, z(122))
    mb.build('ext_hp_crane', [plain('hp_crane', (0.25, 0.06, 0.04), 0.6, D=1500.0, hmin=0.3)]).visible_shadow = False
    # Pier 70 cranes and dry dock down the shore
    mb = MB()
    for k, b in enumerate((151.0, 153.0, 155.5)):
        x, y = bear(b, 1500 + 60 * k); s = 900 / math.hypot(x, y); bx, by = x * s, y * s; z = lambda h: EYE + (h - EYE) * s
        for d in (-4, 4): mb.box(bx - 0.8 * s, by + d * s - 0.8 * s, z(0), bx + 0.8 * s, by + d * s + 0.8 * s, z(52))
        mb.box(bx - 3 * s, by - 6 * s, z(50), bx + 3 * s, by + 6 * s, z(56)); mb.box(bx - 30 * s, by - 1 * s, z(53), bx + 4 * s, by + 1 * s, z(56))
    x, y = bear(157, 1650); s = 905 / 1650; bx, by = x * s, y * s
    mb.box(bx - 60 * s, by - 18 * s, WZ, bx + 60 * s, by + 18 * s, EYE + (16 - EYE) * s)
    mb.build('ext_pier70', [plain('crane', (0.2, 0.08, 0.05), 0.6, D=1500.0)]).visible_shadow = False


# ---------------------------------------------------------------- traffic, people, boats
def vehicles(fps, nf):
    rnd = random.Random(21); T = (nf - 1) / fps
    bodies = [plain(f'car{i}', c, 0.3, spec=0.7) for i, c in enumerate(BODY)]
    glassm = plain('carglass', (0.01, 0.012, 0.015), 0.1, spec=0.9); tyre = plain('tyre', (0.015, 0.015, 0.015), 0.8)
    def lane(prefix, axis, fixed, a, b, speed, count, show):
        offs = sorted(rnd.uniform(0, 1) for _ in range(count))
        for i, o0 in enumerate(offs):
            kind = rnd.choices(['car', 'suv', 'van', 'pickup', 'bus', 'truck'], [0.5, 0.3, 0.06, 0.06, 0.04, 0.04])[0]
            mb = MB(); V.car_into(mb, 0, 0, 0, kind, 0, 1, 2)
            sp = speed * rnd.uniform(0.9, 1.08); p0 = a + (b - a) * o0
            rot = (0 if speed > 0 else 180) if axis == 'x' else (90 if speed > 0 else -90)
            o = mb.build(f'{prefix}{i}', [rnd.choice(bodies), glassm, tyre], rot=rot)
            for f, p in ((1, p0), (nf, p0 + sp * T)):
                o.location = (p, fixed, 0) if axis == 'x' else (fixed, p, 0)
                o.keyframe_insert('location', frame=f)
            linearize(o)
            V.keyframe_hide(o, [show[0] <= p0 + sp * (f - 1) / fps <= show[1] for f in range(1, nf + 1)], nf)
    lane('ext_car_tf_s1_', 'y', 60.0, -300, 900, -11.5, 10, (-900, 140))     # Terry Francois, southbound on the west side
    lane('ext_car_tf_s2_', 'y', 63.6, -300, 900, -10.5, 7, (-900, 140))
    lane('ext_car_tf_n1_', 'y', 68.4, -900, 300, 11.5, 10, (-900, 140))
    lane('ext_car_tf_n2_', 'y', 72.0, -900, 300, 10.5, 6, (-900, 140))
    lane('ext_car_ns_e', 'x', 25.0, -600, 200, 8.0, 5, (-600, 66))           # street north of the building
    lane('ext_car_ns_w', 'x', 31.0, -200, 600, -8.0, 5, (-600, 66))
    lane('ext_car_ss_e', 'x', -237.0, -900, 300, 9.5, 9, (-800, 66))         # south of the car park
    lane('ext_car_ss_w', 'x', -231.0, -500, 700, -9.5, 9, (-800, 66))
    lane('ext_car_ws_s', 'y', -173.0, -600, 500, -9.0, 7, (-900, 20))        # west of the car park
    lane('ext_car_ws_n', 'y', -165.0, -900, 200, 9.0, 7, (-900, 20))
    # a car pulling into a stall, one hunting for a space (main lot frame, #1208 conventions)
    f1 = bpy.data.objects['ext_cp_frame']
    m = [plain('car_in0', (0.62, 0.62, 0.6), 0.3, spec=0.7), glassm, tyre]
    mb = MB(); V.car_into(mb, 0, 0, 0, 'suv', 0, 1, 2); a = reparent(mb.build('ext_car_parking0', m), f1)
    V.CP = CP; xs, ys = V.slot(4, 0, 31)
    V.drive(a, [(-54.0, 95.0), (xs, 95.0), (xs, ys - 0.2)], [3.2, 1.8], fps, nf, r=4.5, start_v=3.2)
    m = [plain('car_cruise', (0.16, 0.16, 0.17), 0.3, spec=0.7), glassm, tyre]
    mb = MB(); V.car_into(mb, 0, 0, 0, 'car', 0, 1, 2); d = reparent(mb.build('ext_car_cruising', m), f1)
    V.drive(d, [(140.0, 149.0), (-50.0, 149.0)], [2.8], fps, nf, start_v=2.8)
    # the airport shuttle leaves the small lot and turns south onto Terry Francois
    m = [plain('shuttle', (0.62, 0.62, 0.6), 0.35, spec=0.7), glassm, tyre]
    mb = MB(); V.car_into(mb, 0, 0, 0, 'van', 0, 1, 2); c = mb.build('ext_shuttle', m)
    c.location = (12, 17, 0); c.rotation_euler = (0, 0, 0); c.keyframe_insert('location', frame=1); c.keyframe_insert('rotation_euler', frame=1)
    k0 = int(nf * 0.42)
    c.keyframe_insert('location', frame=k0); c.keyframe_insert('rotation_euler', frame=k0)
    tmp = bpy.data.objects.new('ext_tmp_path', None); E.COL.objects.link(tmp)
    V.drive(tmp, [(12, 17), (56, 17), (60.0, 11), (60.0, -900)], [6.0, 4.0, 11.0], fps, nf - k0 + 1, r=5.0, start_v=0.5)
    fcs = {(fc.data_path, fc.array_index): fc for fc in E.fcurves(tmp)}
    for f in list(range(1, nf - k0 + 1, 2)) + [nf - k0 + 1]:
        c.location = [fcs[('location', i)].evaluate(f) for i in range(3)]
        c.rotation_euler = [fcs[('rotation_euler', i)].evaluate(f) for i in range(3)]
        c.keyframe_insert('location', frame=f + k0 - 1); c.keyframe_insert('rotation_euler', frame=f + k0 - 1)
    bpy.data.objects.remove(tmp)
    for fc in E.fcurves(c):
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'

def people(fps, nf):
    rnd = random.Random(44); T = (nf - 1) / fps
    cols = [(0.08, 0.08, 0.09), (0.45, 0.08, 0.04), (0.12, 0.2, 0.36), (0.55, 0.52, 0.47), (0.08, 0.22, 0.11), (0.38, 0.34, 0.3),
            (0.6, 0.6, 0.58)]
    skin = plain('skin', (0.4, 0.27, 0.2), 0.6)
    walkers = [(56.6, -60, 0, 1.3), (56.5, 40, 0, -1.4), (56.8, -150, 0, 1.2), (76, -40, 0, 1.25), (77, 60, 0, -1.3), (78.5, 10, 0, 1.4),
               (79, -100, 0, 1.2), (-60, 20.8, 1.3, 0), (20, 21.0, -1.4, 0), (-20, 35.6, 1.2, 0), (40, 35.4, -1.3, 0),
               (100, 82, 0.8, 1.0), (95, 120, 1.1, -0.6), (115, 100, -1.2, 0.3), (88, 30, 0, 0.5), (90, -5, 0.4, 1.1),
               (-40, -60, 1.1, 0.3), (10, -110, -0.9, -0.5), (-100, -150, 0, -1.2), (30, -180, 1.2, 0), (-20, -95, -1.3, 0),
               (-80, -226.8, 1.3, 0), (0, -227, -1.2, 0), (-161, -100, 0, 1.3), (20, -12, -1.3, 0), (-60, -12.2, 1.2, 0),
               (130, 30, 1.2, 0), (200, -56, -1.1, 0), (160, 32, -1.3, 0)]
    for i, (x0, y0, vx, vy) in enumerate(walkers):
        mb = MB(); c = rnd.randrange(len(cols))
        cylv(mb, 0, 0, 0, 0.85, 0.13, 6, 0, r1=0.15)
        cylv(mb, 0, 0, 0.85, 1.48, 0.21, 6, 1, r1=0.18)
        ico(mb, (0, 0, 1.62), 0.11, 1.1, 2, 0)
        o = mb.build(f'ext_person{i}', [plain(f'pants{i % 3}', cols[(c + 2) % len(cols)], 0.8), plain(f'top{c}', cols[c], 0.8), skin],
                     rot=math.degrees(math.atan2(vy, vx)))
        z = 0.44 if x0 > 80 else 0.04
        o.location = (x0, y0, z); o.keyframe_insert('location', frame=1)
        o.location = (x0 + vx * T, y0 + vy * T, z); o.keyframe_insert('location', frame=nf); linearize(o)
        sp = math.hypot(vx, vy)
        for f in range(1, nf + 1, 3):
            t = f / fps; o.delta_location = (0, 0, 0.035 * abs(math.sin(math.pi * 1.9 * sp / 1.3 * t + i)))
            o.keyframe_insert('delta_location', frame=f, index=2)
    for i, (x0, y0, vx, vy) in enumerate(((75.2, -200, 0, 5.5), (56.8, 60, 0, -5.0), (-120, 24.0, 5.0, 0), (30, 33.0, -4.5, 0),
                                          (75.4, 100, 0, -6.0))):
        mb = MB()
        mb.box(-0.85, -0.03, 0.3, 0.85, 0.03, 0.75, 0)
        cylv(mb, 0.0, 0, 0.9, 1.5, 0.2, 6, 1, r1=0.17); ico(mb, (0.15, 0, 1.65), 0.12, 1.0, 1, 2)
        o = mb.build(f'ext_cyclist{i}', [plain('bike', (0.04, 0.04, 0.04), 0.4), plain(f'top{(i + 3) % len(cols)}', cols[(i + 3) % len(cols)], 0.8),
                                         plain('helmet', (0.5, 0.5, 0.48), 0.4)], rot=math.degrees(math.atan2(vy, vx)))
        o.location = (x0, y0, 0.04); o.keyframe_insert('location', frame=1)
        o.location = (x0 + vx * T, y0 + vy * T, 0.04); o.keyframe_insert('location', frame=nf); linearize(o)

def boats(fps, nf):
    T = (nf - 1) / fps
    white = plain('boat_white', (0.6, 0.6, 0.58), 0.3); dark = plain('boat_glass', (0.03, 0.035, 0.04), 0.15, spec=0.9)
    def move(o, p0, p1, hd):
        o.rotation_euler = (0, 0, math.radians(hd))
        o.location = p0; o.keyframe_insert('location', frame=1)
        o.location = p1; o.keyframe_insert('location', frame=nf); linearize(o)
    # ferry (catamaran) heading south across the view ~650 m out, 12.5 m/s
    mb = MB(); L = 34.0
    for sy in (-3.2, 3.2): V.tbox(mb, 0, sy, 0, -L / 2, -1.2, WZ - 0.5, L / 2, 1.2, WZ + 1.6, 0)
    V.tbox(mb, 0, 0, 0, -L / 2 + 1, -4.4, WZ + 1.6, L / 2 - 4, 4.4, WZ + 2.2, 0)
    V.tbox(mb, 0, 0, 0, -L / 2 + 3, -4.0, WZ + 2.2, L / 2 - 7, 4.0, WZ + 4.4, 1)
    V.tbox(mb, 0, 0, 0, -L / 2 + 3, -4.0, WZ + 4.4, L / 2 - 7, 4.0, WZ + 4.7, 0)
    V.tbox(mb, 0, 0, 0, -L / 2 + 8, -3.0, WZ + 4.7, L / 2 - 12, 3.0, WZ + 6.4, 1)
    V.tbox(mb, 0, 0, 0, -L / 2 + 8, -3.0, WZ + 6.4, L / 2 - 12, 3.0, WZ + 6.6, 0)
    f = mb.build('ext_ferry', [white, dark])
    move(f, (660, 330, 0), (660 + 0.8 * T, 330 - 12.5 * T, 0), -86)
    V.make_wake(f, 'ferry', L, 110, 26, nf)
    # tug pushing north past the ship at the end of Pier 50, 4 m/s
    mb = MB(); L = 22.0
    mb.prism([(-L / 2, -4), (L * 0.3, -4), (L / 2, 0), (L * 0.3, 4), (-L / 2, 4)], WZ - 0.6, WZ + 1.8, 0)
    V.tbox(mb, 0, 0, 0, -2, -2.6, WZ + 1.8, 5, 2.6, WZ + 4.6, 1); V.tbox(mb, 0, 0, 0, 0, -2.0, WZ + 4.6, 4, 2.0, WZ + 6.6, 2)
    t = mb.build('ext_tug', [plain('tug_hull', (0.03, 0.03, 0.035), 0.5), plain('tug_house', (0.4, 0.06, 0.03), 0.5), dark])
    move(t, (625, -330, 0), (625 + 0.4 * T, -330 + 4.0 * T, 0), 84)
    V.make_wake(t, 'tug', L, 45, 9, nf)
    # launch running out of the slip between Pier 48 and Pier 50, 6 m/s
    mb = MB(); L = 9.0
    mb.prism([(-L / 2, -1.4), (L * 0.25, -1.4), (L / 2, 0), (L * 0.25, 1.4), (-L / 2, 1.4)], WZ - 0.3, WZ + 0.9, 0)
    V.tbox(mb, 0, 0, 0, -L * 0.35, -0.95, WZ + 0.9, L * 0.05, 0.95, WZ + 2.4, 1)
    lb = mb.build('ext_launch', [white, dark])
    move(lb, (150, -36, 0), (150 + 6.0 * T, -36 - 0.25 * T, 0), -2)
    V.make_wake(lb, 'launch', L, 38, 10, nf)
    # sailboats reaching across, 3 m/s
    for i, (p0, v, hd) in enumerate((((520, 210), (1.6, -2.4), -56), ((780, -120), (-2.2, 1.6), 144), ((620, 560), (2.4, 1.2), 27),
                                     ((350, 150), (-0.8, 2.6), 107))):
        mb = MB()
        mb.prism([(-4, -1.1), (3, -1.1), (4.5, 0), (3, 1.1), (-4, 1.1)], WZ - 0.2, WZ + 0.8, 0)
        mb.quad([(0.3, 0, WZ + 1.2), (0.3, 0, WZ + 13), (-3.8, 0, WZ + 1.3)], 1)
        mb.quad([(0.6, 0, WZ + 1.2), (0.6, 0, WZ + 11), (4.2, 0, WZ + 1.2)], 1)
        sb = mb.build(f'ext_sailboat{i}', [white, plain('sail', (0.7, 0.7, 0.68), 0.7)])
        move(sb, (*p0, 0), (p0[0] + v[0] * T, p0[1] + v[1] * T, 0), hd)
        sb.rotation_euler.x = math.radians(-9)
    # container ships at anchor off the far shore (real 3-7 km, brought in); one under way
    hullm = plain('ship_hull', (0.04, 0.045, 0.05), 0.6, D=1500.0); red = plain('ship_red', (0.2, 0.04, 0.03), 0.6, D=1500.0)
    houm = plain('ship_house', (0.45, 0.45, 0.43), 0.6, D=1500.0)
    contm = [plain(f'ship_box{i}', c, 0.7, D=1500.0) for i, c in enumerate(((0.3, 0.08, 0.04), (0.05, 0.12, 0.2), (0.25, 0.25, 0.24), (0.1, 0.18, 0.1)))]
    for i, (b, dist, hd) in enumerate(((96, 4.6, 20), (104, 5.8, 170), (111, 3.9, 35), (119, 6.6, 0), (127, 5.0, 160), (138, 6.0, 80),
                                       (88, 7.0, 110))):
        R = 905 + 3 * i; s = R / (dist * 1000.0); L = 260 * s; Bm = 38 * s
        x, y = bear(b, R)
        mb = MB()
        mb.prism([(-L / 2, -Bm / 2), (L * 0.38, -Bm / 2), (L / 2, 0), (L * 0.38, Bm / 2), (-L / 2, Bm / 2)], WZ - 0.2, WZ + 9 * s, 0)
        mb.prism([(-L / 2, -Bm / 2), (L * 0.38, -Bm / 2), (L / 2, 0), (L * 0.38, Bm / 2), (-L / 2, Bm / 2)], WZ - 0.6, WZ - 0.2, 1)
        V.tbox(mb, 0, 0, 0, -L * 0.45, -Bm * 0.42, WZ + 9 * s, -L * 0.33, Bm * 0.42, WZ + 36 * s, 2)
        r = random.Random(i)
        for k in range(7):
            xa = -L * 0.3 + k * L * 0.095
            V.tbox(mb, 0, 0, 0, xa, -Bm * 0.45, WZ + 9 * s, xa + L * 0.085, Bm * 0.45, WZ + (9 + r.uniform(8, 18)) * s, 3 + r.randrange(4))
        o = mb.build(f'ext_ship{i}', [hullm, red, houm] + contm, loc=(x, y, (EYE - WZ) * (1 - s)), rot=hd)
        o.visible_shadow = False
        if i == 2:
            o.keyframe_insert('location', frame=1)
            o.location.x += 6.0 * s * T * math.cos(math.radians(hd)); o.location.y += 6.0 * s * T * math.sin(math.radians(hd))
            o.keyframe_insert('location', frame=nf); linearize(o)

def gulls(fps, nf):
    rnd = random.Random(55)
    white = plain('gull', (0.6, 0.6, 0.59), 0.6); grey = plain('gullwing', (0.3, 0.32, 0.34), 0.6)
    spec = [((62, -10, 41), 16, 0.36), ((110, 30, 32), 24, -0.3), ((40, -70, 47), 14, 0.5), ((180, -30, 22), 30, 0.25),
            ((70, 45, 50), 18, -0.33), ((95, -50, 38), 22, 0.28)]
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
            bo.rotation_euler = (math.copysign(0.3, w), 0, a + (math.pi / 2 if w > 0 else -math.pi / 2))
            bo.keyframe_insert('location', frame=f); bo.keyframe_insert('rotation_euler', frame=f)
            flap = 0.1 if math.sin(0.6 * t + i * 1.3) > 0.1 else 0.55 * math.sin(2 * math.pi * 3.0 * t + ph)
            for wo, side in wings:
                wo.rotation_euler = (side * flap, 0, 0); wo.keyframe_insert('rotation_euler', frame=f)
        for o in [bo] + [wo for wo, _ in wings]: o.visible_shadow = False

def clouds(fps, nf):
    """A few fair-weather cumulus low over the East Bay hills and the south, drifting east."""
    rnd = random.Random(66); T = (nf - 1) / fps
    spec = [(40, 900, 95, 220, 60), (62, 905, 150, 260, 70), (83, 895, 80, 200, 55), (104, 900, 125, 240, 65),
            (128, 905, 70, 180, 50), (150, 900, 175, 260, 70), (178, 890, 110, 230, 60), (205, 900, 160, 260, 70),
            (228, 895, 90, 200, 55), (18, 900, 130, 230, 60), (95, 870, 230, 220, 60)]
    wx, wy = math.cos(math.radians(GB - 90)), math.sin(math.radians(GB - 90))   # wind from the west: drift to true east
    for i, (b, R, z, w, h) in enumerate(spec):
        me = bpy.data.meshes.new(f'ext_cloud{i}')
        me.from_pydata([(-w / 2, 0, -h * 0.4), (w / 2, 0, -h * 0.4), (w / 2, 0, h * 0.6), (-w / 2, 0, h * 0.6)], [], [(0, 1, 2, 3)])
        uv = me.uv_layers.new(name='UVMap')
        for li, (a, bb) in zip(range(4), ((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[li].uv = (a, bb)
        me.materials.append(E.cloud_mat(i, fps, nf))
        x, y = bear(b, R - 25); phi = math.degrees(math.atan2(y, x))
        sp = rnd.uniform(2.4, 3.4); dx, dy = sp * T * wx, sp * T * wy        # centred on its spot so it stays inside the clip
        o = V.obj(f'ext_cloud{i}', me, (x - dx / 2, y - dy / 2, z), phi - 90)
        o.visible_shadow = False; o.visible_diffuse = False
        o.keyframe_insert('location', frame=1)
        o.location.x += dx; o.location.y += dy; o.keyframe_insert('location', frame=nf); linearize(o)


# ---------------------------------------------------------------- entry point
def apply(ctx):
    fps, nf = ctx.get('fps', 24), ctx.get('frames', 1075)
    E.FRAMES = (fps, nf)
    E.sky_settings()
    E.COL = util.coll('Exterior')
    gz = ctx['spec'].get('ground_z', -45.0)
    E.ROOT = bpy.data.objects.new('ext_root', None); E.COL.objects.link(E.ROOT)
    E.ROOT.location = (12.1, 7.962, gz); E.ROOT.rotation_euler = (0, 0, math.radians(90))
    util.hide('ground')
    saved = V.EYE, V.CP                  # exterior_v1208 helpers read these module globals; restored below
    ground(fps, nf)
    streets()
    car_parks()
    piers()
    ship()
    marina()
    trees()
    city()
    far_bay()
    vehicles(fps, nf)
    people(fps, nf)
    boats(fps, nf)
    gulls(fps, nf)
    clouds(fps, nf)
    V.EYE, V.CP = saved
    bpy.context.view_layer.update()
    for o in bpy.data.objects:           # the ceiling fill panels showed as pale squares in the sky through the glass
        if o.type == 'LIGHT' and o.data.type == 'AREA' and o.name.startswith('L'):
            o.visible_glossy = False
