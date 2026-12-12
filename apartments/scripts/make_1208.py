"""Verde #1208 (plan B12, 950 sq ft, 12th floor): the empty shell spec, James's furnished layout, plans and collision check.

Self-contained: the tracing helpers are copied from make_specs.py (which runs on import).
Writes specs/verde_1208.json, specs/faves/verde_1208_james.json, plans/verde_1208_empty.png,
alt/fave_verde_1208_james.png and alt/fave_verde_1208_james_metric.png.

Survey notes (from the leasing plan B12.jpg and the Peek 360 tour; intermediates in the scratchpad v1208/):
- Scale 107.0 px/m. Labels: Bedroom 2 10'0" x 8'2" -> 106.3 / 107.7 px/m, Primary 9'7" -> 106.8,
  Living 10'8" -> 107.5, 10'4" (to the line of the bedroom-2 wall) -> 107.3. All within 0.8 %.
- Heights (camera 1.58 m, calibrated on the bedroom-2 and living-room plan sizes): ceiling 2.67 m;
  window sill 0.53 m, head 2.27 m; door heads ~2.13 m; kitchen dropped ceiling 2.34 m (to the line of the
  bedroom-2 wall and ~9.5 m north); a 27 cm bulkhead over the north and angled windows, underside 2.28 m.
- Orientation: the plan's top faces roughly true SOUTH (about 175 deg). The angled window sees the Bay and Pier 50,
  the north window the Mission Rock car park with Potrero Hill beyond, the east windows the white office building
  across the street with The Canyon's brick tower to its right (north). Sun patches in the 13:10 PDT tour photos
  fall through the north and angled windows only, with the sun about 8 deg east of plan-north.
- No free-standing column in the living room (only the bulkhead and the corner pier): James's "P" is dropped.
- Bath 1 (off the entry) has the tub; the en-suite has a glass shower. The primary bedroom has a window, not a
  terrace door: this unit has no private terrace.
"""
import json, math, os, sys, copy, subprocess
import cv2, numpy as np
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
PY = sys.executable
W = '/tmp/claude-0/s/655408463740/scratchpad/v1208/trace'   # traced walls + mask (scratchpad, as before)
TMP = '/tmp/claude-0/s/655408463740/scratchpad/v1208'

# ---------------------------------------------------------------- helpers (copied from make_specs.py)
def conv(s, ox, oy): return lambda x, y: [round((x - ox) / s, 3), round((oy - y) / s, 3)]
def walls_from(js, P, skip=()):
    from shapely.geometry import Polygon
    out = []
    for w in json.load(open(js)):
        if w['area'] <= 100 or w['hole']: continue
        xs = [p[0] for p in w['pts']]; ys = [p[1] for p in w['pts']]
        if any(x0 <= min(xs) and max(xs) <= x1 and y0 <= min(ys) and max(ys) <= y1 for x0, y0, x1, y1 in skip): continue
        g = Polygon([P(x, y) for x, y in w['pts']]).buffer(0)
        for q in (g.geoms if hasattr(g, 'geoms') else [g]):
            if q.area > 0.002: out.append([[round(x, 3), round(y, 3)] for x, y in list(q.exterior.coords)[:-1]])
    return out
def floor_from(mask, P, spec, sc, ox, oy, k=15):
    m = cv2.imread(mask, 0)
    px = lambda q: (int(round(q[0] * sc + ox)), int(round(oy - q[1] * sc)))
    for o in spec['windows'] + spec['doors']: cv2.line(m, px(o['a']), px(o['b']), 255, 25)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((k, k), np.uint8))
    ff = m.copy(); msk = np.zeros((m.shape[0] + 2, m.shape[1] + 2), np.uint8); cv2.floodFill(ff, msk, (0, 0), 128)
    m = np.where(ff == 128, 0, 255).astype(np.uint8)
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE); c = max(cs, key=cv2.contourArea)
    ap = cv2.approxPolyDP(c, 3, True)[:, 0, :]; return [P(x, y) for x, y in ap]
def rect(P, x0, y0, x1, y1): a = P(x0, y0); b = P(x1, y1); return [[a[0], a[1]], [b[0], a[1]], [b[0], b[1]], [a[0], b[1]]]
def bx(P, s, name, x0, y0, x1, y1, z, h, mat, **k):
    a = P(x0, y0); b = P(x1, y1)
    d = dict(name=name, x=round((a[0] + b[0]) / 2, 3), y=round((a[1] + b[1]) / 2, 3), w=round(abs(b[0] - a[0]), 3), d=round(abs(b[1] - a[1]), 3), z=z, h=h, mat=mat)
    d.update(k); return d
