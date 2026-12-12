"""Render a spec's camera views with detail layers, one still.py run per view.
usage: python render_views.py specs/faves/x.json renders/faves/x.blend outdir [--mods a,b] [--res 1600x1000] [--samples 64] [--views a,b] [--threads 4]"""
import json, os, subprocess, sys
a = sys.argv[1:]; spec_p, blend, out = a[0], a[1], a[2]
opt = lambda k, d: a[a.index(k) + 1] if k in a else d
spec = json.load(open(spec_p)); want = opt('--views', '')
os.makedirs(out, exist_ok=True)
for v in spec['views']:
    if v.get('top') or (want and v['name'] not in want.split(',')): continue
    dst = os.path.join(out, f"{spec['name']}_{v['name']}.png")
    cmd = [sys.executable, '-B', os.path.join(os.path.dirname(__file__), 'enhance', 'still.py'), blend, dst, '--spec', spec_p,
           '--mods', opt('--mods', 'arch,exterior,kitchen,togo,furniture,decor'),
           '--pos', ','.join(map(str, v['pos'])), '--look', ','.join(map(str, v['look'])), '--lens', str(v.get('lens', 16)),
           '--res', opt('--res', '1600x1000'), '--samples', opt('--samples', '64'), '--threads', opt('--threads', '4'),
           '--frame', opt('--frame', '1')]
    print(v['name'], flush=True); subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
