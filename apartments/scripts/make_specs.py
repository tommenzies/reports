"""Generate scene specs (metres) for both apartments from traced plan walls + hand-placed openings/fixtures/furniture."""
import json, math, cv2, numpy as np, sys, os
W='/tmp/claude-0/s/655408463740/scratchpad/work'
OUT='/home/user/reports/apartments/specs'
def conv(s,ox,oy): return lambda x,y:[round((x-ox)/s,3),round((oy-y)/s,3)]
def walls_from(js,P):
    from shapely.geometry import Polygon
    out=[]
    for w in json.load(open(js)):
        if w['area']<=100 or w['hole']: continue
        g=Polygon([P(x,y) for x,y in w['pts']]).buffer(0)
        for q in (g.geoms if hasattr(g,'geoms') else [g]):
            if q.area>0.002: out.append([[round(x,3),round(y,3)] for x,y in list(q.exterior.coords)[:-1]])
    return out
def floor_from(mask,P,spec,sc,ox,oy,k=15):
    m=cv2.imread(mask,0)
    px=lambda q:(int(round(q[0]*sc+ox)),int(round(oy-q[1]*sc)))
    for o in spec['windows']+spec['doors']: cv2.line(m,px(o['a']),px(o['b']),255,25)
    m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((k,k),np.uint8))
    ff=m.copy(); msk=np.zeros((m.shape[0]+2,m.shape[1]+2),np.uint8); cv2.floodFill(ff,msk,(0,0),128)
    m=np.where(ff==128,0,255).astype(np.uint8)
    cs,_=cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE); c=max(cs,key=cv2.contourArea)
    ap=cv2.approxPolyDP(c,3,True)[:,0,:]; return [P(x,y) for x,y in ap]
def rect(P,x0,y0,x1,y1): a=P(x0,y0); b=P(x1,y1); return [[a[0],a[1]],[b[0],a[1]],[b[0],b[1]],[a[0],b[1]]]
def bx(P,s,name,x0,y0,x1,y1,z,h,mat,**k):
    a=P(x0,y0); b=P(x1,y1); d=dict(name=name,x=round((a[0]+b[0])/2,3),y=round((a[1]+b[1])/2,3),w=round(abs(b[0]-a[0]),3),d=round(abs(b[1]-a[1]),3),z=z,h=h,mat=mat); d.update(k); return d
def kitchen_run(P,s,x0,x1,yw,yf,name,uppers=True,dirn=-1):
    """counter run along a wall: wall face at px y=yw, counter front at yf (px)"""
    o=[bx(P,s,name+'_base',x0,yw,x1,yf,0.1,0.78,'cab'),bx(P,s,name+'_toe',x0,yf-3*dirn,x1,yw,0,0.1,'black'),
       bx(P,s,name+'_top',x0,yw,x1,yf+2*dirn*-1,0.88,0.035,'counter')]
    if uppers:
        yu=yw+(yf-yw)*0.55
        o+= [bx(P,s,name+'_upper',x0,yw,x1,yu,1.45,0.85,'cab_white'),bx(P,s,name+'_splash',x0,yw,x1,yw+2*(1 if yf>yw else -1),0.915,0.535,'backsplash')]
    return o
def lights(pts): return [dict(x=x,y=y,w=w,s=1.2) for x,y,w in pts]
# =====================================================================  VERDE 1505
s=143.8; P=conv(s,80,1250); H=2.80
spec=dict(name='verde_1505',title='Verde #1505 — plan B13 (990 sq ft)',ceiling=H,sun_rot=160,ground_z=-45)
spec['walls']=walls_from(f'{W}/walls1505.json',P)
spec['floors']=[dict(poly=None,mat='floor'),dict(poly=rect(P,108,575,497,868),mat='tile'),dict(poly=rect(P,108,927,497,1222),mat='tile')]
SILL,HEAD=0.65,2.28
spec['windows']=[dict(a=P(400,105),b=P(707,105),sill=SILL,head=HEAD,mullions=[0.3]),
 dict(a=P(885,105),b=P(1192,105),sill=SILL,head=HEAD,mullions=[0.3]),
 dict(a=P(1362,105),b=P(1742,105),sill=SILL,head=HEAD,mullions=[0.25]),
 dict(a=P(1820,172),b=P(1820,523),sill=SILL,head=HEAD,mullions=[0.3]),
 dict(a=P(1820,692),b=P(1783,1043),sill=SILL,head=HEAD,mullions=[0.3])]
