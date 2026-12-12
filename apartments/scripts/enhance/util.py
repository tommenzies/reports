"""Shared helpers for enhance layers. Keep this file stable: layers add their own helpers locally."""
import bpy, math
def coll(name):
    c = bpy.data.collections.get(name)
    if not c: c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    return c
def hide(*names):
    """Hide the original (build.py) objects a layer replaces, by exact name or prefix ending in '*'."""
    for n in names:
        objs = [o for o in bpy.data.objects if o.name.startswith(n[:-1])] if n.endswith('*') else [bpy.data.objects.get(n)]
        for o in objs:
            if o: o.hide_render = True; o.hide_viewport = True
def local(cx, cy, rot, dx, dy):
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot)); return cx + dx*c - dy*s, cy + dx*s + dy*c
def put(o, c):
    for u in list(o.users_collection): u.objects.unlink(o)
    c.objects.link(o); return o