def lights(pts): return [dict(x=x, y=y, w=w, s=1.2) for x, y, w in pts]

# ================================================================ VERDE 1208 shell
s = 107.0; OX, OY = 428, 1360; P = conv(s, OX, OY); H = 2.67
fx = lambda px: round((px - OX) / s, 3); fy = lambda py: round((OY - py) / s, 3)
spec = dict(name='verde_1208', title='Verde #1208 — plan B12 (950 sq ft)', ceiling=H, sun_rot=335, ground_z=-36, north=185)   # plan top faces ~175 deg true, so true north points down the page
spec['walls'] = walls_from(f'{W}/walls1208.json', P, skip=[(560, 240, 640, 330)])   # skip the leasing-plan pot plant
spec['floors'] = [dict(poly=None, mat='floor'), dict(poly=rect(P, 450, 1052, 668, 1338), mat='tile'), dict(poly=rect(P, 708, 1052, 929, 1338), mat='tile')]
SILL, HEAD = 0.53, 2.27
spec['windows'] = [dict(a=P(583, 121), b=P(843, 102), sill=SILL, head=HEAD, mullions=[0.12]),    # angled: Bay + Pier 50
                   dict(a=P(962, 94), b=P(1240, 94), sill=SILL, head=HEAD, mullions=[0.205]),     # north: car park, city, hills
                   dict(a=P(1278, 154), b=P(1278, 447), sill=SILL, head=HEAD, mullions=[0.24]),   # east: office across the street
                   dict(a=P(1278, 557), b=P(1278, 803), sill=SILL, head=HEAD, mullions=[0.22]),   # bedroom 2
                   dict(a=P(1278, 919), b=P(1278, 1153), sill=SILL, head=HEAD, mullions=[0.2])]   # primary (window, no terrace door)
DH = 2.13
spec['doors'] = [
    dict(a=P(439, 885), b=P(439, 988), t=0.2, head=DH, hinge='a', side=1, label='Entry'),
    dict(a=P(567, 872), b=P(653, 872), head=DH, type='slider', side=1, label='Mech'),
    dict(a=P(678, 872), b=P(764, 872), head=DH, hinge='a', side=-1, label='W/D'),
    dict(a=P(466, 1046), b=P(552, 1046), head=DH, hinge='a', side=-1, label='Bath'),
    dict(a=P(936, 1068), b=P(936, 1154), head=DH, hinge='a', side=-1, label='En-suite'),
    dict(a=P(936, 922), b=P(936, 1008), head=DH, hinge='a', side=1, label='Primary'),
    dict(a=P(936, 560), b=P(936, 646), head=DH, hinge='a', side=1, label='BR2'),
    dict(a=P(946, 912), b=P(1004, 912), head=DH, hinge='a', side=-1, label='Closet'),
    dict(a=P(1158, 912), b=P(1226, 912), head=DH, hinge='b', side=-1, label='Closet'),
    dict(a=P(947, 540), b=P(1116, 540), head=DH, type='slider', side=1, label='Closet')]
