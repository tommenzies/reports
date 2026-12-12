"""Build interactive/canyon_402_plan.html: a clickable floor plan of The Canyon #402 for the three favourite layouts,
with lengths of every wall, window, door, room and piece, a measuring tool, and a metric/imperial switch.
Geometry comes from specs/canyon_402.json, furniture from brief/faves.json (run make_faves.py first)."""
import json, math, os
os.chdir(os.path.join(os.path.dirname(__file__), '..'))
S = json.load(open('specs/canyon_402.json'))
faves = {l['key']: l for l in json.load(open('brief/faves.json'))}
ys = [p[1] for f in S['floors'] for p in f['poly']]; Y0 = max(ys) + 0.3
X0 = min(p[0] for f in S['floors'] for p in f['poly']) - 0.3
def P(x, y): return [round((x - X0) * 100, 1), round((Y0 - y) * 100, 1)]   # metres, y up -> cm, y down
def rect(cx, cy, w, d, rot):
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return [P(cx + dx * c - dy * s, cy + dx * s + dy * c) for dx, dy in ((-w/2, -d/2), (w/2, -d/2), (w/2, d/2), (-w/2, d/2))]

walls = [[P(*p) for p in w] for w in S['walls']]
edges = []
for w in S['walls']:
    for i in range(len(w)):
        a, b = w[i], w[(i + 1) % len(w)]; L = math.dist(a, b)
        if L >= 0.25: edges.append(dict(a=P(*a), b=P(*b), m=round(L, 3)))
wins = [dict(a=P(*w['a']), b=P(*w['b']), m=round(math.dist(w['a'], w['b']), 3), sill=w['sill'], head=w['head']) for w in S['windows']]
doors = []
for d in S['doors']:
    a, b = d['a'], d['b']; L = math.dist(a, b); ux, uy = (b[0]-a[0])/L, (b[1]-a[1])/L; sd = d.get('side', 1); nx, ny = -uy*sd, ux*sd
    if d.get('type') == 'slider':
        path = [P(a[0]+nx*0.05, a[1]+ny*0.05), P(b[0]+nx*0.05, b[1]+ny*0.05)]
    else:
        h, o = (a, b) if d.get('hinge', 'a') == 'a' else (b, a)
        a0 = math.atan2(o[1]-h[1], o[0]-h[0]); a1 = math.atan2(ny, nx); da = (a1 - a0 + math.pi) % (2*math.pi) - math.pi
        path = [P(*h)] + [P(h[0]+L*math.cos(a0+da*t/12), h[1]+L*math.sin(a0+da*t/12)) for t in range(13)] + [P(*h)]
    doors.append(dict(p=path, m=round(L, 3), label=d.get('label', 'Door'), slider=d.get('type') == 'slider'))
NAMES = {'range': 'Range', 'fridge_tall': 'Fridge', 'sink': 'Sink', 'wd': 'Washer/dryer', 'tub': 'Bath', 'shower_base': 'Shower',
         'pantry_shelves': 'Pantry shelves', 'k_base': 'Kitchen counter', 'mech_unit': 'Mechanical unit', 'vanity_dbl': 'Double vanity'}
boxes, column = [], None
for b in S['boxes']:
    if b['name'].endswith(('_toe', '_splash', '_upper', '_top', 'hood', 'hood_mw', '_tank', 'glass')) or 'shelf' in b['name'] and b['name'] != 'pantry_shelves': continue
    if b.get('shape') == 'cyl': column = dict(c=P(b['x'], b['y']), r=b['w']*50, m=b['w']); continue
    boxes.append(dict(p=rect(b['x'], b['y'], b['w'], b['d'], 0), w=b['w'], d=b['d'], label=NAMES.get(b['name'], b['name'].replace('_', ' ').capitalize())))
rooms = []
for r in S['rooms']:
    ft = None
    if r.get('dims'):
        import re; v = [int(a)*0.3048 + int(c)*0.0254 for a, c in re.findall(r"(\d+)'(\d+)", r['dims'])]; ft = v
    rooms.append(dict(name=r['name'], at=P(*r['at']), dims=ft, small=bool(r.get('small'))))

