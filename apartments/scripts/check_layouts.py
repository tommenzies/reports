"""Collision check for layout JSON: pieces vs walls, window glazing, fixed fittings and each other."""
import json, math, sys, re
from shapely.geometry import Polygon, Point, LineString
from shapely.ops import unary_union
from shapely import affinity
def rect(f):
    if f.get('round'): return Point(f['x'],f['y']).buffer(f['w']/2)
    r=Polygon([(-f['w']/2,-f['d']/2),(f['w']/2,-f['d']/2),(f['w']/2,f['d']/2),(-f['w']/2,f['d']/2)])
    return affinity.translate(affinity.rotate(r,f.get('rot',0),origin=(0,0)),f['x'],f['y'])
def check(unit,furn):
    s=json.load(open(f'specs/{unit}.json'))
    walls=unary_union([Polygon(w).buffer(0) for w in s['walls']]+[LineString([w['a'],w['b']]).buffer(0.1) for w in s['windows']])
    solid_walls=unary_union([Polygon(w).buffer(0) for w in s['walls']])
    fx=[(b['name'],Polygon([(b['x']-b['w']/2,b['y']-b['d']/2),(b['x']+b['w']/2,b['y']-b['d']/2),(b['x']+b['w']/2,b['y']+b['d']/2),(b['x']-b['w']/2,b['y']+b['d']/2)]))
        for b in s['boxes'] if b.get('z',0)<0.5 and not b['name'].endswith(('_toe','_splash','_top','glass')) and b.get('shape')!='cyl']
    fx+=[(b['name'],Point(b['x'],b['y']).buffer(b['w']/2)) for b in s['boxes'] if b.get('shape')=='cyl']
    solid=[f for f in furn if f['type'] not in('rug','tv_wall','art','wallpaper','pendant','table_lamp') and f.get('z',0)<0.3]   # lamps and plants standing on other pieces don't count
    issues=[]
    for f in solid:
        g=rect(f); a=g.intersection(walls if f.get('h',1)>0.5 else solid_walls).area   # low pieces (≤50 cm) may sit under a 48 cm sill
        if a>0.005: issues.append(f"{f.get('label',f['type'])} into wall/window {a*1e4:.0f} cm²")
        for n,p in fx:
            a=g.intersection(p).area
            if a>0.005: issues.append(f"{f.get('label',f['type'])} into {n} {a*1e4:.0f} cm²")
    for i,f in enumerate(solid):
        for g in solid[i+1:]:
            if {f['type'],g['type']} in({'chair','glass_table'},{'chair','dining_table'},{'office_chair','desk'},{'counter_stool','batten'}): continue   # tucked under
            a=rect(f).intersection(rect(g)).area
            if a>0.005: issues.append(f"{f.get('label',f['type'])} overlaps {g.get('label',g['type'])} {a*1e4:.0f} cm²")
    return issues
if __name__=='__main__':
    src=sys.argv[1]; txt=open(src).read()
    L=json.loads(txt) if src.endswith('.json') else [json.loads(m) for m in re.findall(r'```json\s*(\{.*?\})\s*```',txt,re.S)]
    if isinstance(L,dict):   # a single furnished spec, e.g. specs/faves/verde_1208_james.json; unit = name up to the layout key, or --unit
        u=sys.argv[sys.argv.index('--unit')+1] if '--unit' in sys.argv else L.get('unit') or '_'.join(L['name'].split('_')[:2])
        L=[dict(unit=u,name=L.get('title',L['name']),furniture=L['furniture'])]
    for l in L:
        iss=check(l['unit'],l['furniture']); print(f"{l['unit']} | {l['name']}: {'OK' if not iss else str(len(iss))+' issues'}")
        for i in iss: print('   -',i)
