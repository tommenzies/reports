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
OWN=('bookcase','cabinet','media_console','tallboy','pet_bed')   # pieces from the current flat
DECOR=('wallpaper','art','mirror','table_lamp','floor_lamp','pendant','plant')
if furn:
    for f in spec.get('furniture',[]):
        t=f['type']; R=Affine2D().rotate_deg(f.get('rot',0)).translate(f['x'],f['y'])+ax.transData
        if t=='pendant': ax.add_patch(Circle((f['x'],f['y']),0.2,fc='none',ec='#b08a3e',ls=':',lw=1,zorder=8)); continue
        if t=='tv_wall':
            r=Rectangle((-f['w']/2,-0.04),f['w'],0.08,fc='#222',ec='none',zorder=7); r.set_transform(R); ax.add_patch(r)
            ax.text(*f.get('note_at',(f['x'],f['y'])),f.get('note','55" TV\n(mounted)'),fontsize=5.5,ha='center',va='center',color='#c0392b',zorder=11,bbox=dict(fc='white',ec='none',pad=0.4,alpha=0.85)); continue
        if t in('wallpaper','art','mirror'):
            col={'wallpaper':'#8aa17d' if f.get('mat')!='wp_clay' else '#c0785a','art':'#b0603c','mirror':'#9aa'}[t]
            r=Rectangle((-f['w']/2,-0.03),f['w'],0.06 if t=='wallpaper' else 0.05,fc=col,ec='none',zorder=6.5); r.set_transform(R); ax.add_patch(r); continue
        if t=='rug': col,ec,z='#e3d8c4','#cbbd a5'.replace(' ',''),1
        elif t=='togo': col,ec,z='#e2b49a','#8a4a2a',7
        elif t in OWN: col,ec,z='#ead7b0','#8a6a3a',7
        elif t in DECOR: col,ec,z='#cfe3c8' if t=='plant' else '#f4e3b5','#6c8a5e' if t=='plant' else '#b08a3e',7
        else: col,ec,z='#c9dbe9','#3c6e91',7
        if f.get('round') or t in('plant','office_chair','floor_lamp','table_lamp'):
            ax.add_patch(Circle((f['x'],f['y']),f['w']/2,fc=col,ec=ec,lw=0.9,alpha=0.9,zorder=z+(0.5 if t=='table_lamp' else 0)))
        else:
            r=Rectangle((-f['w']/2,-f['d']/2),f['w'],f['d'],fc=col,ec=ec,lw=0.9,alpha=0.9,zorder=z); r.set_transform(R); ax.add_patch(r)
            if t=='togo' and f.get('piece')!='footstool':   # show the back rolls
                bk=Rectangle((-f['w']/2,f['d']/2-0.3),f['w'],0.3,fc='#c98f70',ec='none',alpha=0.9,zorder=z); bk.set_transform(R); ax.add_patch(bk)
                if f.get('piece')=='corner':
                    bk=Rectangle((f['w']/2-0.3,-f['d']/2),0.3,f['d'],fc='#c98f70',ec='none',alpha=0.9,zorder=z); bk.set_transform(R); ax.add_patch(bk)
        if t not in('chair','nightstand','office_chair','counter_stool')+DECOR and not (t=='togo' and f.get('piece')!='settee' and False):
            lab=f.get('plan_label',f['label']); sz=f"{f['w']*100:.0f}x{f['d']*100:.0f} cm" if not f.get('round') else f"Ø{f['w']*100:.0f} cm"
            if t=='rug': lab=f['label']; sz=''
            tr=(f.get('rot',0)+90)%180-90; tr=tr if abs(tr)>45 and f['w']>f['d'] and f['d']<0.6 else (tr if abs(tr)<45 and f['d']<0.6 and t in OWN else 0)   # run labels along slim pieces
            ax.text(*f.get('label_at',(f['x'],f['y'])),lab+('\n'+sz if sz else ''),ha='center',va='center',fontsize=5.5,rotation=tr,color='#1f4e6e' if t!='rug' else '#9a8a70',zorder=8)
    for dd in spec.get('dims',[]):
        p0,p1=dd[0],dd[1]; off=dd[2] if len(dd)>2 else (0,0)   # optional label offset
        ax.annotate('',xy=p1,xytext=p0,arrowprops=dict(arrowstyle='<->',color='#c0392b',lw=0.9,shrinkA=0,shrinkB=0),zorder=10)
        L=math.hypot(p1[0]-p0[0],p1[1]-p0[1]); mx,my=(p0[0]+p1[0])/2+off[0],(p0[1]+p1[1])/2+off[1]
        ax.text(mx,my,f"{L:.2f} m" if L>=2 else f"{L*100:.0f}",fontsize=6.5,color='#c0392b',ha='center',va='center',zorder=11,bbox=dict(fc='white',ec='none',pad=0.5,alpha=0.85))