spec['floors'][0]['poly'] = floor_from(f'{W}/mask1208.png', P, spec, s, OX, OY)
KC = 2.34   # kitchen dropped ceiling
spec['boxes'] = [
    # L-shaped kitchen: wood lowers, white uppers to the dropped ceiling, tall wood fridge panel, electric range + microwave
    bx(P, s, 'k_base_w', 558.5, 338, 623.5, 750, 0.1, 0.78, 'cab'), bx(P, s, 'k_toe_w', 558.5, 338, 619.5, 750, 0, 0.1, 'black'),
    bx(P, s, 'k_top_w', 558.5, 338, 625.5, 750, 0.88, 0.035, 'counter'),
    bx(P, s, 'k_base_s', 623.5, 685, 716, 750, 0.1, 0.78, 'cab'), bx(P, s, 'k_toe_s', 619.5, 689, 716, 750, 0, 0.1, 'black'),
    bx(P, s, 'k_top_s', 623.5, 683, 716, 750, 0.88, 0.035, 'counter'),
    bx(P, s, 'k_n_upper', 558.5, 338, 594, 390, 1.45, KC - 1.45, 'cab_white'),
    bx(P, s, 'k_rz_upper', 558.5, 390, 594, 465, 1.87, KC - 1.87, 'cab_white'),
    bx(P, s, 'k_w_upper', 558.5, 465, 594, 750, 1.45, KC - 1.45, 'cab_white'),
    bx(P, s, 'k_s_upper', 594, 715, 716, 750, 1.45, KC - 1.45, 'cab_white'),
    bx(P, s, 'k_w_splash', 558.5, 338, 561, 750, 0.915, 0.535, 'backsplash'), bx(P, s, 'k_s_splash', 558.5, 747, 716, 750, 0.915, 0.535, 'backsplash'),
    bx(P, s, 'fridge_tall', 716, 685, 797, 750, 0, KC, 'cab'),
    bx(P, s, 'range', 560, 390, 626, 465, 0, 0.92, 'steel'), bx(P, s, 'hood_mw', 558.5, 390, 600, 465, 1.45, 0.40, 'steel'),
    bx(P, s, 'sink', 566, 548, 616, 625, 0.86, 0.06, 'steel'),
    bx(P, s, 'wd', 685, 772, 758, 850, 0, 1.7, 'porcelain'), bx(P, s, 'mech_unit', 578, 790, 642, 842, 0, 1.8, 'cab_white'),
    # bath 1 (off the entry): tub; en-suite: glass shower
    bx(P, s, 'tub', 452, 1262, 612, 1336, 0, 0.55, 'porcelain'),
    bx(P, s, 'vanity1', 603, 1055, 668, 1150, 0.15, 0.7, 'cab'), bx(P, s, 'vanity1_top', 603, 1055, 668, 1150, 0.85, 0.03, 'counter'),
    bx(P, s, 'wc1', 598, 1185, 655, 1225, 0, 0.42, 'porcelain'), bx(P, s, 'wc1_tank', 652, 1180, 668, 1230, 0.4, 0.35, 'porcelain'),
    bx(P, s, 'vanity2', 708, 1055, 773, 1150, 0.15, 0.7, 'cab'), bx(P, s, 'vanity2_top', 708, 1055, 773, 1150, 0.85, 0.03, 'counter'),
    bx(P, s, 'wc2', 722, 1185, 779, 1225, 0, 0.42, 'porcelain'), bx(P, s, 'wc2_tank', 708, 1180, 724, 1230, 0.4, 0.35, 'porcelain'),
    bx(P, s, 'shower_base', 770, 1260, 926, 1336, 0, 0.04, 'tile'), bx(P, s, 'shower_glass', 770, 1256, 926, 1260, 0.04, 1.95, 'glass'),
    bx(P, s, 'closet_shelf_br2', 947, 470, 1116, 538, 1.75, 0.03, 'cab_white'),
    bx(P, s, 'closet_shelf_p1', 944, 828, 1008, 906, 1.75, 0.03, 'cab_white'), bx(P, s, 'closet_shelf_p2', 1143, 828, 1226, 906, 1.75, 0.03, 'cab_white')]
spec['soffits'] = [dict(poly=[[1.2, 5.70], [4.682, 5.70], [4.682, 9.48], [1.2, 9.48]], z=KC),     # kitchen dropped ceiling
                   dict(poly=[[1.2, 11.38], [7.85, 11.38], [7.85, 11.83], [1.2, 11.83]], z=2.28)]   # bulkhead over north + angled windows
spec['rooms'] = [dict(name='Living / Dining', dims="10'4\" x 10'8\"", at=P(760, 265), at_f=[4.55, 10.9]),
                 dict(name='Kitchen', at=P(710, 595), at_f=[2.35, 7.3]),
                 dict(name='Bedroom 2', dims="10'0\" x 8'2\"", at=P(1105, 640), at_f=[6.25, 7.1]),
                 dict(name='Primary Bedroom', dims="10'0\" x 9'7\"", at=P(1105, 1065), at_f=[6.0, 3.85]),
                 dict(name='Bath', at=P(527, 1157)), dict(name='Bath', at=P(851, 1157)), dict(name='Entry', at=P(690, 962)),
                 dict(name='Mech', at=P(610, 815), small=True)]   # the W/D box carries its own label
