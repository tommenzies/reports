"""Verde #1505 (plan B13, 990 sq ft, 15th floor): the furnished spec for renders and the walkthrough.

Starts from specs/verde_1505.json (the traced shell and the starter layout drawn in plans/verde_1505_furnished.png)
and writes specs/faves/verde_1505_starter.json with:
- unique labels, so detail layers can find each piece (plan_label keeps the plan's wording);
- the Togo pieces tagged by kind;
- the smoke alarm in the entry hall, and camera views for the stills.
Orientation (README, Peek tour): the plan's top faces north, to the Bay and the Bay Bridge; the east windows face
the Bay and the piers; the angled south-east window faces Mission Bay.
"""
import copy, json, os
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
spec = json.load(open('specs/verde_1505.json'))
fav = copy.deepcopy(spec)
seen = {}
NAMES = {('Rug 5x8', 1): 'Rug 5x8 (bedroom 1)', ('Rug 5x8', 2): 'Rug 5x8 (bedroom 2)',
         ('Nightstand', 1): 'Nightstand (south)', ('Nightstand', 2): 'Nightstand (north)',
         ('Lamp', 1): 'Lamp (south)', ('Lamp', 2): 'Lamp (north)',
         ('Print', 1): 'Print (bedroom 2)', ('Print', 2): 'Print (living)',
         ('Togo 2-seat', 1): 'Togo 2-seat (west)', ('Togo 2-seat', 2): 'Togo 2-seat (south)',
         ('Chair', 1): 'Desk chair 1', ('Chair', 2): 'Desk chair 2',
         ('Chair', 3): 'Dining chair 1', ('Chair', 4): 'Dining chair 2', ('Chair', 5): 'Dining chair 3', ('Chair', 6): 'Dining chair 4'}
for f in fav['furniture']:
    lab = f['label']; seen[lab] = seen.get(lab, 0) + 1
    new = NAMES.get((lab, seen[lab]))
    if new: f['plan_label'] = lab; f['label'] = new
    if f['type'] == 'togo':
        f['piece'] = 'corner' if 'corner' in lab else 'footstool' if 'footstool' in lab else 'settee'
assert len({f['label'] for f in fav['furniture']}) == len(fav['furniture']), 'labels must be unique'
fav.update(name='verde_1505_starter', title='Verde #1505 — starter layout: Togo L in the north-west corner, dining by the angled window',
           smoke_alarm=[3.8, 2.4], dims=[])
fav['views'] = [dict(name='top', top=True),
                dict(name='living', pos=[8.95, 4.5, 1.5], look=[11.6, 7.4, 0.7], lens=14),
                dict(name='tv_wall', pos=[9.3, 5.95, 1.25], look=[11.95, 4.55, 0.95], lens=14),
                dict(name='dining_kitchen', pos=[10.6, 6.7, 1.6], look=[9.3, 1.6, 0.8], lens=14),
                dict(name='windows', pos=[8.6, 3.2, 1.5], look=[11.6, 7.2, 1.2], lens=14),
                dict(name='kitchen_from_togo', pos=[9.45, 5.9, 1.1], look=[9.2, 1.2, 0.9], lens=16),
                dict(name='bedroom1', pos=[4.3, 5.0, 1.6], look=[1.5, 7.3, 0.6], lens=14),
                dict(name='bedroom2', pos=[7.6, 4.7, 1.6], look=[5.9, 7.7, 0.8], lens=14)]
os.makedirs('specs/faves', exist_ok=True)
json.dump(fav, open('specs/faves/verde_1505_starter.json', 'w'), indent=1)
print('wrote specs/faves/verde_1505_starter.json')
