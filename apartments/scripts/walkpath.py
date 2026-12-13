"""Canyon #402 walkthrough path: front door, up the hall, along the kitchen into the middle of the living room; a slow look
round (east end and desk, kitchen, hall, Togo and the ballpark windows, TV and dining); then round the north side of the
footstool to the Togo's west settee and sit, facing the kitchen.
camera(scene, frame=None) adds the 'walk' camera keyframed over all frames; pose(f) gives (x, y, z, yaw, pitch) at frame f."""
import math
FPS = 24
PTS = [(5.43, 0.55), (5.46, 1.6), (5.50, 2.55), (5.62, 3.38), (6.05, 3.66), (6.6, 3.69), (7.9, 3.62), (9.0, 3.55), (9.75, 3.72),
       (10.25, 4.25)]
SPEED, EYE, HOLD0, LEAD, LOOK = 0.85, 1.62, 1.0, 1.4, 3.2
PAN, PAN_DIR = 13.0, -1         # look round the living room, clockwise from the dining table round to the Togo
PTS2 = [(10.25, 4.25), (9.95, 4.95), (9.85, 6.3), (9.3, 6.55), (8.6, 6.55), (8.25, 6.2)]   # north of the footstool to the west settee
SPEED2, SIT, HOLD2, PRETURN = 0.6, 2.6, 3.6, 0.6   # PRETURN: share of the turn to the kitchen made while walking
SEAT, SEAT_EYE, SEAT_YAW = (7.65, 5.85), 1.10, math.radians(-42)   # seated on the west settee, facing south-east to the kitchen
def cr(p0, p1, p2, p3, t):
    return tuple(0.5 * ((2*b) + (-a + c)*t + (2*a - 5*b + 4*c - d)*t*t + (-a + 3*b - 3*c + d)*t**3) for a, b, c, d in zip(p0, p1, p2, p3))
def build(pts):
    P = [pts[0]] + pts + [pts[-1]]
    dense = [cr(P[i], P[i+1], P[i+2], P[i+3], k/40) for i in range(len(pts) - 1) for k in range(40)] + [pts[-1]]
    cum = [0.0]
    for a, b in zip(dense, dense[1:]): cum.append(cum[-1] + math.dist(a, b))
    def at(s):
        s = max(0, min(cum[-1], s)); i = max(0, next((j for j, c in enumerate(cum) if c >= s), len(cum) - 1) - 1)
        t = (s - cum[i]) / max(1e-9, cum[i+1] - cum[i]); a, b = dense[i], dense[i+1]
        return (a[0] + (b[0]-a[0])*t, a[1] + (b[1]-a[1])*t)
    return dense, cum, cum[-1], at
dense, cum, LEN, at = build(PTS)
_, _, LEN2, at2 = build(PTS2)
smooth = lambda x: x*x*(3 - 2*x)
def ease(u, e=0.12):
    u = max(0, min(1, u))
    return (u*u/(2*e*(1-e))) if u < e else (1 - (1-u)**2/(2*e*(1-e))) if u > 1-e else (u - e/2)/(1-e)
WALK = LEN / SPEED + 1.2
WALK2 = LEN2 / SPEED2 + 1.0
def s_of(t): return LEN * ease(t / WALK)
def wrap(a): return (a + math.pi) % (2*math.pi) - math.pi
def look(s):                        # short look-ahead up the hall and round the corner, longer once in the open
    return 1.7 + (LOOK - 1.7) * smooth(max(0, min(1, (s - 4.2) / 2.5)))
def heading(s):
    p, q = at(s), at(s + look(s))
    if math.dist(p, q) < 0.05: p, q = at(s - 1.0), at(s)
    return math.atan2(q[1]-p[1], q[0]-p[0])
def glance(s):
    return math.radians(38) * math.exp(-((s - 5.2)/0.95)**2)   # a glance left to the Togo and the ballpark windows at x ~7.9
def heading2(s, ahead=0.8):
    p, q = at2(s), at2(s + ahead)
    if math.dist(p, q) < 0.05: p, q = at2(s - 0.5), at2(s)
    return math.atan2(q[1]-p[1], q[0]-p[0])
T1 = HOLD0 + WALK - LEAD                  # the look round starts as the walk slows
T2 = T1 + PAN                             # off round the footstool
T3 = T2 + WALK2                           # sit down
TOTAL = T3 + SIT + HOLD2; N = int(TOTAL * FPS)
def lens(t):                              # widen to 14 mm for the look round, back to 17 mm for the walk to the Togo
    w = smooth(max(0, min(1, (t - T1) / 1.5))) * (1 - smooth(max(0, min(1, (t - T2 + 0.5) / 1.5))))
    return 17 - 3 * w
