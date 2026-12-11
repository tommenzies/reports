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
- `renders/*.png`: top-down cutaway plus living, dining/kitchen and bedroom views.
- `blend/*.blend`: Blender scenes to open and walk through.
- `specs/*.json`: the editable model; furniture is under `"furniture"`.

## Using your own furniture
The furniture shown is a placeholder set: queen bed, 87" sofa, 8x10 rug, 6-seat dining table, desk and sleeper sofa. To swap in your own pieces, edit the `furniture` list in `scripts/make_specs.py`, or send me the list. Each piece takes `type`, a centre `x,y` in metres, `w` (width) and `d` (depth) in metres, and `rot` in degrees. Supported types are bed, sofa, sectional, armchair, dining_table, desk, coffee_table, side_table, nightstand, dresser, tv_stand, bookshelf, console, chair, office_chair, rug, plant, piano, and generic boxes. Then rebuild:

```
python scripts/make_specs.py
python scripts/plan.py specs/canyon_402.json plans/canyon_402_furnished.png
python scripts/build.py specs/canyon_402.json renders --samples 64   # needs `pip install bpy`
```