DH=2.44; T=0.125
spec['doors']=[
 dict(a=P(525,1236),b=P(662,1236),t=0.2,head=DH,hinge='a',side=1,label='Entry'),
 dict(a=P(506,1082),b=P(506,1196),head=DH,hinge='b',side=-1,label='Bath'),
 dict(a=P(360,565),b=P(472,565),head=DH,hinge='b',side=-1,label='Bath'),
 dict(a=P(540,621),b=P(655,621),head=DH,hinge='a',side=1,label='BR1'),
 dict(a=P(880,621),b=P(995,621),head=DH,hinge='a',side=1,label='BR2'),
 dict(a=P(770,813),b=P(868,813),head=DH,hinge='a',side=1,label='W/D'),
 dict(a=P(741,985),b=P(741,1083),head=DH,hinge='a',side=-1,label='Mech'),
 dict(a=P(740,152),b=P(740,288),head=DH,type='bifold',side=1,label='Closet'),
 dict(a=P(740,465),b=P(740,600),head=DH,type='bifold',side=1,label='Closet'),
 dict(a=P(1221,330),b=P(1221,575),head=DH,type='slider',side=1,label='Closet')]
spec['floors'][0]['poly']=floor_from(f'{W}/mask1505.png',P,spec,s,80,1250)
spec['boxes']=kitchen_run(P,s,1040,1457,1130,1040,'k',dirn=1)+[
 bx(P,s,'fridge_tall',941,803,1039,913,0,2.4,'cab'),
 bx(P,s,'range',1310,1130,1420,1045,0,0.92,'steel'),bx(P,s,'hood_mw',1310,1130,1420,1075,1.45,0.4,'steel'),
 bx(P,s,'sink',1120,1150,1210,1060,0.86,0.06,'steel'),
 bx(P,s,'wd',770,835,868,940,0,1.7,'porcelain'),bx(P,s,'mech_unit',790,990,858,1080,0,1.8,'cab_white'),
 bx(P,s,'shower_base',110,580,225,795,0,0.04,'porcelain'),bx(P,s,'shower_glass',225,580,229,795,0.04,1.95,'glass'),
 bx(P,s,'vanity1',365,780,497,865,0.15,0.7,'cab'),bx(P,s,'vanity1_top',365,780,497,865,0.85,0.03,'counter'),
 bx(P,s,'wc1',265,770,320,845,0,0.42,'porcelain'),bx(P,s,'wc1_tank',260,800,325,845,0.4,0.35,'porcelain'),
 bx(P,s,'tub',110,1015,210,1220,0,0.55,'porcelain'),
 bx(P,s,'vanity2',365,930,497,1015,0.15,0.7,'cab'),bx(P,s,'vanity2_top',365,930,497,1015,0.85,0.03,'counter'),
 bx(P,s,'wc2',265,945,320,1020,0,0.42,'porcelain'),bx(P,s,'wc2_tank',260,930,325,970,0.4,0.35,'porcelain'),
 bx(P,s,'closet_shelf1',750,125,830,600,1.75,0.03,'cab_white'),bx(P,s,'closet_shelf2',1230,322,1310,612,1.75,0.03,'cab_white')]
spec['soffits']=[dict(poly=rect(P,515,640,880,1100),z=2.45)]
spec['rooms']=[dict(name='Bedroom 1',dims="10'0\" x 11'3\"",at=P(400,505),at_f=[4.05,7.55]),dict(name='Bedroom 2',dims="8'3\" x 11'3\"",at=P(1080,420),at_f=[7.0,5.05]),
 dict(name='Living / Dining',dims="10'9\" x 23'1\"",at=P(1570,560),at_f=[9.75,3.85]),dict(name='Kitchen',at=P(1230,960)),dict(name='Bath',at=P(360,700)),
 dict(name='Bath',at=P(350,1110)),dict(name='Entry',at=P(625,1090)),dict(name='W/D',at=P(818,890),small=True)]