def poses():
    out, prev = [], None
    y0 = heading(s_of(WALK - LEAD)); yp = y0 + PAN_DIR * ((PAN_DIR * (heading2(0) - y0)) % (2*math.pi))   # ending on the way to the Togo
    for f in range(N):
        t = f / FPS
        pitch = math.radians(-6)
        if t < T2:                        # hall walk, then the look round on the spot
            tw = min(max(t - HOLD0, 0), WALK); s = s_of(tw); x, y = at(s); z = EYE
            if 0 < t - HOLD0 < WALK: z += 0.012 * math.sin(2*math.pi*1.8*tw) * smooth(min(1, tw, WALK - tw))
            yaw = heading(min(s, s_of(WALK - LEAD))) + glance(s)
            if t > T1:
                u = (t - T1) / PAN; yaw = y0 + (yp - y0) * smooth(min(1, u)); pitch = math.radians(-6 + 3 * math.sin(math.pi * min(1, u)))
        elif t < T3:                      # round the footstool to the west settee
            tw = t - T2; s = LEN2 * ease(tw / WALK2); x, y = at2(s); z = EYE + 0.012 * math.sin(2*math.pi*1.8*tw) * smooth(min(1, tw, WALK2 - tw))
            k = PRETURN * smooth(max(0, min(1, (tw / WALK2 - 0.55) / 0.45)))   # start turning to the kitchen on the approach
            yaw = heading2(s) + wrap(SEAT_YAW - heading2(s)) * k
        else:                             # turn to face the kitchen and sit (the shorter way round)
            u = smooth(min(1, (t - T3) / SIT)); e = at2(LEN2); h = heading2(LEN2)
            x, y = e[0] + (SEAT[0] - e[0]) * u, e[1] + (SEAT[1] - e[1]) * u
            z = EYE + (SEAT_EYE - EYE) * smooth(min(1, max(0, (t - T3 - 0.4) / (SIT - 0.4))))
            yaw = h + wrap(SEAT_YAW - h) * (PRETURN + (1 - PRETURN) * u); pitch = math.radians(-6 + 3 * u)
        if prev is not None: yaw = prev + wrap(yaw - prev)
        prev = yaw
        out.append((x, y, z, yaw, pitch))
    return out
def close_doors(spec):
    """Close the doors that swing across the route (front door, W/D, coat, pantry, entry-hall bath)."""
    import bpy
    mat = bpy.data.materials.get('door')
    for i in (0, 1, 2, 3, 4):
        o = bpy.data.objects.get(f'door{i}_leaf')
        if o: o.hide_render = True
        a, b = spec['doors'][i]['a'], spec['doors'][i]['b']; L = math.dist(a, b)
        bpy.ops.mesh.primitive_cube_add(size=1, location=((a[0]+b[0])/2, (a[1]+b[1])/2, 1.2), rotation=(0, 0, math.atan2(b[1]-a[1], b[0]-a[0])))
        d = bpy.context.active_object; d.scale = (L - 0.01, 0.045, 2.40); d.data.materials.append(mat); d.name = f'door{i}_shut'
def camera(sc, frame=None):
    import bpy
    cd = bpy.data.cameras.new('walk'); cd.lens = 17; cd.clip_start = 0.05; cd.sensor_width = 36
    cam = bpy.data.objects.new('walk', cd); sc.collection.objects.link(cam); sc.camera = cam
    for f, (x, y, z, yaw, pitch) in enumerate(poses()):
        if frame is not None and f + 1 != frame: continue
        cam.location = (x, y, z); cam.rotation_euler = (math.pi/2 + pitch, 0, yaw - math.pi/2); cd.lens = lens(f / FPS)
        cam.keyframe_insert('location', frame=f + 1); cam.keyframe_insert('rotation_euler', frame=f + 1); cd.keyframe_insert('lens', frame=f + 1)
    return cam
if __name__ == '__main__':
    print(f'path {LEN + LEN2:.1f} m, {TOTAL:.1f} s, {N} frames')
    for f, (x, y, z, yaw, p) in enumerate(poses()):
        if f % 12 == 0: print(f + 1, f'{x:.2f},{y:.2f}', f'yaw {math.degrees(yaw):.0f}')
