"""Write brief/BRIEF.md: geometry, fixtures, views and the furniture list, for outside layout tools."""
import json
R=lambda v:round(v,2)
NOTES={
'verde_1505':dict(rooms=[
 "Bedroom 1 (primary): x 1.45–4.52, y 4.83–7.86 (3.07 x 3.03 m), plus an entry alcove x 3.0–4.5, y 4.45–4.83. North wall is window (x 2.2–4.4). East wall has two bifold closet doors (y 4.55–5.5 and 6.7–7.65). South wall has the ensuite door (x 1.95–2.73). Only unbroken wall: west.",
 "Bedroom 2: x 5.36–7.87, y 4.44–7.86 (2.51 x 3.42 m). North wall is window (x 5.6–7.73). Door at south wall x 5.56–6.36, swinging in (hinge at x 5.56). Sliding closet on east wall y 4.69–6.40.",
 "Living/dining: x 8.70–11.99 (3.3 m wide), y 1.1–7.86. Solid west wall x 8.70 only for y 4.3–7.86; south of y 4.3 the west side opens to the hall and kitchen. North wall is window (x 8.9–11.6). East: window y 5.06–7.50, solid pier y 3.88–5.06 (about 1.18 m wide), angled window y 1.44–3.88. Kitchen counter run along the south, x 6.65–9.55, front edge at y 1.47; tall fridge at x 5.99–6.67, y 2.34–3.11.",
 ],views="North window: San Francisco Bay and the Bay Bridge. East window: the Bay and the piers. Angled south-east window: Mission Bay (city). Bedroom windows face north (Bay).",
 tv="Wall-mounting is being requested. Candidate: the 1.18 m east pier between the east and angled windows (exterior wall, may need approval; a floor-standing pole TV stand is the no-drill fallback). Interior walls with a swing arm are also possible."),
'canyon_402':dict(rooms=[
 "Primary bedroom: x 0.21–3.35, y 5.28 to the angled north window (about 9.4 at x=0.2, 8.8 at x=3.35). Window x 1.06–3.35 along the north. Sliding closet on the south wall, x 0.42–2.28 at y 5.22. Entry from the south-east (x 2.5–3.35). West wall unbroken; east wall x 3.35 unbroken from y 5.6 to 8.8.",
 "Bedroom 2: x 4.36–7.21, y 4.31 to the angled north window (about 8.1 at x=4.9, 7.65 at x=7.2). Window x 4.85–6.66. Door in the south wall x 4.47–5.25, swinging in. West wall has a closet door (y 6.03–6.86) and a mechanical-closet door (y 7.25–8.07). East wall x 7.21 unbroken.",
 "Living/dining/kitchen: x 7.33–14.3, y 2.14 to the angled north facade (about 7.5 at x=7.6 falling to 6.2 at x=14.3). Kitchen run along the south wall x 7.4–12.5 (pantry, fridge, counters), front edge at y 2.88. Round structural column, diameter 0.52 m, centred (13.40, 5.22). North facade windows x 7.85–10.08 and 11.29–13.51 with a solid pier between them (x 10.08–11.29, about 1.21 m). East window x 14.41, y 2.46–4.75. Solid west wall x 7.33, y 4.3–7.5; the room is entered from the hall at its south-west (x 7.2, y 3.0–4.25).",
 ],views="North facade windows: across McCovey Cove to Oracle Park (the ballpark), the main view. East window: the Bay, half blocked by a new tower. Bedroom windows face north (ballpark side).",
 tv="Wall-mounting is being requested. Candidate: the 1.21 m pier between the two north living-room windows (exterior wall, may need approval; a floor-standing pole TV stand is the no-drill fallback). The solid west wall x 7.33 also works, with or without a swing arm."),
}
FURN="""| Piece | Size (W x D, cm) | Notes |
|---|---|---|
| UK super king bed | 192 x 215 (180 x 200 mattress) | Headboard against a wall; aim for ≥55 cm each side |
| 2 x nightstands | 40 x 38 each | Optional |
| Ligne Roset Togo small settee (2-seater) | 131 x 102, seat 38 cm, back 70 cm | You have TWO. Armless, modular, can stand alone or join |
| Ligne Roset Togo corner | 102 x 102 | Backs on two sides; joins two settees into an L |
| Ligne Roset Togo footstool | 87 x 80, 34 cm high | |
| 55" TV | 122 wide x 71 high | Wall-mounted (see notes) or on a console |
| Sleeper sofa | 200 x 90 closed; opens to about 200 x 210 | Must go in Bedroom 2 (guest bed) |
| Desk 1 | 120 x 60 (assumed) | The two desks must be in DIFFERENT spaces (separate work zones) |
| Desk 2 | 120 x 60 (assumed) | |
| 2 x office chairs | 60 x 60 | Allow ~75 cm behind each desk |
| Dining table, glass top on brown wood | 140 x 80 (assumed) | 4 chairs: two each long side |
| 4 x dining chairs | 45 x 50 | Allow ~75 cm behind each chair |
"""
out=["# Furniture layout brief: Verde #1505 and The Canyon #402 (Mission Rock, San Francisco)\n",
"We are choosing between two 2-bed flats and need the furniture below to fit **and** to make the most of the views. Propose layouts for each flat.\n",
"## Coordinates\nAll positions are in metres on the grid shown in the matching `*_blank_grid.png` (x grows east/right, y grows north/up). Wall thicknesses are drawn on the plans; the figures below are interior faces. Ceilings are 2.79–2.80 m; window sills are 0.48 m (Canyon) and 0.65 m (Verde).\n",
"## Furniture\n"+FURN,
"## Constraints\n- Keep door swings, the sliding/bifold closet fronts and the kitchen working zone clear.\n- Main walkways at least 80–90 cm; 100 cm along the kitchen counter is better.\n- Rental: no painting; ask before drilling. The tenants have asked about mounting the TV.\n- The two desks may not share a room or zone.\n- The sleeper sofa goes in Bedroom 2 with one of the desks (it opens to about 210 cm deep).\n"]
for u in ['verde_1505','canyon_402']:
    s=json.load(open(f'specs/{u}.json')); n=NOTES[u]
    out.append(f"\n## {s['title']}\nPlan image: `{u}_blank_grid.png`.\n\n**Rooms**\n"+"\n".join('- '+r for r in n['rooms']))
    out.append(f"\n**Views.** {n['views']}\n\n**TV.** {n['tv']}\n")
    out.append("\n**Windows** (start → end, interior side):\n"+"\n".join(f"- ({R(w['a'][0])}, {R(w['a'][1])}) → ({R(w['b'][0])}, {R(w['b'][1])})" for w in s['windows']))
    out.append("\n**Doors** (opening span):\n"+"\n".join(f"- {d.get('label','')}: ({R(d['a'][0])}, {R(d['a'][1])}) → ({R(d['b'][0])}, {R(d['b'][1])}), {d.get('type','swing')}" for d in s['doors']))
    fx=[b for b in s['boxes'] if not b['name'].endswith(('_toe','_splash','_upper','_top','_tank','glass')) and 'shelf' not in b['name'] and b['name'] not in('hood','hood_mw')]
    out.append("\n**Fixed fittings** (centre x, y; size W x D in m):\n"+"\n".join(f"- {b['name']}: ({R(b['x'])}, {R(b['y'])}), {R(b['w'])} x {R(b['d'])}" for b in fx))
out.append("""
## What to return
For each flat, give **two or three alternative layouts**, each with a one-paragraph rationale (views, circulation, TV, work zones, trade-offs), then a JSON block in exactly this form:

```json
{"unit": "verde_1505", "name": "short layout name", "furniture": [
  {"type": "bed", "label": "Super king bed", "x": 2.53, "y": 6.35, "w": 1.92, "d": 2.15, "rot": 90}
]}
```
`x, y` is the piece's centre in metres. `w` is its width and `d` its depth, as in the table (do not swap them). `rot` is degrees counter-clockwise. At `rot: 0` a piece's back (headboard, sofa back, desk's far edge) faces north (+y), so `rot: 90` puts the back to the west, `180` to the south and `-90` to the east. Use these types: bed, nightstand, togo (add "piece": "settee" | "corner" | "footstool"; a corner's two backs are at +y and +x before rotation), tv_wall (wall-mounted TV) or tv_stand, sofa (the sleeper), desk, office_chair, glass_table, chair, rug, plant, floor_lamp.
""")
open('brief/BRIEF.md','w').write('\n'.join(out)); print(len('\n'.join(out)),'chars')
