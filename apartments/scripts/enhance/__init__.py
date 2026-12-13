"""Detail layers applied on top of a built .blend (see build.py). Each module defines
apply(ctx) and adds objects to its own collection; ctx is a dict:
  spec   - the layout spec (dict, as in specs/faves/*.json)
  fps    - frames per second of the animation (24)
  frames - number of frames (animated layers keyframe over 1..frames)
Usage: from enhance import apply_all; apply_all(['kitchen','togo'], ctx)"""
import importlib
ORDER = ['arch', 'exterior', 'kitchen', 'togo', 'furniture', 'decor']
def unit_of(spec):
    """Unit key for unit-specific layers: a layer 'kitchen' runs enhance/kitchen_<unit>.py when that file exists."""
    name = spec.get('name', '')
    return next((u for p, u in (('verde_1208', 'v1208'), ('verde_1505', 'v1505')) if name.startswith(p)), '')
def apply_all(names, ctx):
    import importlib.util
    u = ctx.setdefault('unit', unit_of(ctx['spec']))
    for n in sorted(names, key=lambda n: ORDER.index(n) if n in ORDER else 99):
        m = f'enhance.{n}_{u}' if u and importlib.util.find_spec(f'enhance.{n}_{u}') else f'enhance.{n}'
        importlib.import_module(m).apply(ctx); print('enhance:', m, flush=True)


def use_gpu(scene):
    """Render on the GPU when one exists (Metal on Apple Silicon, OptiX/CUDA/HIP elsewhere); returns its kind, or None for CPU."""
    import bpy
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
    except KeyError:
        return None
    for kind in ('METAL', 'OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.get_devices()
        if any(d.type == kind for d in prefs.devices):
            for d in prefs.devices: d.use = d.type == kind
            scene.cycles.device = 'GPU'
            return kind
    return None
