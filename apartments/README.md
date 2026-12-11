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

## Your furniture, placed
The pieces you named: a UK super king (180x200 cm mattress; frame modelled at 192x215), a Togo set of two small settees (131x102), the corner (102x102) and the footstool (87x80), a 55" TV and two desks. The desks are assumed to be 120x60; send real sizes if they differ. Everything else is a suggestion. Red figures on the plans are clear gaps in cm.

| | Verde #1505 | The Canyon #402 |
|---|---|---|
| Super king | Headboard on the west wall, the only one without a door. 55 cm each side, 91 cm to the closet bifolds | Headboard on the west wall. 106 cm to the closet slider, 99 cm at the foot. No dresser: it would leave about 55 cm |
| Togo | An L in the north-east window corner, open to the TV. Corner piece in the angle; footstool in front | An L with the corner piece to the south-east. Its low back screens the kitchen, leaving a 106 cm walkway. Seats face the TV and the bay |
| 55" TV | Media console on the solid west wall, 186 cm from the settee front | Media console on the solid west wall, 155 cm from the settee front |
| Desks | Side by side on bedroom 2's solid west wall: daylight from the side, door swing clear | Side by side on bedroom 2's solid east wall: window to the left, closet and mech doors kept clear |
| Dining | 180x90 table by the angled window, 88 cm to the footstool | A 120 cm round table by the column. A rectangle here would leave about 50 cm behind the Togo |

**Verdict.** Both flats take everything. Verde is tighter in the bedroom: 55 cm beside the bed. Canyon is tighter in the living room: the TV sits closer, and there is no room for a dresser in the primary bedroom.

## Rental-friendly styling (trialled in the renders)
Both buildings are Greystar's, at Mission Rock. Greystar publishes no standard rule on painting or nail holes; its decor guide assumes paint and nails are restricted and points to removable options. Check the alterations and move-out clauses in the lease, and get written approval before anything larger than a picture hook.
- **Peel-and-stick wallpaper** behind each bed: sage stripe at Verde, clay limewash effect at Canyon. Greystar's own guide recommends it, and some of its buildings allow it. Ask first, and patch-test on the paint.
- **Light layered on, not wired in:** table lamps, a floor lamp, and a plug-in swag pendant over the dining table. The pendant needs one ceiling hook; an arc lamp avoids even that.
- **Leaning, not hanging:** a full-length mirror leans in each bedroom. Light framed prints hang above the desks on adhesive strips.
- **Soft zoning:** rugs mark the living, bedroom and office zones (8x10 under the Togo, 5x8 elsewhere). Freestanding shelving, an olive tree and floor plants fill the corners.
- Not modelled: curtains on no-drill clamp or tension brackets, and sheers to soften the large windows.

## Editing the layout
Edit the `furniture` list in `scripts/make_specs.py`. Each piece takes `type`, a centre `x,y` in metres, `w` (width), `d` (depth) and `rot` in degrees. Types include bed, togo (piece settee/corner/footstool), desk, office_chair, tv_stand (tv_w), dining_table (round), chair, nightstand, dresser, shelves, rug, plant, floor_lamp, table_lamp, pendant, mirror, art and wallpaper. Then rebuild:

```
python scripts/make_specs.py
python scripts/plan.py specs/canyon_402.json plans/canyon_402_furnished.png
python scripts/build.py specs/canyon_402.json renders --samples 64   # needs `pip install bpy`
```
