"""The two favourite Canyon #402 layouts (Fable B, Astra A) plus the pieces from the current flat.
Writes brief/faves.json, then checks and draws them to alt/fave_*.png.
Sizes of the new pieces are estimated from photos; replace with tape-measure figures when you have them."""
import json, copy, re, subprocess, sys, os
os.chdir(os.path.join(os.path.dirname(__file__), '..'))
PY = sys.executable
fable = {l['name'][0]: l for l in json.load(open('brief/fable_layouts.json')) if l['unit'] == 'canyon_402'}
txt = open('brief/astra_layouts.md').read()
astra = [json.loads(m) for m in re.findall(r'```json\s*(\{.*?\})\s*```', txt, re.S) if '"canyon_402"' in m]

# estimated sizes (m) — from photos
BOOKCASE = dict(w=0.90, d=0.35, h=1.80)   # mango shelving, herringbone doors below
CABINET  = dict(w=0.80, d=0.40, h=1.00)   # two-door herringbone cabinet
CONSOLE  = dict(w=1.50, d=0.40, h=0.50)   # slatted media console
TALLBOY  = dict(w=0.80, d=0.45, h=1.20)   # not pictured; typical size
RUG      = dict(w=2.44, d=1.52)           # 8x5 ft wool rug
PET      = dict(w=0.60, d=0.60, h=0.20, round=True)

def P(t, label, x, y, rot=0, **kw): return dict(type=t, label=label, x=x, y=y, rot=rot, **kw)

def bedroom(furn):
    """Shift the bed 21 cm north so the tallboy clears its foot; add the tallboy by the bedroom entrance."""
    for f in furn:
        if f['type'] == 'bed': f['y'] = 7.45
        if f['type'] == 'nightstand': f['y'] = 6.30 if f['y'] < 7 else 8.61
    furn.append(P('tallboy', 'Tallboy', 3.122, 6.20, -90, **TALLBOY))
    return furn

# ---- Fable B: TV on its console against the bedroom-2 wall; bookcase and cabinet flank it ----
fb = copy.deepcopy(fable['B']['furniture'])
for f in fb:
    if f['type'] == 'tv_wall': f.update(x=7.50, y=5.86, z=0.62, stand=0.5, note='55" TV\n(on console)', note_at=(8.15, 5.86))
fb = bedroom(fb) + [
    P('bookcase', 'Bookcase', 7.506, 4.63, 90, **BOOKCASE),
    P('media_console', 'Media console', 7.531, 5.86, 90, **CONSOLE),
    P('cabinet', 'Cabinet', 7.531, 7.03, 90, **CABINET),
    P('rug', 'Wool rug 8x5 ft', 8.75, 5.55, 90, **RUG),
    P('pet_bed', 'Pet bed', 13.95, 5.70, **PET),
]

# ---- Astra A: Togo faces the ballpark and the pier TV; console under the TV; storage on the west wall ----
aa = [f for f in copy.deepcopy(astra[0]['furniture']) if f['type'] not in ('sofa', 'office_chair', 'desk') or 'East' in f['label']]
aa += [copy.deepcopy(f) for f in fable['B']['furniture'] if f['label'] in ('Sleeper sofa', 'Desk 1', 'Office chair 1')]   # Astra's guest room clashed; use Fable's
for f in aa:
    if f['type'] == 'tv_wall': f.update(x=10.683, y=6.768, rot=-12.3, z=1.0, note='55" TV (mounted,\nor on console)', note_at=(10.55, 6.15))
    if f['label'] == 'Footstool': f['y'] = 5.45
    if f['type'] == 'glass_table': f['x'] = 9.05
    if f['type'] == 'chair': f['x'] = 8.70 if f['x'] < 8.6 else 9.40
aa = bedroom(aa) + [
    P('media_console', 'Media console', 10.598, 6.561, -12.3, **CONSOLE),
    P('bookcase', 'Bookcase', 7.506, 4.63, 90, **BOOKCASE),
    P('cabinet', 'Cabinet', 7.531, 7.03, 90, **CABINET),
    P('rug', 'Wool rug 8x5 ft', 10.90, 5.25, 0, **RUG),
    P('pet_bed', 'Pet bed', 13.95, 5.70, **PET),
]