for r in spec.get('rooms',[]):
    at=r.get('at_f',r['at']) if furn else r['at']
    dm=r.get('dims')
    if dm and '--metric' in sys.argv:
        import re as _re; ft=[int(a)*0.3048+int(b)*0.0254 for a,b in _re.findall(r"(\d+)'(\d+)",dm)]; dm=f"{ft[0]:.2f} x {ft[1]:.2f} m"
    ax.text(at[0],at[1],r['name']+('\n'+dm if dm else ''),ha='center',va='center',
            fontsize=8 if r.get('small') else (9 if furn else 11),weight='bold',color='#333',zorder=9,
            bbox=dict(fc='white',ec='none',alpha=0.6,pad=1) if furn else None)
# scale bar + grid ticks
x0,y0=min(xs),min(ys)-0.9
for i in range(4):
    ax.add_patch(Rectangle((x0+i,y0),1,0.12,fc='#1d1d1f' if i%2==0 else 'white',ec='#1d1d1f',lw=0.8))
ax.text(x0,y0-0.25,'0',fontsize=8); ax.text(x0+4,y0-0.25,'4 m',fontsize=8,ha='center')
for i in (range(0,14,2) if not '--metric' in sys.argv else []):
    ft=i*0.3048; ax.plot([x0+5+ft]*2,[y0,y0+0.12],color='#1d1d1f',lw=0.8)
    ax.text(x0+5+ft,y0-0.25,f"{i}'",fontsize=8,ha='center')
if not '--metric' in sys.argv: ax.plot([x0+5,x0+5+12*0.3048],[y0,y0],color='#1d1d1f',lw=0.8)
if 'north' in spec:   # plan bearing of true north (degrees clockwise from the plan's top), for plans not drawn north-up
    _b=math.radians(spec['north']); _c=(max(xs)+0.35,max(ys)-0.55); _u=(math.sin(_b),math.cos(_b))
    ax.annotate('',xy=(_c[0]+_u[0]*0.4,_c[1]+_u[1]*0.4),xytext=(_c[0]-_u[0]*0.4,_c[1]-_u[1]*0.4),arrowprops=dict(arrowstyle='->'))
    ax.text(_c[0]+_u[0]*0.62,_c[1]+_u[1]*0.62,'N',ha='center',va='center',fontsize=11)
else: ax.annotate('N',xy=(max(xs)+0.3,max(ys)),xytext=(max(xs)+0.3,max(ys)-0.8),ha='center',arrowprops=dict(arrowstyle='->'),fontsize=11)
ax.set_title(spec['title']+('  —  with furniture' if furn else ''),fontsize=14,loc='left')
ax.text(min(xs),min(ys)-1.45,'Walls traced from the official floor plan (scaled to its labelled room dimensions) and checked against the 360° tour. '+
        (spec['footnote'] if spec.get('footnote') else 'Your pieces: super king, grey Togo (2 two-seaters, corner, footstool), 55" TV (mounted), two desks (assumed 120x60), glass dining table (assumed 140x80) + 4 chairs, sleeper sofa (assumed 200x90). Sizes in cm; red = clear gaps in cm.') if furn else 'Approximate; verify critical dimensions on site.',fontsize=7.5,color='#666',va='top' if furn and '\n' in spec.get('footnote','') else 'baseline')   # multi-line notes hang below the scale bar
if '--grid' in sys.argv:   # metre grid with coordinates, for briefing layout tools
    import numpy as np
    for gx in np.arange(math.floor(min(xs)),math.ceil(max(xs))+0.01,0.5):
        ax.axvline(gx,color='#4a90c2' if gx%1==0 else '#a8c8e0',lw=0.5 if gx%1==0 else 0.3,zorder=12,alpha=0.6)
        if gx%1==0: ax.text(gx,min(ys)-0.35,f'{gx:.0f}',ha='center',fontsize=7,color='#4a90c2'); ax.text(gx,max(ys)+0.15,f'{gx:.0f}',ha='center',fontsize=7,color='#4a90c2')
    for gy in np.arange(math.floor(min(ys)),math.ceil(max(ys))+0.01,0.5):
        ax.axhline(gy,color='#4a90c2' if gy%1==0 else '#a8c8e0',lw=0.5 if gy%1==0 else 0.3,zorder=12,alpha=0.6)
        if gy%1==0: ax.text(min(xs)-0.45,gy,f'{gy:.0f}',va='center',fontsize=7,color='#4a90c2')
    ax.text(max(xs)+0.1,min(ys)-0.35,'x (m)',fontsize=7,color='#4a90c2'); ax.text(min(xs)-0.5,max(ys)+0.15,'y (m)',fontsize=7,color='#4a90c2')
ax.set_xlim(min(xs)-0.6,max(xs)+0.8); ax.set_ylim(min(ys)-1.6,max(ys)+0.4); ax.set_aspect('equal'); ax.axis('off')
plt.savefig(out,bbox_inches='tight',facecolor='white'); print('saved',out)