spec['lights']=lights([(3.0,6.1,90),(6.6,6.1,80),(10.3,6.0,110),(10.3,3.0,110),(8.2,2.0,70),(3.3,4.2,50),(4.5,2.1,50),(1.9,3.9,40),(1.9,1.0,40)])
# furniture (metres; rot deg CCW; local +y = back/headboard). Real pieces: UK super king, Togo (2 small settees, corner, footstool), 55" TV, 2 desks.
TG=dict(type='togo'); SK=dict(w=1.92,d=2.15)   # super king frame (180x200 mattress)
def togo(piece,x,y,rot,label):
    w,d={'settee':(1.31,1.02),'corner':(1.02,1.02),'footstool':(0.87,0.80)}[piece]; return dict(type='togo',piece=piece,label=label,x=x,y=y,w=w,d=d,rot=rot)
spec['furniture']=[
 # Bedroom 1: headboard on the only unbroken wall (west); 55 cm each side, 92 cm to the closets
 dict(type='wallpaper',label='Peel-and-stick accent wall',x=1.457,y=6.345,w=3.0,d=0.004,rot=-90,mat='wp_sage'),
 dict(type='rug',label='Rug 5x8',x=3.15,y=6.345,w=2.44,d=1.52,rot=90,mat='rug_berber'),
 dict(type='bed',label='Super king bed',x=2.535,y=6.345,rot=90,head='linen',throw='fabric2',**SK),
 dict(type='nightstand',label='Nightstand',x=1.66,y=5.13,w=0.40,d=0.38,rot=90),
 dict(type='nightstand',label='Nightstand',x=1.66,y=7.56,w=0.40,d=0.38,rot=90),
 dict(type='table_lamp',label='Lamp',x=1.66,y=5.13,w=0.32,d=0.32,z=0.6),dict(type='table_lamp',label='Lamp',x=1.66,y=7.56,w=0.32,d=0.32,z=0.6),
 dict(type='mirror',label='Leaning mirror',x=4.50,y=6.1,w=0.65,d=0.04,rot=-90),
 # Bedroom 2 = study 1: desk faces the north window (Bay Bridge view); shelving on the solid west wall
 dict(type='rug',label='Rug 5x8',x=6.6,y=6.3,w=2.44,d=1.52,rot=90,mat='rug_cream'),
 dict(type='sofa',label='Sleeper sofa',x=5.805,y=6.27,w=2.0,d=0.9,rot=90,mat='fabric2'),
 dict(type='desk',label='Desk 1',x=7.2,y=7.55,w=1.2,d=0.6,rot=0),
 dict(type='office_chair',label='Chair',x=7.2,y=6.92,w=0.6,d=0.6,rot=180),
 dict(type='art',label='Print',x=5.375,y=6.27,w=0.9,d=0.03,rot=90,z=1.3,h=0.65,mat='art2'),
 # Living: Togo L in the SW, every seat facing the water (north + east windows); TV on the pier between the east windows
 dict(type='rug',label='Rug 8x10',x=10.35,y=6.0,w=3.05,d=2.44,mat='rug_cream'),
 togo('corner',9.23,4.86,180,'Togo corner'),
 togo('settee',9.23,6.025,90,'Togo 2-seat'),
 togo('settee',10.395,4.86,180,'Togo 2-seat'),
 togo('footstool',10.35,6.0,0,'Togo footstool'),
 dict(type='tv_wall',label='55" TV, wall-mounted',x=11.96,y=4.47,w=1.21,d=0.05,rot=-90,z=0.78),
 dict(type='art',label='Print',x=8.715,y=6.0,w=1.0,d=0.03,rot=90,z=1.15,h=0.75,mat='art1'),
 # Desk 2: its own corner of the living room, facing the Bay through the north window
 dict(type='desk',label='Desk 2',x=11.3,y=7.55,w=1.2,d=0.6,rot=0),
 dict(type='office_chair',label='Chair',x=11.3,y=6.92,w=0.6,d=0.6,rot=180),
 dict(type='floor_lamp',label='Floor lamp',x=11.65,y=3.6,w=0.42,d=0.42),
 dict(type='plant',label='Olive tree',x=9.05,y=7.5,w=0.55,d=0.55,h=1.9),
 # Dining: your glass + brown-wood table by the angled (city) window, under a plug-in pendant
 dict(type='glass_table',label='Glass dining table',x=10.65,y=2.65,w=1.4,d=0.8,rot=90),
 dict(type='pendant',label='Plug-in pendant',x=10.65,y=2.65,w=0.4,d=0.4,z=1.6),
]+[dict(type='chair',label='Chair',x=10.65+sx*0.62,y=2.65+dy,w=0.45,d=0.5,rot=-90*sx,mat='wood_dark') for sx in(-1,1) for dy in(-0.35,0.35)]
spec['dims']=[[[2.0,4.83],[2.0,5.385]],[[2.0,7.305],[2.0,7.86]],[[3.61,5.9],[4.52,5.9]],[[9.74,5.45],[11.99,5.45]],
 [[10.65,3.35],[10.65,4.35]],[[11.05,4.6],[11.935,4.6]]]