# area lights sit at the main ceiling, so none over the kitchen's dropped ceiling
spec['lights'] = lights([(6.2, 10.2, 110), (3.3, 10.9, 70), (2.6, 3.8, 50), (4.1, 5.1, 40), (6.3, 6.4, 80), (6.3, 2.8, 90), (1.2, 2.0, 40), (3.6, 2.0, 40)])
spec['furniture'] = []   # leasing-plan furniture omitted
spec['dims'] = []
spec['views'] = [dict(name='top', top=True),
                 dict(name='living', pos=[4.0, 9.0, 1.55], look=[7.5, 11.3, 1.0], lens=14),
                 dict(name='kitchen', pos=[4.3, 10.6, 1.6], look=[1.4, 7.2, 1.0], lens=14),
                 dict(name='bedroom1', pos=[5.05, 3.95, 1.6], look=[7.4, 1.6, 0.8], lens=14),
                 dict(name='bedroom2', pos=[5.0, 7.35, 1.6], look=[7.6, 5.4, 0.9], lens=14)]
os.makedirs('specs/faves', exist_ok=True)
json.dump(spec, open('specs/verde_1208.json', 'w'), indent=1)

# ================================================================ James's layout, with our pieces
def F(t, label, x, y, rot=0, **kw): return dict(type=t, label=label, x=round(x, 3), y=round(y, 3), rot=round(rot, 2), **kw)
def togo(piece, x, y, rot, label):
    w, d = {'settee': (1.31, 1.02), 'corner': (1.02, 1.02), 'footstool': (0.87, 0.80)}[piece]
    return dict(type='togo', piece=piece, label=label, x=x, y=y, w=w, d=d, rot=rot)
SK = dict(w=1.92, d=2.15)
BOOKCASE = dict(w=0.90, d=0.35, h=1.80); CABINET = dict(w=0.80, d=0.40, h=1.00); CONSOLE = dict(w=1.50, d=0.40, h=0.50)
TALLBOY = dict(w=0.80, d=0.45, h=1.20); RUG = dict(w=2.44, d=1.52); PET = dict(w=0.60, d=0.60, h=0.20, round=True)

XW, XE, YN = fx(558.5), fx(1267), fy(105.5)          # kitchen west wall, east glass wall, north glass wall (inner faces)
XC = fx(623.5)                                       # kitchen counter front
XB, YT = fx(929), fy(455)                            # bedroom-2 block: west face, north face (= the TV wall)
# Batten island 84x36 in, long axis north-south: 42 in (1.067 m) from the counter front, south end in line with the TV wall
IW, ID = 2.134, 0.914
ix0 = XC + 1.067; IX = ix0 + ID / 2; IY = YT + IW / 2; ix1 = ix0 + ID
ST = 0.43; TUCK = 0.15                               # stools tucked 15 cm under the 25 cm overhang
SY = (IY - 0.375, IY + 0.375)
# Togo L in the north-east corner, 1 cm off the glass
cx, cy = XE - 0.51 - 0.01, YN - 0.51 - 0.01
# desk 2 against the angled window (Bay + pier view), squared to that wall
wa, wb = P(583, 121), P(843, 102); ang = math.degrees(math.atan2(wb[1] - wa[1], wb[0] - wa[0]))
ux, uy = math.cos(math.radians(ang)), math.sin(math.radians(ang)); nx, ny = uy, -ux   # inward normal (south)
dx0 = 2.25; ly = wa[1] + (dx0 - wa[0]) * math.tan(math.radians(ang))
inner = (dx0 + nx * 0.105, ly + ny * 0.105)
d2 = (inner[0] + nx * 0.31, inner[1] + ny * 0.31); c2 = (d2[0] + nx * 0.55, d2[1] + ny * 0.55)
YS = fy(813); YB2N = fy(545); XB2 = fx(942.5)        # bedroom 2: south face, north block face, west face
YP_S, YP_N = fy(1220), fy(908)                       # primary: south face, closet front
BED_X = 6.36; BED_Y = YP_S + SK['d'] / 2 + 0.005

