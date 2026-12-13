"""Test still of a built scene with enhance layers.
usage: python still.py scene.blend out.png [--spec specs/faves/x.json] [--path walkpath_module] --mods a,b --pos x,y,z --look x,y,z [--lens 17] [--res 640x360]
       [--samples 16] [--frame 1] [--threads 1] [--walk F]   (--walk F: use the walkthrough camera at frame F)"""
import bpy, sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
opt = lambda k, d: a[a.index(k) + 1] if k in a else d
bpy.ops.wm.open_mainfile(filepath=a[0])
import json, importlib
spec = json.load(open(opt('--spec', os.path.join(os.path.dirname(__file__), '..', '..', 'specs', 'faves', 'canyon_402_sketch.json'))))
from enhance import unit_of
walkpath = importlib.import_module(opt('--path', 'walkpath_' + unit_of(spec) if unit_of(spec) else 'walkpath')); walkpath.close_doors(spec)
ctx = {'spec': spec, 'fps': 24, 'frames': int(opt('--nframes', walkpath.N))}
from enhance import apply_all
mods = [m for m in opt('--mods', '').split(',') if m]
apply_all(mods, ctx)
sc = bpy.context.scene
for c in bpy.data.collections:
    if c.name.startswith('Ceiling'): c.hide_render = False
if '--walk' in a:
    cam = walkpath.camera(sc, int(opt('--walk', 1)))
else:
    cd = bpy.data.cameras.new('t'); cam = bpy.data.objects.new('t', cd); sc.collection.objects.link(cam)
    cd.lens = float(opt('--lens', 17)); cd.clip_start = 0.05; cd.sensor_width = 36
    cam.location = tuple(map(float, opt('--pos', '9,3.6,1.6').split(',')))
    cam.rotation_euler = (Vector(tuple(map(float, opt('--look', '9,6,1.2').split(',')))) - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.camera = cam; sc.frame_set(int(opt('--frame', opt('--walk', 1))))
rx, ry = map(int, opt('--res', '640x360').split('x'))
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = rx, ry, 100
sc.cycles.samples = int(opt('--samples', 16)); sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6
from enhance import use_gpu
print('device', ('CPU' if '--cpu' in sys.argv else use_gpu(sc)) or 'CPU', flush=True)
sc.render.threads_mode = 'FIXED'; sc.render.threads = int(opt('--threads', 1))
sc.render.filepath = os.path.abspath(a[1]); bpy.ops.render.render(write_still=True); print('wrote', a[1])
