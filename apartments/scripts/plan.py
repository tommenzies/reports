"""Draw a 2D floor plan (PNG) from a spec: walls, windows, door swings, fixtures, furniture, labels, scale."""
import json, sys, math
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Arc, Circle, Rectangle
from matplotlib.transforms import Affine2D
spec=json.load(open(sys.argv[1])); out=sys.argv[2]; furn='--nofurn' not in sys.argv
fig,ax=plt.subplots(figsize=(16,11),dpi=130)
xs=[p[0] for f in spec['floors'] for p in f['poly']]; ys=[p[1] for f in spec['floors'] for p in f['poly']]
for f in spec['floors']:
    ax.add_patch(Polygon(f['poly'],closed=True,fc='#f3ead9' if f.get('mat')!='tile' else '#e6e8ea',ec='none',zorder=0))
for w in spec['walls']: ax.add_patch(Polygon(w,closed=True,fc='#1d1d1f',ec='#1d1d1f',lw=0.5,zorder=5))
def seg_poly(a,b,t):
    dx,dy=b[0]-a[0],b[1]-a[1]; L=math.hypot(dx,dy); nx,ny=-dy/L*t/2,dx/L*t/2
    return [(a[0]+nx,a[1]+ny),(b[0]+nx,b[1]+ny),(b[0]-nx,b[1]-ny),(a[0]-nx,a[1]-ny)]
for w in spec.get('windows',[]):
    ax.add_patch(Polygon(seg_poly(w['a'],w['b'],w.get('t',0.21)),fc='white',ec='#1d1d1f',lw=0.8,zorder=5))
    ax.plot([w['a'][0],w['b'][0]],[w['a'][1],w['b'][1]],color='#4a90c2',lw=2,zorder=6)
for d in spec.get('doors',[]):
    a,b=d['a'],d['b']; L=math.hypot(b[0]-a[0],b[1]-a[1]); ux,uy=(b[0]-a[0])/L,(b[1]-a[1])/L; nx,ny=-uy*d.get('side',1),ux*d.get('side',1)
    typ=d.get('type','swing')
    if typ=='swing':
        h=a if d.get('hinge','a')=='a' else b; sgn=1 if h is a else -1
        tip=(h[0]+nx*L,h[1]+ny*L); ax.plot([h[0],tip[0]],[h[1],tip[1]],color='#555',lw=1.2,zorder=6)
        a0=math.degrees(math.atan2(sgn*uy,sgn*ux)); a1=math.degrees(math.atan2(ny,nx))
        lo,hi=sorted([a0,a1]); 
        if hi-lo>180: lo,hi=hi,lo+360
        ax.add_patch(Arc(h,2*L,2*L,theta1=lo,theta2=hi,color='#888',lw=0.8,ls='--',zorder=6))
    else:
        ax.plot([a[0]+nx*0.05,b[0]+nx*0.05],[a[1]+ny*0.05,b[1]+ny*0.05],color='#555',lw=1.2,zorder=6)
for b in spec.get('boxes',[]):
    if b['name'].endswith(('_toe','_splash','_upper','_top','hood','hood_mw','_tank','glass')) or 'shelf' in b['name']: continue
    if b.get('shape')=='cyl': ax.add_patch(Circle((b['x'],b['y']),b['w']/2,fc='#1d1d1f',zorder=5)); continue
    r=Rectangle((b['x']-b['w']/2,b['y']-b['d']/2),b['w'],b['d'],fc='#ffffff',ec='#777',lw=0.7,zorder=3)
    ax.add_patch(r)
    lab={'range':'Range','fridge_tall':'Ref.','sink':'Sink','wd':'W/D','tub':'Tub','shower_base':'Shower','pantry_shelves':'Pantry'}.get(b['name'])
    if lab: ax.text(b['x'],b['y'],lab,ha='center',va='center',fontsize=6.5,color='#555',zorder=4)
if furn:
    for f in spec.get('furniture',[]):
        if f['type']=='rug':
            col,ec,z='#d9cbb5','none',1
        else: col,ec,z='#c9dbe9','#3c6e91',7
        if f.get('round') or f['type'] in('plant','office_chair'):
            ax.add_patch(Circle((f['x'],f['y']),f['w']/2,fc=col,ec=ec,lw=0.9,alpha=0.9,zorder=z))
        else:
            r=Rectangle((-f['w']/2,-f['d']/2),f['w'],f['d'],fc=col,ec=ec,lw=0.9,alpha=0.9,zorder=z)
            r.set_transform(Affine2D().rotate_deg(f.get('rot',0)).translate(f['x'],f['y'])+ax.transData); ax.add_patch(r)
        if f['type'] not in('chair','nightstand','plant','office_chair','rug'):
            ax.text(f['x'],f['y'],f"{f['label']}\n{f['w']*39.37:.0f}\"x{f['d']*39.37:.0f}\"",ha='center',va='center',fontsize=6,color='#1f4e6e',zorder=8,
                    rotation=0)
for r in spec.get('rooms',[]):
    ax.text(r['at'][0],r['at'][1],r['name']+('\n'+r['dims'] if r.get('dims') else ''),ha='center',va='center',
            fontsize=8 if r.get('small') else 11,weight='bold',color='#333',zorder=9,
            bbox=dict(fc='white',ec='none',alpha=0.6,pad=1) if furn else None)
# scale bar + grid ticks
x0,y0=min(xs),min(ys)-0.9
for i in range(4):
    ax.add_patch(Rectangle((x0+i,y0),1,0.12,fc='#1d1d1f' if i%2==0 else 'white',ec='#1d1d1f',lw=0.8))
ax.text(x0,y0-0.25,'0',fontsize=8); ax.text(x0+4,y0-0.25,'4 m',fontsize=8,ha='center')
for i in range(0,14,2):
    ft=i*0.3048; ax.plot([x0+5+ft]*2,[y0,y0+0.12],color='#1d1d1f',lw=0.8)
    ax.text(x0+5+ft,y0-0.25,f"{i}'",fontsize=8,ha='center')
ax.plot([x0+5,x0+5+12*0.3048],[y0,y0],color='#1d1d1f',lw=0.8)
ax.annotate('N',xy=(max(xs)+0.3,max(ys)),xytext=(max(xs)+0.3,max(ys)-0.8),ha='center',arrowprops=dict(arrowstyle='->'),fontsize=11)
ax.set_title(spec['title']+('  —  with furniture' if furn else ''),fontsize=14,loc='left')
ax.text(min(xs),min(ys)-1.45,'Walls traced from the official floor plan (scaled to its labelled room dimensions) and checked against the 360° tour. '+
        ('Furniture is a placeholder set; sizes in inches.' if furn else 'Approximate; verify critical dimensions on site.'),fontsize=7.5,color='#666')
ax.set_xlim(min(xs)-0.6,max(xs)+0.8); ax.set_ylim(min(ys)-1.6,max(ys)+0.4); ax.set_aspect('equal'); ax.axis('off')
plt.savefig(out,bbox_inches='tight',facecolor='white'); print('saved',out)