# ---- Option 3, from your sketch: Togo L in the west corner facing the ballpark windows, TV mounted on the pier, dining mid-room ----
# Table moved 29 cm towards the kitchen so the north chairs clear the TV wall (77 cm from table edge to wall).
TY = 5.55
sk = [f for f in copy.deepcopy(fable['B']['furniture']) if f['type'] in ('bed', 'nightstand') or f['label'] in ('Sleeper sofa', 'Desk 1', 'Office chair 1')]
sk = bedroom(sk) + [
    P('togo', 'Togo settee (west)', 7.846, 5.96, 90, w=1.31, d=1.02, piece='settee'),
    P('togo', 'Togo corner', 7.846, 4.795, 180, w=1.02, d=1.02, piece='corner'),
    P('togo', 'Togo settee (ballpark)', 9.011, 4.795, 180, w=1.31, d=1.02, piece='settee'),
    P('togo', 'Togo footstool', 9.02, 5.84, 0, w=0.87, d=0.8, piece='footstool'),
    P('cabinet', 'Cabinet', 7.531, 7.03, 90, **CABINET),
    P('tv_wall', '55in TV', 10.683, 6.768, -12.3, w=1.22, d=0.05, z=1.0, note='55" TV\n(mounted)', note_at=(10.6, 6.25)),
    P('glass_table', 'Dining table', 11.31, TY, 0, w=1.32, d=0.81),
    *[P('chair', f'Dining chair {i+1}', cx, TY + sg * 0.5, 0 if sg > 0 else 180, w=0.45, d=0.5) for i, (cx, sg) in enumerate([(10.98, 1), (11.64, 1), (10.98, -1), (11.64, -1)])],
    P('desk', 'Desk 2 (60x24 in)', 13.41, 2.525, 180, w=1.52, d=0.61),
    P('office_chair', 'Office chair 2', 13.41, 3.2, 0, w=0.6, d=0.6),
    P('media_console', 'Media console (storage)', 14.10, 4.05, -90, kit=False, **CONSOLE),
    P('bookcase', 'Bookcase', 14.131, 5.27, -90, **BOOKCASE),
    P('rug', 'Wool rug 8x5 ft', 8.9, 5.4, 0, **RUG),
    P('pet_bed', 'Pet bed', 12.6, 6.0, **PET),
]

# ---- Option 3 + Batten: the island replaces the dining table, in line with the Togo ----
# Kitchen-facing edges of island and Togo aligned (y 4.285); centred between the Togo's east end and the pillar
# (which stands against the east wall, face at x 13.79); long axis east-west.
BW, BD, ST, TUCK = 2.134, 0.914, 0.43, 0.12
BX0 = 9.666 + (13.79 - 9.666 - BW) / 2; BX = BX0 + BW / 2; BY = 4.285 + BD / 2
bt = [copy.deepcopy(f) for f in sk if f['type'] not in ('glass_table', 'chair')] + [
    P('batten', 'Batten island', round(BX, 3), round(BY, 3), 0, w=BW, d=BD, h=0.914),
    *[P('counter_stool', f'Counter stool {i+1}', round(BX + dx, 3), round(4.285 - ST/2 + TUCK, 3), 180, w=ST, d=ST, h=0.66) for i, dx in enumerate((-0.375, 0.375))],
    *[P('counter_stool', f'Counter stool {i+3}', round(BX + dx, 3), round(4.285 + BD + ST/2 - TUCK, 3), 0, w=ST, d=ST, h=0.66) for i, dx in enumerate((-0.375, 0.375))],
]

for f in bt:
    if f['type'] == 'tv_wall': f['note_at'] = (9.95, 6.5)
    if f['type'] == 'bookcase': f.update(x=5.85, y=4.49, rot=180, label='Bookcase (bedroom 2)')

def pillar_to_wall(spec):
    """The window panoramas show the pillar tight against the east wall, not 70 cm off it as the leasing plan draws."""
    for b in spec['boxes']:
        if b['name'] == 'column': b['x'] = round(14.31 - b['w'] / 2, 3)
    from shapely.geometry import Polygon, Point   # the traced walls include the leasing plan's free-standing disc: drop it
    spec['walls'] = [w for w in spec['walls'] if not (Polygon(w).area < 0.4 and Polygon(w).distance(Point(13.355, 5.223)) < 0.05)]