spec['views']=[dict(name='top',top=True),
 dict(name='living',pos=[8.95,4.5,1.5],look=[11.6,7.4,0.7],lens=14),
 dict(name='tv_wall',pos=[9.3,5.95,1.25],look=[11.95,4.55,0.95],lens=14),
 dict(name='dining_kitchen',pos=[10.6,6.7,1.6],look=[9.3,1.6,0.8],lens=14),
 dict(name='bedroom1',pos=[4.3,5.0,1.6],look=[1.5,7.3,0.6],lens=14),
 dict(name='bedroom2',pos=[7.6,4.7,1.6],look=[5.9,7.7,0.8],lens=14)]
json.dump(spec,open(f'{OUT}/verde_1505.json','w'),indent=1)
# =====================================================================  CANYON 402
s=121.0; P=conv(s,79,1260); H=2.79
spec=dict(name='canyon_402',title='The Canyon #402 — plan B20 (1,009 sq ft)',ceiling=H,sun_rot=200,ground_z=-11)
spec['walls']=walls_from(f'{W}/wallsc402.json',P)
from shapely.geometry import Polygon, Point   # drop the traced free-standing column disc; the column box above replaces it
spec['walls']=[w for w in spec['walls'] if not (Polygon(w).area<0.4 and Polygon(w).distance(Point(*P(1695,628)))<0.05)]
spec['floors']=[dict(poly=None,mat='floor'),dict(poly=rect(P,129,735,378,1133),mat='tile'),dict(poly=rect(P,425,935,655,1230),mat='tile')]
SILL,HEAD=0.48,2.34
spec['windows']=[dict(a=P(207,117),b=P(484,184),sill=SILL,head=HEAD,mullions=[0.45]),
 dict(a=P(666,267),b=P(885,319),sill=SILL,head=HEAD,mullions=[0.5]),
 dict(a=P(1029,346),b=P(1299,412),sill=SILL,head=HEAD,mullions=[0.5]),
 dict(a=P(1445,440),b=P(1714,507),sill=SILL,head=HEAD,mullions=[0.5]),
 dict(a=P(1823,685),b=P(1823,962),sill=SILL,head=HEAD,mullions=[0.6])]
DH=2.44
spec['doors']=[
 dict(a=P(680,1243),b=P(795,1243),t=0.2,head=DH,hinge='a',side=1,label='Entry'),
 dict(a=P(855,1115),b=P(855,1215),head=DH,hinge='b',side=-1,label='W/D'),
 dict(a=P(853,912),b=P(853,1008),head=DH,hinge='b',side=-1,label='Coat'),
 dict(a=P(975,917),b=P(1055,917),head=DH,hinge='a',side=1,label='Pantry'),
 dict(a=P(662,1020),b=P(662,1115),head=DH,hinge='a',side=1,label='Bath'),
 dict(a=P(386,750),b=P(386,848),head=DH,hinge='a',side=-1,label='Bath'),
 dict(a=P(537,770),b=P(537,868),head=DH,hinge='b',side=-1,label='Primary'),
 dict(a=P(620,747),b=P(715,747),head=DH,hinge='a',side=1,label='BR2'),
 dict(a=P(597,430),b=P(597,530),head=DH,hinge='b',side=1,label='Closet'),
 dict(a=P(597,285),b=P(597,385),head=DH,hinge='b',side=1,label='Mech'),
 dict(a=P(130,628),b=P(355,628),head=DH,type='slider',side=1,label='Closet')]
