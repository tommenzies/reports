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
    if f['type'] == 'tv_wall': f.update(x=7.40, y=5.86, note='55" TV\n(on console)', note_at=(8.15, 5.86))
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
    if f['type'] == 'tv_wall': f.update(note='55" TV (mounted,\nor on console)', note_at=(10.55, 6.15))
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

faves = [dict(unit='canyon_402', key='fableB', name='Fable B + your pieces: TV on its console, no mounting needed', furniture=fb),
         dict(unit='canyon_402', key='astraA', name='Astra A + your pieces: Togo faces the ballpark and the pier TV', furniture=aa)]
json.dump(faves, open('brief/faves.json', 'w'), indent=1)

sys.path.insert(0, 'scripts'); from check_layouts import check
NOTE = ('New pieces (wood): bookcase 90x35, cabinet 80x40, media console 150x40, pet bed 60 — estimated from photos; tallboy 80x45 assumed. '
        'Also: super king, grey Togo, 55" TV, two desks 120x60, glass table 140x80 + 4 chairs, sleeper sofa 200x90. Sizes in cm.')
for l in faves:
    iss = check(l['unit'], l['furniture']); print(l['key'], 'OK' if not iss else iss)
    s = json.load(open(f"specs/{l['unit']}.json")); s['furniture'] = l['furniture']; s['dims'] = []; s['footnote'] = NOTE
    for r in s['rooms']:
        if r['name'] == 'Primary Bedroom': r['at_f'] = [1.35, 5.75]
        if r['name'] == 'Living / Dining' and l['key'] == 'astraA': r['at_f'] = [12.85, 4.3]
    s['title'] = f"The Canyon #402 — {l['name']}"
    tmp = f"{os.environ.get("TMPDIR","/tmp")}/fave_{l['key']}.json"; json.dump(s, open(tmp, 'w'))
    subprocess.run([PY, 'scripts/plan.py', tmp, f"alt/fave_canyon_402_{l['key']}.png"], check=True)