faves = [dict(unit='canyon_402', key='fableB', name='Fable B + your pieces: TV on its console, no mounting needed', furniture=fb),
         dict(unit='canyon_402', key='batten', name='Option 3 + Batten island in line with the Togo', furniture=bt,
              dims=[[[9.666, 4.75], [BX0, 4.75]],                        # Togo to island
                    [[BX0 + BW, 4.95], [14.31 - 0.52, 4.95]],            # island to pillar (pillar against the east wall)
                    [[10.85, 2.86], [10.85, 4.285]],                     # kitchen aisle: counter to island
                    [[BX - 0.375, 2.86], [BX - 0.375, 4.285 - ST + TUCK], [0.32, 0]]]),   # behind the kitchen-side stools
         dict(unit='canyon_402', key='astraA', name='Astra A + your pieces: Togo faces the ballpark and the pier TV', furniture=aa),
         dict(unit='canyon_402', key='sketch', name='Option 3 (your sketch): Togo in the west corner, dining mid-room', furniture=sk,
              dims=[[[11.2, TY + 0.405], [11.2, 6.69]], [[9.666, 5.25], [10.65, 5.25]]],
              metric_dims=[[[7.331, 4.2], [14.31, 4.2]],          # living room width, wall to east glass
                           [[7.27, 4.174], [7.27, 7.529], [0, -1.05]],  # bedroom-2 wall, living side
                           [[10.4, 2.88], [10.4, 6.865]],         # kitchen counter to TV wall
                           [[11.31, 2.88], [11.31, TY - 0.405]],  # counter to table
                           [[2.365, 6.56], [2.897, 6.56]],        # bed foot to tallboy
                           [[2.0, 8.41], [2.0, 9.12]],            # bed to window
                           [[2.2, 5.223], [2.2, 6.49], [0, 0.35]],  # wardrobe to bed
                           [[12.0, 2.88], [12.0, 2.88]]][:-1])]
json.dump(faves, open('brief/faves.json', 'w'), indent=1)

sys.path.insert(0, 'scripts'); from check_layouts import check
NOTE = ('New pieces (wood): bookcase 90x35, cabinet 80x40, media console 150x40, pet bed 60 — estimated from photos; tallboy 80x45 assumed. '
        'Also: super king, grey Togo, 55" TV, two desks 120x60, glass table 140x80 + 4 chairs, sleeper sofa 200x90. Sizes in cm.')
for l in faves:
    iss = check(l['unit'], l['furniture']); print(l['key'], 'OK' if not iss else iss)
    s = json.load(open(f"specs/{l['unit']}.json")); s['furniture'] = l['furniture']; s['dims'] = l.get('dims', []); s['footnote'] = NOTE
    if l['key'] == 'batten': pillar_to_wall(s)
    for r in s['rooms']:
        if r['name'] == 'Primary Bedroom': r['at_f'] = [1.35, 5.75]
        if r['name'] == 'Living / Dining' and l['key'] == 'astraA': r['at_f'] = [12.85, 4.3]
        if r['name'] == 'Living / Dining' and l['key'] == 'sketch': r['at_f'] = [12.3, 4.15]
        if r['name'] == 'Living / Dining' and l['key'] == 'batten': r['at_f'] = [11.4, 6.2]
    s['title'] = f"The Canyon #402 — {l['name']}"
    tmp = f"{os.environ.get("TMPDIR","/tmp")}/fave_{l['key']}.json"; json.dump(s, open(tmp, 'w'))
    subprocess.run([PY, 'scripts/plan.py', tmp, f"alt/fave_canyon_402_{l['key']}.png"], check=True)
    if l.get('metric_dims'):   # metric edition with room sizes and key runs
        s['dims'] = l['dims'] + l['metric_dims']; s['title'] = s['title'] + ' — metric'
        s['footnote'] = NOTE + ' Room sizes in metres; red = clear distances (cm, or m over 2 m).'
        json.dump(s, open(tmp, 'w')); subprocess.run([PY, 'scripts/plan.py', tmp, f"alt/fave_canyon_402_{l['key']}_metric.png", '--metric'], check=True)

# ---- render specs: same furniture plus styling (lamps, plants from the current flat, prints) and camera views ----
COMMON = [P('wallpaper', 'Peel-and-stick accent wall', 0.211, 7.45, -90, w=4.06, d=0.004, mat='wp_clay'),
          P('rug', 'Bedroom rug', 1.95, 7.45, 90, w=2.44, d=1.52, mat='rug_cream'),
          P('table_lamp', 'Lamp', 0.42, 6.30, w=0.32, d=0.32, z=0.6), P('table_lamp', 'Lamp', 0.42, 8.61, w=0.32, d=0.32, z=0.6),
          P('plant', 'Bedroom plant', 3.0, 8.45, w=0.45, d=0.45, h=1.3),
          P('rug', 'Guest rug', 5.85, 6.0, 90, w=2.44, d=1.52, mat='rug_berber'),
          P('plant', 'Monstera', 7.531, 6.83, w=0.5, d=0.5, h=0.75, z=1.0, kind='shrub', broad=True, pot='ceramic'),
          P('plant', 'Money tree', 7.531, 7.23, w=0.45, d=0.45, h=0.7, z=1.0, pot='black'),
          P('plant', 'Croton', 7.506, 4.63, w=0.4, d=0.4, h=0.55, z=1.8, kind='shrub', broad=True, pot='porcelain')]