james = [
    # ---- lounge: Togo L in the NE corner, footstool on the 8x5 rug, TV on its console against the bedroom-2 wall
    togo('corner', round(cx, 3), round(cy, 3), 0, 'Togo corner'),
    togo('settee', round(cx - 0.51 - 0.655, 3), round(cy, 3), 0, 'Togo 2-seat (north)'),
    togo('settee', round(cx, 3), round(cy - 0.51 - 0.655, 3), -90, 'Togo 2-seat (east)'),
    togo('footstool', 6.10, 10.04, 0, 'Togo footstool'),
    F('rug', 'Wool rug 8x5 ft', 6.15, 10.05, 0, label_at=(5.3, 9.45), **RUG),
    F('tallboy', 'Tallboy', XB + 0.405, YT + 0.23, 180, **TALLBOY),
    F('media_console', 'Media console', 6.27, YT + 0.205, 180, label_at=(6.27, YT + 0.27), **CONSOLE),
    F('tv_wall', '55in TV', 6.27, YT + 0.105, 180, w=1.22, d=0.05, z=0.62, stand=0.5, note='55" TV\n(on console)', note_at=(5.75, 9.1)),
    # ---- kitchen / dining: Batten island + four counter stools; the glass table and chairs are not used
    F('batten', 'Batten island', round(IX, 3), round(IY, 3), 90, w=IW, d=ID, h=0.914, label_at=(round(IX, 3), round(IY + 0.05, 3))),
    *[F('counter_stool', f'Counter stool {i+1}', ix0 - ST / 2 + TUCK, y, 90, w=ST, d=ST, h=0.66) for i, y in enumerate(SY)],
    *[F('counter_stool', f'Counter stool {i+3}', ix1 + ST / 2 - TUCK, y, -90, w=ST, d=ST, h=0.66) for i, y in enumerate(SY)],
    F('bookcase', 'Bookcase', XW + 0.18, 10.05, 90, **BOOKCASE),
    F('desk', 'Desk 2', d2[0], d2[1], ang, w=1.2, d=0.6),
    F('office_chair', 'Office chair 2', c2[0], c2[1], ang + 180, w=0.6, d=0.6),
    F('pet_bed', 'Pet bed', 3.35, 11.22, **PET),
    # ---- entry hall: herringbone cabinet as the drop zone, opposite the W/D closet
    F('cabinet', 'Herringbone cabinet', XB - 0.205, 5.05, -90, **CABINET),
    # ---- bedroom 2 = study: sleeper under the window (opens west, clear of the door), desk 1 on the west wall
    F('sofa', 'Sleeper sofa', XE - 0.45 - 0.005, YS + 1.0 + 0.05, -90, w=2.0, d=0.9, mat='fabric2'),
    F('desk', 'Desk 1', XB2 + 0.315, 5.90, 90, w=1.2, d=0.6, label_at=(XB2 + 0.36, 5.90)),
    F('office_chair', 'Office chair 1', XB2 + 0.92, 5.90, -90, w=0.6, d=0.6),
    # ---- primary: super king against the south wall, nightstands each side
    F('bed', 'Super king bed', BED_X, round(BED_Y, 3), 180, head='linen', throw='fabric2', **SK),
    F('nightstand', 'Nightstand', BED_X - 0.96 - 0.22, YP_S + 0.195, 180, w=0.40, d=0.38),
    F('nightstand', 'Nightstand', BED_X + 0.96 + 0.22, YP_S + 0.195, 180, w=0.40, d=0.38),
]
STYLE = [
    F('pendant', 'Plug-in pendant', round(IX, 3), 9.62, w=0.4, d=0.4, z=1.75),
    F('floor_lamp', 'Floor lamp', 5.25, 11.45, w=0.42, d=0.42),
    F('plant', 'Olive tree', 7.50, 8.90, w=0.5, d=0.5, h=1.6),
    F('plant', 'Croton', XW + 0.18, 10.05, w=0.4, d=0.4, h=0.55, z=1.8, kind='shrub', broad=True, pot='porcelain'),
    F('plant', 'Monstera', XB - 0.205, 5.25, w=0.45, d=0.45, h=0.7, z=1.0, kind='shrub', broad=True, pot='ceramic'),
    F('table_lamp', 'Lamp', BED_X - 1.18, YP_S + 0.195, w=0.32, d=0.32, z=0.6),
    F('table_lamp', 'Lamp', BED_X + 1.18, YP_S + 0.195, w=0.32, d=0.32, z=0.6),
    F('wallpaper', 'Peel-and-stick accent wall', BED_X, YP_S + 0.003, 180, w=3.0, d=0.004, mat='wp_sage'),
    F('art', 'Print (bed)', BED_X, YP_S + 0.02, 180, w=0.9, d=0.03, z=1.42, h=0.6, mat='art1'),
    F('art', 'Print (desk 1)', XB2 + 0.017, 5.90, 90, w=0.8, d=0.03, z=1.25, h=0.6, mat='art2'),
    F('art', 'Print (corridor)', XB - 0.017, 7.9, -90, w=0.6, d=0.03, z=1.3, h=0.8, mat='art1'),   # corridor wall, seen from the island
]
NOTE = ('\nPieces: super king 192x215; grey Togo (two 2-seaters 131x102, corner 102x102, footstool 87x80); 55" TV on the slatted media console 150x40 (no drilling);\n'
        'Batten island 213x91 with 4 counter stools 43x43 (unlabelled squares); two desks 120x60; sleeper sofa 200x90 (opens about 210 deep); tallboy 80x45;\n'
        'bookcase 90x35; herringbone cabinet 80x40; wool rug 8x5 ft; pet bed 60. Not used: the glass dining table and its four chairs (the island replaces them).\n'
        'No free-standing column in the 360 tour, so James\'s "P" is dropped. No private terrace in this unit: the primary has a window. Plan top faces about due south.\n'
        'Sizes in cm; red = clear gaps in cm (m over 2 m).')