spec['floors'][0]['poly']=floor_from(f'{W}/maskc402.png',P,spec,s,79,1260)
spec['boxes']=kitchen_run(P,s,1170,1590,1000,912,'k',dirn=-1)+[
 bx(P,s,'fridge_tall',1077,912,1168,1000,0,2.4,'cab'),
 bx(P,s,'pantry_shelves',972,925,1058,1000,0,2.2,'cab_white'),
 bx(P,s,'range',1420,1000,1515,918,0,0.92,'steel'),bx(P,s,'hood',1420,1000,1515,960,1.55,0.15,'steel'),
 bx(P,s,'sink',1250,990,1338,930,0.86,0.06,'steel'),
 # the leasing plan draws the column 70 cm off the east glass; the window panoramas show it tight against the east wall (face x 14.31)
 dict(name='column',shape='cyl',x=round(14.31-0.26,3),y=P(1695,628)[1],w=0.52,d=0.52,z=0,h=H-0.03,mat='wall'),
 bx(P,s,'wd',868,1122,950,1213,0,1.7,'porcelain'),bx(P,s,'mech_unit',505,285,585,385,0,1.8,'cab_white'),
 bx(P,s,'vanity_dbl',129,735,205,920,0.15,0.7,'cab_white'),bx(P,s,'vanity_dbl_top',129,735,205,920,0.85,0.03,'counter'),
 bx(P,s,'wc1',140,945,200,1000,0,0.42,'porcelain'),bx(P,s,'wc1_tank',129,950,150,995,0.4,0.35,'porcelain'),
 bx(P,s,'shower_base',190,1040,378,1133,0,0.04,'tile'),bx(P,s,'shower_glass',190,1036,378,1040,0.04,1.95,'glass'),
 bx(P,s,'wc2',455,945,510,1005,0,0.42,'porcelain'),bx(P,s,'wc2_tank',455,935,510,955,0.4,0.35,'porcelain'),
 bx(P,s,'vanity2',553,935,655,1005,0.15,0.7,'cab_white'),bx(P,s,'vanity2_top',553,935,655,1005,0.85,0.03,'counter'),
 bx(P,s,'tub',427,1135,605,1230,0,0.55,'porcelain'),
 bx(P,s,'closet_shelf_p',108,640,378,710,1.75,0.03,'cab_white'),bx(P,s,'closet_shelf_2',500,410,590,550,1.75,0.03,'cab_white'),
 bx(P,s,'coat_shelf',860,898,950,1028,1.75,0.03,'cab_white')]
spec['rooms']=[dict(name='Primary Bedroom',dims="10'3\" x 13'5\"",at=P(250,570),at_f=[2.75,5.75]),dict(name='Bedroom 2',dims="9'5\" x 11'8\"",at=P(700,610)),
 dict(name='Living / Dining',dims="22'9\" x 13'5\"",at=P(1100,825),at_f=[11.9,6.1]),dict(name='Kitchen',at=P(1335,880)),dict(name='Bath',at=P(290,890)),
 dict(name='Bath',at=P(540,1080)),dict(name='Entry',at=P(758,1108)),dict(name='Pantry',at=P(1015,985),small=True),dict(name='W/D',at=P(912,1170),small=True)]