EXTRA = {'fableB': [P('pendant', 'Plug-in pendant', 12.15, 4.8, w=0.4, d=0.4, z=1.6),
                    P('floor_lamp', 'Floor lamp', 10.9, 4.3, w=0.42, d=0.42)],
         'astraA': [P('pendant', 'Plug-in pendant', 9.05, 5.85, w=0.4, d=0.4, z=1.6),
                    P('floor_lamp', 'Floor lamp', 12.55, 4.1, w=0.42, d=0.42),
                    P('art', 'Print', 7.345, 5.85, 90, w=1.0, d=0.03, z=1.2, h=0.75, mat='art2')],
         'sketch': [P('pendant', 'Plug-in pendant', 11.31, TY, w=0.4, d=0.4, z=1.6),
                    P('floor_lamp', 'Floor lamp', 9.95, 4.45, w=0.42, d=0.42)],
         'batten': [P('pendant', 'Plug-in pendant', round(BX, 3), round(BY, 3), w=0.4, d=0.4, z=1.6),
                    P('floor_lamp', 'Floor lamp', 9.95, 5.55, w=0.42, d=0.42)]}
VIEWS = [dict(name='top', top=True),
         dict(name='living', pos=[12.6, 3.25, 1.55], look=[8.0, 6.3, 0.7], lens=14),
         dict(name='media_wall', pos=[11.4, 3.55, 1.55], look=[7.4, 5.9, 0.85], lens=16),
         dict(name='north_windows', pos=[10.0, 3.3, 1.45], look=[10.9, 7.2, 0.9], lens=14),
         dict(name='dining_kitchen', pos=[7.75, 4.4, 1.6], look=[13.6, 4.4, 0.9], lens=14),
         dict(name='bedroom1', pos=[3.0, 5.45, 1.6], look=[0.6, 8.3, 0.6], lens=14),
         dict(name='bedroom1_tallboy', pos=[0.75, 5.55, 1.6], look=[3.3, 6.6, 0.9], lens=14),
         dict(name='bedroom2', pos=[4.75, 4.7, 1.6], look=[6.6, 7.4, 0.8], lens=14)]
SKETCH_VIEWS = [dict(name='lounge_from_kitchen', pos=[12.8, 3.3, 1.55], look=[8.0, 6.0, 0.7], lens=14),
                dict(name='sofa_to_tv', pos=[8.05, 5.4, 1.1], look=[11.2, 6.2, 1.15], lens=18),
                dict(name='ballpark_from_sofa', pos=[9.0, 4.55, 1.1], look=[9.3, 7.4, 1.2], lens=15),
                dict(name='dining_to_lounge', pos=[12.4, 4.7, 1.5], look=[8.2, 6.0, 0.8], lens=15),
                dict(name='east_end', pos=[10.5, 3.25, 1.55], look=[14.2, 5.3, 0.9], lens=14)]
BATTEN_VIEWS = [dict(name='lounge_from_kitchen', pos=[12.8, 3.3, 1.55], look=[8.0, 6.0, 0.7], lens=14),
                dict(name='island_from_togo', pos=[8.4, 5.7, 1.2], look=[12.6, 3.7, 0.9], lens=15),
                dict(name='island_from_east', pos=[13.95, 3.35, 1.55], look=[9.6, 5.3, 0.8], lens=14),
                dict(name='sofa_to_tv', pos=[8.05, 5.4, 1.1], look=[11.2, 6.2, 1.15], lens=18)]
os.makedirs('specs/faves', exist_ok=True)
for l in faves:
    s = json.load(open(f"specs/{l['unit']}.json"))
    s['name'] = f"{l['unit']}_{l['key']}"; s['title'] = f"The Canyon #402 — {l['name']}"
    if l['key'] == 'batten': pillar_to_wall(s)
    common = copy.deepcopy(COMMON)
    for f in common:   # the croton lives on the bookcase
        if f['label'] == 'Croton': bk = next(g for g in l['furniture'] if g['type'] == 'bookcase'); f.update(x=bk['x'], y=bk['y'])
    s['furniture'] = l['furniture'] + common + EXTRA[l['key']]; s['dims'] = []; s['views'] = VIEWS + (SKETCH_VIEWS if l['key'] == 'sketch' else BATTEN_VIEWS if l['key'] == 'batten' else [])
    json.dump(s, open(f"specs/faves/{s['name']}.json", 'w'), indent=1)
