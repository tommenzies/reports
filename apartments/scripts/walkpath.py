"""Walkthrough camera path: front door, up the hall, along the kitchen to the east end, then a turn to face the Togo.
camera(scene, frame=None) adds the 'walk' camera keyframed over all frames; pose(f) gives (x, y, z, yaw, pitch) at frame f."""
import math
FPS = 24
PTS = [(5.43, 0.55), (5.46, 1.6), (5.50, 2.55), (5.62, 3.38), (6.05, 3.66), (6.6, 3.69), (7.9, 3.62), (9.0, 3.55), (10.2, 3.57),
       (11.4, 3.72), (12.3, 3.92), (12.85, 4.02)]
SPEED, EYE, HOLD0, TURN, HOLD1, LEAD, LOOK = 0.85, 1.62, 1.0, 4.5, 1.6, 1.6, 3.2
END_YAW = math.radians(163)     # final view: west across the room to the Togo and the ballpark windows
def cr(p0, p1, p2, p3, t):
    return tuple(0.5 * ((2*b) + (-a + c)*t + (2*a - 5*b + 4*c - d)*t*t + (-a + 3*b - 3*c + d)*t**3) for a, b, c, d in zip(p0, p1, p2, p3))
P = [PTS[0]] + PTS + [PTS[-1]]
dense = [cr(P[i], P[i+1], P[i+2], P[i+3], k/40) for i in range(len(PTS) - 1) for k in range(40)] + [PTS[-1]]
cum = [0.0]
for a, b in zip(dense, dense[1:]): cum.append(cum[-1] + math.dist(a, b))
LEN = cum[-1]
def at(s):
    s = max(0, min(LEN, s)); i = max(0, next((j for j, c in enumerate(cum) if c >= s), len(cum) - 1) - 1)
    t = (s - cum[i]) / max(1e-9, cum[i+1] - cum[i]); a, b = dense[i], dense[i+1]
    return (a[0] + (b[0]-a[0])*t, a[1] + (b[1]-a[1])*t)
smooth = lambda x: x*x*(3 - 2*x)
WALK = LEN / SPEED + 1.2
def s_of(t):
    u = max(0, min(1, t / WALK)); e = 0.12
    v = (u*u/(2*e*(1-e))) if u < e else (1 - (1-u)**2/(2*e*(1-e))) if u > 1-e else (u - e/2)/(1-e)
    return LEN * v
def wrap(a): return (a + math.pi) % (2*math.pi) - math.pi
def look(s):                        # short look-ahead up the hall and round the corner, longer once in the open
    return 1.7 + (LOOK - 1.7) * smooth(max(0, min(1, (s - 4.2) / 2.5)))
def heading(s):
    p, q = at(s), at(s + look(s))
    if math.dist(p, q) < 0.05: p, q = at(s - 1.0), at(s)
    return math.atan2(q[1]-p[1], q[0]-p[0])
def glance(s):
    return math.radians(38) * math.exp(-((s - 5.2)/0.95)**2)   # at x ~7.9, before the floor lamp
T1 = HOLD0 + WALK - LEAD; TOTAL = T1 + TURN + HOLD1; N = int(TOTAL * FPS)
def poses():
    out, prev = [], None
    for f in range(N):
        t = f / FPS
        tw = min(max(t - HOLD0, 0), WALK); s = s_of(tw)
        bob = 0.012 * math.sin(2*math.pi*1.8*tw) * smooth(min(1, tw, WALK - tw)) if 0 < t - HOLD0 < WALK else 0
        yaw = heading(min(s, s_of(WALK - LEAD))) + glance(s)
        if t > T1:
            y0 = heading(s_of(WALK - LEAD)); u = min(1, (t - T1) / TURN); yaw = y0 + ((END_YAW - y0) % (2*math.pi)) * smooth(u)
        if prev is not None: yaw = prev + wrap(yaw - prev)
        prev = yaw
        x, y = at(s); pitch = math.radians(-6 + 3 * (t > HOLD0 + WALK))
        out.append((x, y, EYE + bob, yaw, pitch))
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
        cam.location = (x, y, z); cam.rotation_euler = (math.pi/2 + pitch, 0, yaw - math.pi/2)
        cam.keyframe_insert('location', frame=f + 1); cam.keyframe_insert('rotation_euler', frame=f + 1)
    return cam
if __name__ == '__main__':
    print(f'path {LEN:.1f} m, {TOTAL:.1f} s, {N} frames')
    for f, (x, y, z, yaw, p) in enumerate(poses()):
        if f % 12 == 0: print(f + 1, f'{x:.2f},{y:.2f}', f'yaw {math.degrees(yaw):.0f}')
