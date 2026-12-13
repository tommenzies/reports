"""Walkthrough video: in at the front door, up the hall, along the kitchen, to the east end, then turn round.
usage: python walkthrough.py scene.blend outdir [--spec specs/faves/x.json] [--path walkpath_module] [--res 1280x720] [--samples 16] [--frames a-b] [--step n] [--mods a,b] [--cpu]
Writes PNG frames to outdir; stitch with ffmpeg. Camera path lives in walkpath.py; detail layers in enhance/."""
import bpy, math, sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib
args = sys.argv[1:]; blend, out = args[0], args[1]
opt = lambda k, d: args[args.index(k) + 1] if k in args else d
RX, RY = map(int, opt('--res', '1280x720').split('x')); SAMPLES = int(opt('--samples', 16))
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene
spec = json.load(open(opt('--spec', os.path.join(os.path.dirname(__file__), '..', 'specs', 'faves', 'canyon_402_sketch.json'))))
from enhance import apply_all, unit_of
walkpath = importlib.import_module(opt('--path', 'walkpath_' + unit_of(spec) if unit_of(spec) else 'walkpath'))
walkpath.close_doors(spec)
apply_all([m for m in opt('--mods', '').split(',') if m], {'spec': spec, 'fps': walkpath.FPS, 'frames': walkpath.N})
cam = walkpath.camera(sc)
for fc in (cam.animation_data.action.fcurves if hasattr(cam.animation_data.action, 'fcurves') else []):
    for k in fc.keyframe_points: k.interpolation = 'LINEAR'
fr = opt('--frames', f'1-{walkpath.N}').split('-'); sc.frame_start, sc.frame_end = int(fr[0]), int(fr[1])
sc.frame_step = int(opt('--step', 1)); sc.render.fps = walkpath.FPS
for c in bpy.data.collections:
    if c.name.startswith('Ceiling'): c.hide_render = False
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = RX, RY, 100
sc.cycles.samples = SAMPLES; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.05
sc.cycles.use_denoising = True; sc.render.use_persistent_data = True; sc.cycles.max_bounces = 6
from enhance import use_gpu
print('device', ('CPU' if '--cpu' in sys.argv else use_gpu(sc)) or 'CPU', flush=True)
sc.render.image_settings.file_format = 'PNG'; sc.render.filepath = os.path.join(out, 'f_')
print(f'path {walkpath.LEN:.1f} m, {walkpath.TOTAL:.1f} s, {walkpath.N} frames', flush=True)
bpy.ops.render.render(animation=True)