SRC = {'togo': 'Ligne Roset catalogue size', 'bed': 'UK super king frame', 'tv_wall': '55-inch screen',
       'bookcase': 'estimated from your photo', 'cabinet': 'estimated from your photo', 'media_console': 'estimated from your photo',
       'pet_bed': 'estimated from your photo', 'rug': 'estimated from your photo', 'tallboy': 'assumed (not pictured)'}
H = {'bed': 1.15, 'nightstand': 0.6, 'sofa': 0.85, 'desk': 0.75, 'office_chair': 1.0, 'glass_table': 0.75, 'chair': 0.9, 'togo': 0.7}
KIND = {'togo': 'togo', 'bookcase': 'own', 'cabinet': 'own', 'media_console': 'own', 'tallboy': 'own', 'pet_bed': 'own', 'rug': 'rug', 'tv_wall': 'tv'}
COMMON_DIMS = [('Living room width', (7.331, 4.2), (14.31, 4.2)), ('Bedroom 2 wall, living side', (7.27, 4.174), (7.27, 7.529)),
               ('Kitchen counter to TV wall', (10.4, 2.88), (10.4, 6.865)), ('Bed foot to tallboy', (2.365, 6.56), (2.897, 6.56)),
               ('Bed to window', (2.0, 8.41), (2.0, 9.12)), ('Wardrobe to bed', (2.2, 5.223), (2.2, 6.49))]
EXTRA_DIMS = {'sketch': [('Dining table to TV wall', (11.2, 5.955), (11.2, 6.69)), ('Sofa to dining table', (9.666, 5.25), (10.65, 5.25)),
                         ('Kitchen counter to table', (11.31, 2.88), (11.31, 5.145))],
              'fableB': [('Media console to footstool', (7.731, 5.9), (8.5, 5.9)), ('Bookcase to Togo', (7.681, 4.6), (8.29, 4.6))],
              'astraA': [('Footstool to media console', (10.57, 5.85), (10.57, 6.37)), ('Bookcase to dining chair', (7.681, 4.95), (8.475, 4.95))]}
NAMES_L = {'sketch': 'Option 3 · your sketch', 'fableB': 'Fable B', 'astraA': 'Astra A'}
layouts = {}
for k in ('sketch', 'fableB', 'astraA'):
    fs = []
    for f in faves[k]['furniture']:
        t = f['type']; it = dict(label=f['label'], t=t, k=KIND.get(t, 'std'), w=f['w'], d=f['d'], h=f.get('h', H.get(t)), src=SRC.get(t, 'assumed size'))
        if f.get('round'): it['c'] = P(f['x'], f['y']); it['r'] = f['w'] * 50
        else: it['p'] = rect(f['x'], f['y'], f['w'], max(f['d'], 0.06), f.get('rot', 0))
        if t == 'tv_wall': it['label'] = '55" TV'; it['h'] = 0.68
        fs.append(it)
    dims = [dict(n=n, a=P(*a), b=P(*b), m=round(math.dist(a, b), 3)) for n, a, b in COMMON_DIMS + EXTRA_DIMS[k]]
    layouts[k] = dict(name=NAMES_L[k], title=faves[k]['name'], furn=fs, dims=dims)
xs = [p[0] for w in walls for p in w]; yy = [p[1] for w in walls for p in w]
data = dict(walls=walls, floors=[dict(p=[P(*q) for q in f['poly']], tile=f.get('mat') == 'tile') for f in S['floors']], edges=edges, wins=wins,
            doors=doors, boxes=boxes, column=column, rooms=rooms, layouts=layouts, vb=[min(xs)-40, min(yy)-40, max(xs)-min(xs)+80, max(yy)-min(yy)+80])
html = open('interactive/template.html').read().replace('/*DATA*/null', json.dumps(data, separators=(',', ':')))
open('interactive/canyon_402_plan.html', 'w').write(html); print('wrote interactive/canyon_402_plan.html', len(html)//1024, 'KB')