DIMS = [[[XC, 8.75], [ix0, 8.75]],                        # island to counter front (42 in)
        [[ix1, 8.62], [XB, 8.62]],                        # island to bedroom-2 corner / TV wall end
        [[ix1, 10.0], [5.665, 10.0]],                     # island to Togo footstool
        [[6.40, YT + 0.405], [6.40, 9.64]],               # footstool to media console
        [[6.70, YT + 0.13], [6.70, cy - 0.51]],           # TV to the north settee's front
        [[XC, SY[1]], [ix0 - ST + TUCK, SY[1]], [0, 0.17]],   # behind the tucked stools, cook side
        [[XB2, 3.0], [BED_X - 0.96, 3.0]], [[BED_X + 0.96, 3.0], [XE, 3.0]],   # bed sides
        [[7.0, BED_Y + 1.075], [7.0, YP_N]],          # bed foot to closets
        [[XB2 + 1.21, 6.25], [XE - 0.905, 6.25]],         # bedroom 2: chair to sleeper front
        [[fx(806), 4.75], [XB - 0.405, 4.75]]]            # hall beside the cabinet
METRIC = [[[XW, 7.6], [XB, 7.6]],                         # kitchen wall to bedroom-2 wall (room labels carry the living size)
          [[5.15, YP_S], [5.15, YP_N], [0, -0.6]]]        # primary depth, south wall to closet fronts
for f in james:
    if f['label'].startswith('Togo 2-seat'): f['plan_label'] = 'Togo 2-seat'
fav = copy.deepcopy(spec)
fav.update(name='verde_1208_james', title='Verde #1208 — James\'s layout: Batten island, Togo L in the north-east corner',
           furniture=james + STYLE, dims=[], footnote=NOTE, smoke_alarm=[4.1, 4.4])
fav['views'] = [dict(name='top', top=True),
                dict(name='lounge_from_island', pos=[3.95, 9.3, 1.55], look=[7.3, 11.0, 0.7], lens=14),
                dict(name='island_from_togo', pos=[6.2, 10.5, 1.25], look=[2.8, 8.6, 0.9], lens=14),
                dict(name='tv_wall', pos=[6.6, 11.05, 1.3], look=[6.27, YT, 0.95], lens=15),
                dict(name='windows', pos=[4.9, 9.2, 1.5], look=[7.6, 11.4, 1.2], lens=14),
                dict(name='bedroom1', pos=[5.75, 4.05, 1.65], look=[6.9, 1.5, 0.6], lens=14),
                dict(name='bedroom2', pos=[5.85, 7.3, 1.6], look=[6.9, 5.1, 0.7], lens=14)]
json.dump(fav, open('specs/faves/verde_1208_james.json', 'w'), indent=1)

# ================================================================ check + plans
sys.path.insert(0, 'scripts'); from check_layouts import check
iss = check('verde_1208', fav['furniture']); print('verde_1208_james', 'OK' if not iss else iss)
os.makedirs('alt', exist_ok=True); os.makedirs('plans', exist_ok=True)
if '--noplans' not in sys.argv:
    subprocess.run([PY, 'scripts/plan.py', 'specs/verde_1208.json', 'plans/verde_1208_empty.png', '--nofurn'], check=True)
    p = copy.deepcopy(fav); p['furniture'] = james + [f for f in STYLE if f['type'] in ('pendant', 'wallpaper')]; p['dims'] = DIMS
    tmp = f'{TMP}/fave_1208.json'; json.dump(p, open(tmp, 'w'))
    subprocess.run([PY, 'scripts/plan.py', tmp, 'alt/fave_verde_1208_james.png'], check=True)
    p['dims'] = DIMS + METRIC; p['title'] += ' — metric'
    json.dump(p, open(tmp, 'w')); subprocess.run([PY, 'scripts/plan.py', tmp, 'alt/fave_verde_1208_james_metric.png', '--metric'], check=True)
