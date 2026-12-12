# Apartment fit-check: Verde #1505 vs The Canyon #402

Both apartments are rebuilt in Blender at true scale. The output is renders, floor plans, and a starter furniture layout you can edit.

| | Verde #1505 | The Canyon #402 |
|---|---|---|
| Address | 1070 Bridgeview Way | 1023 3rd St |
| Plan | B13, 990 sq ft, 2 bed / 2 bath | B20, 1,009 sq ft, 2 bed / 2 bath |
| Living / dining | 10'9" x 23'1" | 22'9" x 13'5" (angled window wall, round column by the dining area) |
| Bedroom 1 | 10'0" x 11'3" | 10'3" x 13'5" (walk-in closet) |
| Bedroom 2 | 8'3" x 11'3" | 9'5" x 11'8" |
| Ceiling (from the 360° tour) | ~2.80 m (9'2") | ~2.79 m (9'2") |
| Window sill / head | ~0.65 m / 2.28 m | ~0.48 m / 2.34 m |

## How it was built
1. **Walls.** Traced by machine from each unit's official floor plan. Both plans come from the leasing office's plan images, which the Peek tours link to. Each plan was scaled so its labelled room sizes match, and the labels agree to within about 1%. Wall thickness, openings and the angled facades come straight from the drawing.
2. **Heights and fixtures.** Measured from the Peek 360° panoramas. Each panorama was projected onto the floor and ceiling. Camera height was calibrated against the plan dimensions, and from that the ceiling, window sill, window head and door heights were read. The panoramas also confirmed the layouts, including Canyon's living-room column and which bath has the tub and which has the shower.
3. **Scene.** `scripts/build.py` turns a JSON spec into a Blender scene and renders it with Cycles. `scripts/plan.py` draws the dimensioned 2D plan from the same spec, so plan and render always agree.

**Accuracy.** Expect walls to within a few centimetres of the leasing plan. The leasing plans themselves say they are approximate, so measure on site before buying anything tight. Kitchen cabinets, bath fixtures and closet fit-outs are simplified boxes placed per the plan.

## Files
- `plans/*_empty.png`: clean floor plans.
- `plans/*_furnished.png`: plans with furniture outlines and sizes in inches.
- `renders/*.png`: top-down cutaway plus living, TV wall, dining/kitchen, bedroom and office views.
- `blend/*.blend`: Blender scenes to open and walk through.
- `specs/*.json`: the editable model; furniture is under `"furniture"`.

## Your furniture, placed around the views
The 360° tours show where the views are.
- **Verde #1505:** the north window looks at the Bay and the Bay Bridge, the east window at the Bay and the piers, and the angled window at Mission Bay.
- **Canyon #402:** the north windows look across McCovey Cove to Oracle Park; the east window looks at the Bay, half blocked by a new tower.

The layouts start from those views.

The pieces you named:
- a UK super king (frame modelled at 192x215)
- a grey Togo: two small settees (131x102), the corner (102x102) and the footstool (87x80)
- a 55" TV, now wall-mounted
- two desks in separate spaces
- a sleeper sofa in the second bedroom (assumed 200x90)
- your glass and brown-wood dining table with four chairs, two each side

I assumed each desk is 120x60 and the table 140x80; send real sizes if they differ. Red figures on the plans are clear gaps in cm.

| | Verde #1505 | The Canyon #402 |
|---|---|---|
| Togo | An L in the south-west corner of the living room, so every seat faces the water: one arm east, one north | An L facing the Oracle Park windows. The side arm screens the second desk; 108 cm walkway to the kitchen |
| 55" TV | Mounted on the pier between the east window and the angled window. It is 225 cm from the settee and flanked by water views | Mounted on the pier between the two Oracle Park windows. It is 173 cm from the settee, so screen and view face the same way |
| Desk 1 | Bedroom 2, facing the north window | Bedroom 2, facing the ballpark window |
| Desk 2 | North-east corner of the living room, facing the Bay | West end of the living room, facing the ballpark. The Togo's back separates it from the lounge |
| Dining | By the angled window, 100 cm from the Togo | By the east window, past the column; 85 cm from the Togo |
| Super king | West wall: 55 cm each side, 91 cm at the foot | West wall: 106 cm to the closet, 99 cm at the foot. No dresser |
| Sleeper sofa (bedroom 2) | Against the west wall, with the desk moved to the window's east end. Opened (about 210 cm deep) it stops about 40 cm short of the closet | Against the east wall, with shelving moved beside the door. Opened, it fills the room's middle but clears the desk |

**What mounting buys.** It lets the TV leave the inside wall and join the view wall. The sofa then faces the screen and the window at once, and the media console's floor space goes back to the room.

There are two catches:
- **The pier may not be drillable.** The piers sit in the building's outer wall, so Greystar is least likely to allow drilling there. Ask about that wall specifically. If they say no, a floor-standing TV stand (a pole on a weighted base, no drilling) in the same spot gives the same layout.
- **Each pier is barely wider than the TV.** They are about 118 cm (Verde) and 121 cm (Canyon), against a 55" set's roughly 122 cm. Measure on site.

If neither works, mount the TV on a swing arm on an inside wall and angle it towards the sofa.

**Verdict.** Canyon works better. Its view (the ballpark and the cove) sits in one wall, so the sofa, TV and the second desk all face it. Verde's views wrap a corner, which suits the L but scatters the TV and desks.

## Rental-friendly styling (trialled in the renders)
Both buildings are Greystar's, at Mission Rock. Greystar publishes no standard rule on painting or nail holes; its decor guide assumes paint and nails are restricted and points to removable options. Check the alterations and move-out clauses in the lease, and get written approval before anything larger than a picture hook.
- **Peel-and-stick wallpaper** behind each bed: sage stripe at Verde, clay limewash effect at Canyon. Greystar's own guide recommends it, and some of its buildings allow it. Ask first, and patch-test on the paint.
- **Light layered on, not wired in:** table lamps, a floor lamp, and a plug-in swag pendant over the dining table. The pendant needs one ceiling hook; an arc lamp avoids even that.
- **Leaning, not hanging:** a full-length mirror leans in each bedroom. Light framed prints hang above the desks on adhesive strips.
- **Soft zoning:** rugs mark the lounge, bedroom and study zones (8x10 under the Togo, 5x8 elsewhere). Freestanding shelving and an olive tree fill the corners, kept clear of the windows.
- Not modelled: curtains on no-drill clamp or tension brackets, and sheers to soften the large windows.

## Editing the layout
Edit the `furniture` list in `scripts/make_specs.py`. Each piece takes `type`, a centre `x,y` in metres, `w` (width), `d` (depth) and `rot` in degrees. Types include bed, togo (piece settee/corner/footstool), tv_wall, glass_table, desk, office_chair, tv_stand (tv_w), dining_table (round), chair, nightstand, dresser, shelves, rug, plant, floor_lamp, table_lamp, pendant, mirror, art and wallpaper. Then rebuild:

```
python scripts/make_specs.py
python scripts/plan.py specs/canyon_402.json plans/canyon_402_furnished.png
python scripts/build.py specs/canyon_402.json renders --samples 64   # needs `pip install bpy`
```

## Favourites: The Canyon with your current pieces

`alt/fave_canyon_402_fableB.png` and `alt/fave_canyon_402_astraA.png` add the bookcase, herringbone cabinet, slatted media console, tallboy, rug and pet bed (wood-coloured on the plans) to the two layouts you liked. Both pass the collision check. Sizes are estimated from photos: measure and edit `scripts/make_faves.py`, then rerun it.

- **Fable B** puts the TV on its console against the bedroom-2 wall, flanked by the bookcase and cabinet: a media wall like your current one, with no mounting needed.
- **Astra A** keeps the Togo facing the ballpark windows. The console sits under the pier TV, so it works mounted or not, and the bookcase and cabinet move to the west wall beside the dining table. Astra's guest-room clash is fixed with Fable's arrangement.
- In both, the bed moves 21 cm north and the tallboy stands on the east wall of the primary bedroom, clear of the entrance.

## Walkthrough video (Option 3)
`video/canyon_402_option3_walkthrough.mp4`: 19 seconds at 720p, starting at the front door and ending at the east window. The camera turns smoothly at the hall corner and glances at the cove on the way past.

`scripts/walkthrough.py` renders it. Detail layers in `scripts/enhance/` add:
- skirting, casings and hardware
- the outside scene, with moving water, boats, traffic and walkers
- a full kitchen
- a sculpted Togo
- detailed furniture
- art and accessories

Use `scripts/enhance/still.py` to render a test frame.