spec['lights']=lights([(1.6,7.2,100),(5.8,5.9,90),(9.0,5.4,110),(12.2,4.8,110),(10.3,2.9,70),(4.4,3.1,50),(5.5,1.4,50),(1.7,3.3,40),(3.4,1.3,40)])
# north wall direction for angled pieces
ang=math.degrees(math.atan2(-(318-267),(885-666)))
spec['furniture']=[
 # Primary: headboard on the west wall; 99 cm to the east wall at the foot, so no dresser here (it would leave ~55 cm)
 dict(type='wallpaper',label='Peel-and-stick accent wall',x=0.211,y=7.32,w=4.06,d=0.004,rot=-90,mat='wp_clay'),
 dict(type='rug',label='Rug 5x8',x=1.95,y=7.3,w=2.44,d=1.52,rot=90,mat='rug_cream'),
 dict(type='bed',label='Super king bed',x=1.287,y=7.3,rot=90,head='linen',throw='fabric2',**SK),
 dict(type='nightstand',label='Nightstand',x=0.42,y=6.04,w=0.40,d=0.38,rot=90),
 dict(type='nightstand',label='Nightstand',x=0.42,y=8.56,w=0.40,d=0.38,rot=90),
 dict(type='table_lamp',label='Lamp',x=0.42,y=6.04,w=0.32,d=0.32,z=0.6),dict(type='table_lamp',label='Lamp',x=0.42,y=8.56,w=0.32,d=0.32,z=0.6),
 dict(type='mirror',label='Leaning mirror',x=3.32,y=6.55,w=0.65,d=0.04,rot=-90),
 dict(type='plant',label='Plant',x=3.0,y=8.45,w=0.45,d=0.45,h=1.3),
 # Bedroom 2 = study 1: desk faces the north window (ballpark view); shelving on the solid east wall
 dict(type='rug',label='Rug 5x8',x=5.85,y=6.0,w=2.44,d=1.52,rot=90,mat='rug_berber'),
 dict(type='desk',label='Desk 1',x=5.805,y=7.548,w=1.2,d=0.6,rot=-13.4),
 dict(type='office_chair',label='Chair',x=5.65,y=6.92,w=0.6,d=0.6,rot=166.6),
 dict(type='sofa',label='Sleeper sofa',x=6.757,y=5.7,w=2.0,d=0.9,rot=-90,mat='fabric2'),
 dict(type='shelves',label='Shelving',x=5.85,y=4.475,w=0.9,d=0.32,rot=180,h=1.8),
 dict(type='art',label='Print',x=7.19,y=5.7,w=0.9,d=0.03,rot=-90,z=1.3,h=0.65,mat='art1'),
 # Living: Togo L faces the Oracle Park windows; TV mounted on the pier between them, so view and screen share one direction
 dict(type='rug',label='Rug 8x10',x=10.3,y=5.25,w=3.05,d=2.44,mat='rug_berber'),
 togo('corner',9.61,4.47,180,'Togo corner'),
 togo('settee',10.775,4.47,180,'Togo 2-seat'),
 togo('settee',9.61,5.635,90,'Togo 2-seat'),
 togo('footstool',10.65,5.55,0,'Togo footstool'),
 dict(type='tv_wall',label='55" TV, wall-mounted',x=10.683,y=6.768,w=1.21,d=0.05,rot=-12.3,z=0.78),
 # Desk 2: its own corner at the west end of the living room, facing the ballpark; the Togo's back screens it
 dict(type='desk',label='Desk 2',x=8.10,y=7.056,w=1.2,d=0.6,rot=-13.7),
 dict(type='office_chair',label='Chair',x=7.95,y=6.43,w=0.6,d=0.6,rot=166.3),
 dict(type='floor_lamp',label='Floor lamp',x=8.75,y=6.55,w=0.42,d=0.42),
 dict(type='art',label='Print',x=7.345,y=5.0,w=1.0,d=0.03,rot=90,z=1.2,h=0.75,mat='art2'),
 dict(type='plant',label='Olive tree',x=13.95,y=5.95,w=0.55,d=0.55,h=1.9),
 # Dining: your glass + brown-wood table by the east window, past the column
 dict(type='glass_table',label='Glass dining table',x=13.15,y=3.65,w=1.4,d=0.8,rot=90),
 dict(type='pendant',label='Plug-in pendant',x=13.15,y=3.65,w=0.4,d=0.4,z=1.6),
]+[dict(type='chair',label='Chair',x=13.15+sx*0.62,y=3.65+dy,w=0.45,d=0.5,rot=-90*sx,mat='wood_dark') for sx in(-1,1) for dy in(-0.35,0.35)]
spec['dims']=[[[2.36,7.0],[3.347,7.0]],[[10.4,2.876],[10.4,3.96]],[[11.1,4.98],[11.1,6.71]],[[0.9,5.28],[0.9,6.345]],
 [[11.43,4.2],[12.28,4.2]],[[8.25,6.1],[9.10,6.1]]]
spec['views']=[dict(name='top',top=True),
 dict(name='living',pos=[12.6,3.25,1.55],look=[8.0,6.3,0.7],lens=14),
 dict(name='tv_wall',pos=[10.0,3.3,1.45],look=[10.9,7.2,0.9],lens=14),
 dict(name='dining_kitchen',pos=[7.75,4.4,1.6],look=[13.6,4.4,0.9],lens=14),
 dict(name='bedroom1',pos=[3.0,5.45,1.6],look=[0.6,8.3,0.6],lens=14),
 dict(name='bedroom2',pos=[4.75,4.7,1.6],look=[6.6,7.4,0.8],lens=14)]
json.dump(spec,open(f'{OUT}/canyon_402.json','w'),indent=1)
print('ok')
