"""Walkthrough video: in at the front door, up the hall, along the kitchen, to the east end, then turn round.
usage: python walkthrough.py scene.blend outdir [--fps 24] [--res 1280x720] [--samples 16] [--frames a-b]
Writes PNG frames to outdir; stitch with ffmpeg."""
import bpy, math, sys, os
args = sys.argv[1:]; blend, out = args[0], args[1]
opt = lambda k, d: args[args.index(k) + 1] if k in args else d
FPS = int(opt('--fps', 24)); RX, RY = map(int, opt('--res', '1280x720').split('x')); SAMPLES = int(opt('--samples', 16))
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene
# close the doors that swing across the route (W/D, coat, entry-hall bath, pantry): hide the open leaf, add a shut one
import json
spec = json.load(open(os.path.join(os.path.dirname(__file__), '..', 'specs', 'faves', 'canyon_402_sketch.json')))
mat = bpy.data.materials.get('door')
for i in (1, 2, 3, 4):
    o = bpy.data.objects.get(f'door{i}_leaf')
    if o: o.hide_render = True
    a, b = spec['doors'][i]['a'], spec['doors'][i]['b']; L = math.dist(a, b)
    bpy.ops.mesh.primitive_cube_add(size=1, location=((a[0]+b[0])/2, (a[1]+b[1])/2, 1.2), rotation=(0, 0, math.atan2(b[1]-a[1], b[0]-a[0])))
    d = bpy.context.active_object; d.scale = (L - 0.01, 0.045, 2.40); d.data.materials.append(mat); d.name = f'door{i}_shut'

# ---- path (metres, plan coordinates) and pacing
PTS = [(5.43, 0.55), (5.47, 1.6), (5.52, 2.5), (5.78, 3.45), (6.6, 3.68), (7.9, 3.62), (9.0, 3.55), (10.2, 3.57),
       (11.4, 3.72), (12.3, 3.92), (12.85, 4.02)]
SPEED, EYE, HOLD0, TURN, HOLD1 = 0.85, 1.62, 1.0, 4.5, 1.6
END_YAW = math.radians(163)    # final view: west across the room to the Togo and the ballpark windows    # m/s, eye height, seconds
def cr(p0, p1, p2, p3, t):   # centripetal-ish Catmull-Rom (uniform is fine at these spacings)
    return tuple(0.5 * ((2*b) + (-a + c)*t + (2*a - 5*b + 4*c - d)*t*t + (-a + 3*b - 3*c + d)*t**3) for a, b, c, d in zip(p0, p1, p2, p3))
P = [PTS[0]] + PTS + [PTS[-1]]
dense = [cr(P[i], P[i+1], P[i+2], P[i+3], k/40) for i in range(len(PTS) - 1) for k in range(40)] + [PTS[-1]]
cum = [0.0]
for a, b in zip(dense, dense[1:]): cum.append(cum[-1] + math.dist(a, b))
LEN = cum[-1]
def at(s):   # point at arc length s
    s = max(0, min(LEN, s)); i = max(0, next((j for j, c in enumerate(cum) if c >= s), len(cum) - 1) - 1)
    t = (s - cum[i]) / max(1e-9, cum[i+1] - cum[i]); a, b = dense[i], dense[i+1]
    return (a[0] + (b[0]-a[0])*t, a[1] + (b[1]-a[1])*t)
smooth = lambda x: x*x*(3 - 2*x)
WALK = LEN / SPEED + 1.2            # the 1.2 s pays for easing in and out of the walk
def s_of(t):                        # arc length at walking time t, with eased start and stop
    u = max(0, min(1, t / WALK)); e = 0.12
    v = (u*u/(2*e*(1-e))) if u < e else (1 - (1-u)**2/(2*e*(1-e))) if u > 1-e else (u - e/2)/(1-e)
    return LEN * v
def wrap(a): return (a + math.pi) % (2*math.pi) - math.pi
def heading(s):                     # look along the path a little ahead
    p, q = at(s), at(s + 3.2)
    if math.dist(p, q) < 0.05: p, q = at(s - 1.0), at(s)
    return math.atan2(q[1]-p[1], q[0]-p[0])
def glance(s):                      # turn the head towards the ballpark windows on entering the living room
    g = lambda c, w: math.exp(-((s - c)/w)**2)
    return math.radians(40) * g(LEN*0.62, 1.1)
LEAD = 1.6                          # the turn starts while still slowing to a stop
T1 = HOLD0 + WALK - LEAD; TOTAL = T1 + TURN + HOLD1; N = int(TOTAL * FPS)
cam_d = bpy.data.cameras.new('walk'); cam_d.lens = 17; cam_d.clip_start = 0.05; cam_d.sensor_width = 36
cam = bpy.data.objects.new('walk', cam_d); sc.collection.objects.link(cam); sc.camera = cam
prev = None
for f in range(N):
    t = f / FPS
    tw = min(max(t - HOLD0, 0), WALK); s = s_of(tw)
    bob = 0.012 * math.sin(2*math.pi*1.8*tw) * smooth(min(1, tw, WALK - tw)) if 0 < t - HOLD0 < WALK else 0
    yaw = heading(min(s, s_of(WALK - LEAD))) + glance(s)
    if t > T1:   # turn left, past the windows, to face the Togo
        y0 = heading(s_of(WALK - LEAD)); u = min(1, (t - T1) / TURN); yaw = y0 + ((END_YAW - y0) % (2*math.pi)) * smooth(u)
    if prev is not None: yaw = prev + wrap(yaw - prev)
    prev = yaw
    x, y = at(s); pitch = math.radians(-6 + 3 * (t > HOLD0 + WALK))
    cam.location = (x, y, EYE + bob); cam.rotation_euler = (math.pi/2 + pitch, 0, yaw - math.pi/2)
    cam.keyframe_insert('location', frame=f + 1); cam.keyframe_insert('rotation_euler', frame=f + 1)
for fc in (cam.animation_data.action.fcurves if hasattr(cam.animation_data.action, 'fcurves') else []):
    for k in fc.keyframe_points: k.interpolation = 'LINEAR'
fr = opt('--frames', f'1-{N}').split('-'); sc.frame_start, sc.frame_end = int(fr[0]), int(fr[1]); sc.frame_step = int(opt('--step', 1)); sc.render.fps = FPS
for c in bpy.data.collections:
    if c.name.startswith('Ceiling'): c.hide_render = False
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = RX, RY, 100
sc.cycles.samples = SAMPLES; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.05
sc.cycles.use_denoising = True; sc.render.use_persistent_data = True; sc.cycles.max_bounces = 6
sc.render.image_settings.file_format = 'PNG'; sc.render.filepath = os.path.join(out, 'f_')
print(f'path {LEN:.1f} m, {TOTAL:.1f} s, {N} frames', flush=True)
bpy.ops.render.render(animation=True)
