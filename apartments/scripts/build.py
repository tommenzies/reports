"""Build an apartment scene in Blender from a JSON spec, save .blend and render views.
usage: python build.py spec.json outdir [--samples N] [--views a,b] [--nofurn]"""
import bpy, bmesh, json, math, sys, os
from mathutils import Vector
args=sys.argv[1:]
spec=json.load(open(args[0])); out=args[1]
SAMPLES=int(args[args.index('--samples')+1]) if '--samples' in args else 96
VIEWS=args[args.index('--views')+1].split(',') if '--views' in args else None
FURN='--nofurn' not in args
H=spec.get('ceiling',2.74)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
# ---------- materials
def mat(name,col,rough=0.5,metal=0.0,alpha=1.0,trans=0.0,emit=None,noise=None):
    m=bpy.data.materials.get(name)
    if m: return m
    m=bpy.data.materials.new(name); m.use_nodes=True
    b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough
    b.inputs['Metallic'].default_value=metal
    if trans: b.inputs['Transmission Weight'].default_value=trans; b.inputs['IOR'].default_value=1.45
    if alpha<1: b.inputs['Alpha'].default_value=alpha
    if emit: b.inputs['Emission Color'].default_value=(*emit[0],1); b.inputs['Emission Strength'].default_value=emit[1]
    if noise:  # simple plank/stripe variation via wave+noise texture
        nt=m.node_tree; tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value=noise.get('scale',(1,1,1))
        wv=nt.nodes.new('ShaderNodeTexWave'); wv.wave_type='BANDS'; wv.bands_direction=noise.get('dir','X')
        wv.inputs['Scale'].default_value=noise.get('wave',2.0); wv.inputs['Distortion'].default_value=noise.get('dist',6)
        wv.inputs['Detail'].default_value=3
        ramp=nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color=(*noise['c0'],1); ramp.color_ramp.elements[1].color=(*noise['c1'],1)
        if 'pos' in noise: ramp.color_ramp.elements[0].position,ramp.color_ramp.elements[1].position=noise['pos']
        nt.links.new(tc.outputs['Object'],mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'],wv.inputs['Vector'])
        nt.links.new(wv.outputs['Fac'],ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'],b.inputs['Base Color'])
    return m
M={
 'wall':mat('wall',(0.86,0.86,0.84),0.8),
 'ceiling':mat('ceiling',(0.9,0.9,0.9),0.9),
 'floor':mat('floor',(0.62,0.48,0.32),0.45,noise={'c0':(0.66,0.52,0.36),'c1':(0.55,0.41,0.27),'wave':3,'dist':8,'scale':(1,6,1),'dir':'Y'}),
 'tile':mat('tile',(0.82,0.8,0.77),0.3),
 'glass':mat('glass',(0.9,0.95,1.0),0.0,trans=1.0),
 'frame':mat('frame',(0.04,0.04,0.045),0.4),
 'door':mat('door',(0.92,0.92,0.9),0.5),
 'cab':mat('cab',(0.66,0.55,0.42),0.5,noise={'c0':(0.68,0.57,0.44),'c1':(0.6,0.49,0.37),'wave':4,'dist':4,'scale':(1,1,4),'dir':'Z'}),
 'cab_white':mat('cab_white',(0.88,0.88,0.86),0.35),
 'counter':mat('counter',(0.9,0.89,0.86),0.25),
 'steel':mat('steel',(0.7,0.7,0.72),0.25,metal=1.0),
 'black':mat('black',(0.03,0.03,0.03),0.3),
 'porcelain':mat('porcelain',(0.95,0.95,0.95),0.15),
 'backsplash':mat('backsplash',(0.88,0.86,0.8),0.2),
 # furniture
 'fabric':mat('fabric',(0.16,0.19,0.23),0.9),'fabric2':mat('fabric2',(0.55,0.42,0.30),0.9),
 'linen':mat('linen',(0.93,0.92,0.89),0.9),'wood_dark':mat('wood_dark',(0.25,0.16,0.10),0.5),
 'wood_light':mat('wood_light',(0.45,0.30,0.17),0.5),'rug':mat('rug',(0.30,0.27,0.24),1.0),
 'tv':mat('tv',(0.01,0.01,0.01),0.1),'plant':mat('plant',(0.07,0.20,0.06),0.6),
 'light':mat('light',(1,1,1),0.5,emit=((1,0.95,0.85),8)),
 'togo':mat('togo',(0.20,0.20,0.195),0.95),'duvet':mat('duvet',(0.80,0.75,0.66),0.95),
 'mirror':mat('mirror',(0.95,0.95,0.95),0.02,metal=1.0),
 'brass':mat('brass',(0.78,0.58,0.30),0.3,metal=1.0),
 'shade':mat('shade',(0.95,0.9,0.8),0.8,emit=((1.0,0.85,0.6),3.0)),
 'ceramic':mat('ceramic',(0.82,0.78,0.70),0.35),
 'terracotta':mat('terracotta',(0.55,0.30,0.20),0.7),
 'rug_cream':mat('rug_cream',(0.78,0.74,0.66),1.0,noise={'c0':(0.80,0.76,0.68),'c1':(0.70,0.66,0.58),'wave':6,'dist':12,'scale':(1,1,1),'dir':'X'}),
 'rug_berber':mat('rug_berber',(0.80,0.76,0.68),1.0,noise={'c0':(0.82,0.78,0.70),'c1':(0.30,0.26,0.22),'wave':9,'dist':0.5,'scale':(1,1,1),'dir':'DIAGONAL'}),
 'wp_sage':mat('wp_sage',(0.50,0.56,0.46),0.9,noise={'c0':(0.47,0.53,0.43),'c1':(0.58,0.63,0.53),'wave':12,'dist':0.0,'scale':(1,1,1),'dir':'Y'}),
 'wp_clay':mat('wp_clay',(0.66,0.42,0.30),0.9,noise={'c0':(0.62,0.38,0.27),'c1':(0.72,0.50,0.38),'wave':1.5,'dist':14,'scale':(1,1,1),'dir':'Y'}),
 'art1':mat('art1',(0.7,0.4,0.3),0.8,noise={'c0':(0.85,0.80,0.70),'c1':(0.62,0.30,0.18),'wave':2.2,'dist':11,'scale':(1,1,1),'dir':'X'}),
 'art2':mat('art2',(0.3,0.4,0.5),0.8,noise={'c0':(0.88,0.86,0.80),'c1':(0.18,0.27,0.35),'wave':2.6,'dist':7,'scale':(1,1,1),'dir':'Y'}),
 'mango':mat('mango',(0.74,0.55,0.35),0.55,noise={'c0':(0.80,0.60,0.40),'c1':(0.64,0.45,0.28),'wave':3,'dist':10,'scale':(1,1,3),'dir':'Z'}),
 'herring':mat('herring',(0.24,0.25,0.26),0.6,noise={'c0':(0.22,0.23,0.24),'c1':(0.78,0.60,0.34),'wave':9,'dist':0,'scale':(1,1,1),'dir':'DIAGONAL','pos':(0.93,0.98)}),
 'herring_r':mat('herring_r',(0.24,0.25,0.26),0.6,noise={'c0':(0.22,0.23,0.24),'c1':(0.78,0.60,0.34),'wave':9,'dist':0,'scale':(-1,1,1),'dir':'DIAGONAL','pos':(0.93,0.98)}),
 'fur':mat('fur',(0.50,0.48,0.47),1.0),
 'book1':mat('book1',(0.55,0.20,0.12),0.7),'book2':mat('book2',(0.15,0.25,0.35),0.7),'book3':mat('book3',(0.85,0.80,0.70),0.7),'book4':mat('book4',(0.25,0.35,0.22),0.7),
}
col_furn=bpy.data.collections.new('Furniture'); sc.collection.children.link(col_furn)
col_arch=bpy.data.collections.new('Architecture'); sc.collection.children.link(col_arch)
col_ceil=bpy.data.collections.new('Ceiling'); sc.collection.children.link(col_ceil)
def link(o,c): c.objects.link(o)
def prism(name,pts,z0,z1,m,coll=None):
    me=bpy.data.meshes.new(name); bm=bmesh.new()
    vs=[bm.verts.new((x,y,z0)) for x,y in pts]
    try: f=bm.faces.new(vs)
    except ValueError: bm.free(); return None
    bmesh.ops.recalc_face_normals(bm,faces=[f])
    if f.normal.z>0: f.normal_flip()
    r=bmesh.ops.extrude_face_region(bm,geom=[f])
    top=[e for e in r['geom'] if isinstance(e,bmesh.types.BMVert)]
    bmesh.ops.translate(bm,verts=top,vec=(0,0,z1-z0))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    bm.to_mesh(me); bm.free()
    o=bpy.data.objects.new(name,me); o.data.materials.append(m); link(o,coll or col_arch); return o
def seg_rect(a,b,t):
    ax,ay=a; bx,by=b; dx,dy=bx-ax,by-ay; L=math.hypot(dx,dy); nx,ny=-dy/L*t/2,dx/L*t/2
    return [(ax+nx,ay+ny),(bx+nx,by+ny),(bx-nx,by-ny),(ax-nx,ay-ny)]
def box(name,cx,cy,w,d,z0,h,m,rot=0,coll=None,bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o=bpy.context.active_object; o.name=name
    for c in o.users_collection: c.objects.unlink(o)
    link(o,coll or col_arch)
    o.scale=(w,d,h); o.location=(cx,cy,z0+h/2); o.rotation_euler=(0,0,math.radians(rot))
    o.data.materials.append(m)
    if bevel:
        bpy.context.view_layer.objects.active=o; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        bv=o.modifiers.new('bv','BEVEL'); bv.width=bevel; bv.segments=3
    return o
def cyl(name,cx,cy,r,z0,h,m,coll=None,verts=32):
    bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=h,vertices=verts,location=(cx,cy,z0+h/2))
    o=bpy.context.active_object; o.name=name
    for c in o.users_collection: c.objects.unlink(o)
    link(o,coll or col_arch); o.data.materials.append(m); return o
# ---------- architecture
for i,p in enumerate(spec.get('walls',[])): prism(f'wall{i}',p,0,H,M['wall'])
for i,w in enumerate(spec.get('wall_segments',[])):
    prism(f'wseg{i}',seg_rect(w['a'],w['b'],w.get('t',0.125)),w.get('z0',0),w.get('z1',H),M['wall'])
for i,w in enumerate(spec.get('windows',[])):
    t=w.get('t',0.21); r=seg_rect(w['a'],w['b'],t)
    prism(f'win{i}_sill',r,0,w['sill'],M['wall']); prism(f'win{i}_head',r,w['head'],H,M['wall'])
    g=seg_rect(w['a'],w['b'],0.02); prism(f'win{i}_glass',g,w['sill'],w['head'],M['glass'])
    # frame: thin border + mullions
    a=Vector((*w['a'],0)); b=Vector((*w['b'],0)); L=(b-a).length; u=(b-a)/L
    for k,(z0,z1) in enumerate([(w['sill'],w['sill']+0.05),(w['head']-0.05,w['head'])]):
        prism(f'win{i}_fr{k}',seg_rect(w['a'],w['b'],0.07),z0,z1,M['frame'])
    for k,f in enumerate([0]+w.get('mullions',[])+[1]):
        p=a+u*(f*L); p0=p+u*(-0.03 if f>0 else 0); p1=p+u*(0.03 if f<1 else 0)
        if f==0: p1=p+u*0.05
        if f==1: p0=p-u*0.05
        prism(f'win{i}_m{k}',seg_rect(p0[:2],p1[:2],0.07),w['sill'],w['head'],M['frame'])
    # sill ledge
    prism(f'win{i}_ledge',seg_rect(w['a'],w['b'],t+0.04),w['sill']-0.02,w['sill'],M['wall'])
for i,d in enumerate(spec.get('doors',[])):
    t=d.get('t',0.125); head=d.get('head',2.13)
    prism(f'door{i}_hdr',seg_rect(d['a'],d['b'],t),head,H,M['wall'])
    typ=d.get('type','swing')
    a=Vector((*d['a'],0)); b=Vector((*d['b'],0)); L=(b-a).length; u=(b-a)/L; n=Vector((-u.y,u.x,0))*d.get('side',1)
    if typ=='swing':   # leaf open 90deg into 'side', hinged at a (or b)
        hinge=a if d.get('hinge','a')=='a' else b
        ang=d.get('open',85)
        dirv=(n*math.cos(math.radians(90-ang))+ (u if hinge is a else -u)*math.cos(math.radians(ang)))
        p1=hinge+dirv*(L-0.02)
        prism(f'door{i}_leaf',seg_rect(hinge[:2],p1[:2],0.04),0.01,head-0.01,M['door'])
    elif typ=='slider':
        prism(f'door{i}_leaf',seg_rect((a+n*0.03)[:2],(a+u*L*0.55+n*0.03)[:2],0.03),0.01,head-0.01,M['door'])
        prism(f'door{i}_leaf2',seg_rect((b-u*L*0.55-n*0.03)[:2],(b-n*0.03)[:2],0.03),0.01,head-0.01,M['door'])
    elif typ=='bifold':
        prism(f'door{i}_leaf',seg_rect((a+n*0.12)[:2],(a+u*0.12+n*0.25)[:2],0.03),0.01,head-0.01,M['door'])
        prism(f'door{i}_leaf2',seg_rect((b+n*0.12)[:2],(b-u*0.12+n*0.25)[:2],0.03),0.01,head-0.01,M['door'])
for i,f in enumerate(spec.get('floors',[])):
    prism(f'floor{i}',f['poly'],-0.02,0.0 if f.get('mat')!='tile' else 0.003,M[f.get('mat','floor')])
    prism(f'ceil{i}',f['poly'],f.get('ceiling',H),f.get('ceiling',H)+0.02,M['ceiling'],col_ceil)
for i,s in enumerate(spec.get('soffits',[])):
    prism(f'soffit{i}',s['poly'],s['z'],H,M['ceiling'],col_ceil)
for b in spec.get('boxes',[]):
    if b.get('shape')=='cyl': cyl(b['name'],b['x'],b['y'],b['w']/2,b.get('z',0),b['h'],M[b.get('mat','cab')])
    else: box(b['name'],b['x'],b['y'],b['w'],b['d'],b.get('z',0),b['h'],M[b.get('mat','cab')],b.get('rot',0),bevel=b.get('bevel',0))
gz=spec.get('ground_z',-12.0)
M['ground']=mat('ground',(0.12,0.13,0.11),0.9)
gp=prism('ground',[(-300,-300),(300,-300),(300,300),(-300,300)],gz-0.1,gz,M['ground'],col_ceil)
# ---------- furniture (parametric)
import random
def _own(o,m,smooth=True):
    for c in o.users_collection: c.objects.unlink(o)
    link(o,col_furn); o.data.materials.append(m)
    if smooth:
        for poly in o.data.polygons: poly.use_smooth=len(poly.vertices)<=4   # keep n-gon end caps flat
    return o
def roll(name,x,y,rot,length,r,z,m,axis='x'):
    rx,ry=(0,math.pi/2) if axis=='x' else (math.pi/2,0)
    bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=length,vertices=28,location=(x,y,z),rotation=(rx,ry,math.radians(rot)))
    o=bpy.context.active_object; o.name=name; return _own(o,m)
def sphere(name,x,y,z,r,m,sz=1.0):
    bpy.ops.mesh.primitive_ico_sphere_add(radius=r,subdivisions=4,location=(x,y,z))
    o=bpy.context.active_object; o.name=name; o.scale=(1,1,sz); return _own(o,m)
def lamp(name,x,y,z,w=25):
    ld=bpy.data.lights.new(name,'POINT'); ld.energy=w; ld.shadow_soft_size=0.12; ld.color=(1,0.82,0.6)
    o=bpy.data.objects.new(name,ld); o.location=(x,y,z); link(o,col_furn)
def local(cx,cy,rot,dx,dy):
    c,s=math.cos(math.radians(rot)),math.sin(math.radians(rot)); return cx+dx*c-dy*s, cy+dx*s+dy*c
def furn(f):
    t=f['type']; x,y,w,d,r=f['x'],f['y'],f['w'],f['d'],f.get('rot',0); nm=f.get('label',t)
    B=lambda n,dx,dy,ww,dd,z0,hh,m,bev=0.0: box(f'{nm}_{n}',*local(x,y,r,dx,dy),ww,dd,z0,hh,M[m],r,col_furn,bev)
    mt=f.get('mat')
    if t=='bed':   # headboard at +d/2 side (local +y)
        B('frame',0,-0.01,w-0.02,d-0.02,0.0,0.30,mt or 'linen'); B('mattress',0,-0.02,w-0.04,d-0.08,0.30,0.25,'linen',0.03)
        B('head',0,d/2-0.05,w+0.04,0.10,0.0,1.15,f.get('head','linen'),0.03)
        B('duvet',0,-0.2,w+0.05,d-0.5,0.40,0.17,'duvet',0.06)
        B('throw',0,-d/2+0.35,w+0.08,0.5,0.565,0.025,f.get('throw','togo'),0.012)
        for k in ([-1,1] if w>1.2 else [0]): B(f'pillow{k}',k*w/4,d/2-0.3,min(0.65,w/2-0.08),0.38,0.55,0.13,'linen',0.05)
    elif t=='sofa':  # back at +y
        B('base',0,-0.01,w-0.38,d-0.02,0.1,0.32,mt or 'fabric'); B('back',0,d/2-0.11,w-0.39,0.22,0.1,0.75,mt or 'fabric',0.04)
        B('armL',-w/2+0.1,0,0.2,d,0.1,0.55,mt or 'fabric',0.04); B('armR',w/2-0.1,0,0.2,d,0.1,0.55,mt or 'fabric',0.04)
        n=max(1,round((w-0.4)/0.75)); cw=(w-0.4)/n
        for k in range(n): B(f'seat{k}',-w/2+0.2+cw*(k+0.5),-0.08,cw-0.02,d-0.3,0.42,0.14,mt or 'fabric',0.05)
        for lg in [(-1,-1),(1,-1),(-1,1),(1,1)]: B(f'leg{lg}',lg[0]*(w/2-0.06),lg[1]*(d/2-0.06),0.04,0.04,0,0.1,'wood_dark')
    elif t=='sectional':  # L: main along x, chaise on side f['chaise'] ('L'/'R') extending -y
        cd=f.get('chaise_d',1.6); cw=f.get('chaise_w',0.9); side=-1 if f.get('chaise','R')=='L' else 1
        B('base',0,0,w,d,0.1,0.32,mt or 'fabric'); B('back',0,d/2-0.11,w,0.22,0.1,0.75,mt or 'fabric',0.04)
        B('ch',side*(w/2-cw/2),d/2-cd/2,cw,cd,0.1,0.32,mt or 'fabric')
        B('arm',-side*(w/2-0.1),0,0.2,d,0.1,0.55,mt or 'fabric',0.04)
        B('seat',0,-0.08,w-0.4,d-0.3,0.42,0.14,mt or 'fabric',0.05); B('chseat',side*(w/2-cw/2),d/2-cd/2-0.05,cw-0.1,cd-0.3,0.42,0.14,mt or 'fabric',0.05)
    elif t=='armchair':
        B('base',0,-0.01,w-0.3,d-0.02,0.1,0.32,mt or 'fabric2'); B('back',0,d/2-0.1,w-0.31,0.2,0.1,0.7,mt or 'fabric2',0.04)
        B('armL',-w/2+0.08,0,0.16,d,0.1,0.55,mt or 'fabric2',0.04); B('armR',w/2-0.08,0,0.16,d,0.1,0.55,mt or 'fabric2',0.04)
    elif t in('bookcase','cabinet','tallboy') and f.get('style','mango')=='mango':   # mango carcass on brass legs; back at +y
        hh=f.get('h',{'bookcase':1.8,'cabinet':1.0,'tallboy':1.2}[t]); lg=0.16 if t!='tallboy' else 0.10; rnd=random.Random(nm)
        for sx in(-1,1):
            for sy in(-1,1): cyl(f'{nm}_leg{sx}{sy}',*local(x,y,r,sx*(w/2-0.05),sy*(d/2-0.05)),0.014,0,lg,M['brass'],col_furn)
        B('back',0,d/2-0.01,w,0.02,lg,hh-lg,'mango'); B('top',0,0,w,d,hh-0.025,0.025,'mango'); B('base',0,0,w,d,lg,0.025,'mango')
        for sx in(-1,1): B(f'side{sx}',sx*(w/2-0.0125),0,0.025,d-0.002,lg+0.025,hh-lg-0.05,'mango')
        if t=='tallboy':
            n=5; hd=(hh-lg-0.05)/n; B('core',0,0.01,w-0.05,d-0.04,lg+0.025,hh-lg-0.05,'wood_dark')
            for k in range(n):
                z=lg+0.025+k*hd; B(f'dr{k}',0,-d/2+0.012,w-0.056,0.02,z+0.004,hd-0.008,'mango')
                B(f'pull{k}',0,-d/2-0.004,0.14,0.014,z+hd/2-0.007,0.014,'brass')
        else:
            dz=lg+0.025+(0.45 if t=='bookcase' else hh-lg-0.05)   # top of the herringbone door section
            B('core',0,0.01,w-0.05,d-0.04,lg+0.025,dz-lg-0.025,'wood_dark')
            for k,sx in enumerate((-1,1)): B(f'door{sx}',sx*(w/4-0.006),-d/2+0.012,w/2-0.034,0.02,lg+0.03,dz-lg-0.035,'herring' if k==0 else 'herring_r')
            if t=='bookcase':
                rows=4; rh=(hh-0.025-dz)/rows
                def books(x0,x1,z):
                    px=x0+0.01
                    while px<x1-0.04:
                        bw=rnd.uniform(0.022,0.045); bh=rnd.uniform(0.17,min(0.25,rh-0.04))
                        B(f'bk{z:.2f}_{px:.2f}',px+bw/2,0.0,bw,d*0.62,z,bh,f'book{rnd.randint(1,4)}'); px+=bw+0.002
                for k in range(rows):
                    z=dz+k*rh; B(f'sh{k}',0,0,w-0.05,d-0.02,z,0.02,'mango')
                    dv=(0.08 if k%2 else -0.1); B(f'dv{k}',dv,0,0.02,d-0.02,z+0.02,rh-0.02,'mango')
                    for (a,b) in ((-w/2+0.025,dv-0.01),(dv+0.01,w/2-0.025)):
                        if rnd.random()<0.25: cyl(f'{nm}_orn{k}{a:.1f}',*local(x,y,r,(a+b)/2,0),0.05,z+0.02,0.12,M['brass'],col_furn)
                        elif not(k==rows-1 and a<0): books(a,b,z+0.02)
                    if k==rows-1:   # a stack of design books lying flat
                        for j in range(6): B(f'stack{j}',(-w/2+dv)/2,0,0.26-0.01*j,0.2,z+0.02+j*0.03,0.028,f'book{(j%4)+1}')
    elif t=='media_console':   # slatted mango console on black legs; back at +y; soundbar and console on top
        hh=f.get('h',0.5); lg=0.1
        for sx in(-1,1):
            for sy in(-1,1): B(f'leg{sx}{sy}',sx*(w/2-0.14),sy*(d/2-0.08),0.035,0.035,0,lg,'black')
        B('body',0,0.01,w,d-0.02,lg,hh-lg,'mango',0.004); B('gap',0,-d/2+0.016,w-0.04,0.008,lg+0.02,hh-lg-0.04,'black')
        n=int((w-0.06)/0.036)
        for k in range(n): B(f'slat{k}',-w/2+0.03+0.036*(k+0.5),-d/2+0.006,0.02,0.012,lg+0.02,hh-lg-0.04,'mango')
        if f.get('kit',True):
            B('soundbar',0,-0.05,0.65,0.10,hh,0.07,'black'); B('xbox',w/2-0.13,0.04,0.15,0.15,hh,0.30,'black')
    elif t=='pet_bed':
        bpy.ops.mesh.primitive_torus_add(major_radius=w/2-0.085,minor_radius=0.085,location=(x,y,0.085),major_segments=40,minor_segments=16)
        o=bpy.context.active_object; o.name=f'{nm}_ring'; o.scale=(1,1,0.9); _own(o,M['fur']); cyl(f'{nm}_pad',x,y,w/2-0.1,0,0.07,M['fur'],col_furn)
    elif t in('table','dining_table','desk','coffee_table','side_table','nightstand','console','dresser','tv_stand','bookshelf','cabinet'):
        hh=f.get('h',{'dining_table':0.75,'table':0.75,'desk':0.75,'coffee_table':0.42,'side_table':0.55,'nightstand':0.6,'console':0.78,'dresser':0.85,'tv_stand':0.5,'bookshelf':1.8,'cabinet':0.9}[t])
        if t in('table','dining_table','desk','coffee_table','side_table'):
            if f.get('round'):
                cyl(f'{nm}_top',x,y,w/2,hh-0.04,0.04,M[mt or 'wood_light'],col_furn); cyl(f'{nm}_ped',x,y,0.06,0,hh-0.04,M['wood_dark'],col_furn)
            else:
                B('top',0,0,w,d,hh-0.04,0.04,mt or 'wood_light')
                for lg in [(-1,-1),(1,-1),(-1,1),(1,1)]: B(f'leg{lg}',lg[0]*(w/2-0.05),lg[1]*(d/2-0.05),0.05,0.05,0,hh-0.04,'wood_dark')
        else:
            B('body',0,0,w,d,0.05 if t!='bookshelf' else 0,hh-(0.05 if t!='bookshelf' else 0),mt or ('wood_dark' if t in('dresser','tv_stand','nightstand','console') else 'wood_light'),0.005)
        if t=='desk' and f.get('monitor',True):
            B('mon',0,d/2-0.16,0.62,0.025,hh+0.11,0.36,'tv'); B('monst',0,d/2-0.12,0.05,0.05,hh,0.12,'black')
            B('kb',0,-0.02,0.42,0.13,hh,0.02,'cab_white')
        if t=='tv_stand' and f.get('tv',True):
            tw=f.get('tv_w',1.45); B('tv',0,0,tw,0.05,hh+0.1,tw*0.5625,'tv'); B('tvst',0,0,0.3,0.2,hh,0.1,'black')
    elif t=='chair':
        B('seat',0,0,w,d,0.43,0.05,mt or 'wood_light'); B('back',0,d/2-0.03,w-0.02,0.04,0.48,0.42,mt or 'wood_light')
        for lg in [(-1,-1),(1,-1),(-1,1),(1,1)]: B(f'leg{lg}',lg[0]*(w/2-0.03),lg[1]*(d/2-0.03),0.03,0.03,0,0.43,'wood_dark')
    elif t=='office_chair':
        cyl(f'{nm}_base',x,y,w/2,0,0.06,M['black'],col_furn); cyl(f'{nm}_post',x,y,0.03,0.06,0.4,M['black'],col_furn)
        B('seat',0,0,w*0.8,d*0.8,0.46,0.08,mt or 'fabric'); B('back',0,d*0.38,w*0.8,0.06,0.54,0.55,mt or 'fabric')
    elif t=='rug': B('rug',0,0,w,d,0,0.012,mt or 'rug')
    elif t=='tv_wall':
        B('tv',0,0,w,0.045,f.get('z',1.0),w*0.5625,'tv')
        if f.get('stand'): B('stand',0,0,0.32,0.2,f['stand'],f.get('z',1.0)-f['stand'],'black')
        else: B('mount',0,0.03,0.4,0.03,f.get('z',1.0)+0.15,0.3,'black')
    elif t=='piano':
        B('body',0,0,w,d,0,1.2,'black'); B('keys',0,-d/2-0.12,w-0.1,0.25,0.72,0.06,'porcelain')
    elif t=='glass_table':   # glass top on a brown-wood frame
        hh=f.get('h',0.75); B('top',0,0,w,d,hh-0.012,0.012,'glass')
        B('apronL',0,-d/2+0.06,w-0.16,0.03,hh-0.10,0.085,'wood_dark'); B('apronR',0,d/2-0.06,w-0.16,0.03,hh-0.10,0.085,'wood_dark')
        for sx in(-1,1): B(f'apronE{sx}',sx*(w/2-0.08),0,0.03,d-0.12,hh-0.10,0.085,'wood_dark')
        for lg in [(-1,-1),(1,-1),(-1,1),(1,1)]: B(f'leg{lg}',lg[0]*(w/2-0.08),lg[1]*(d/2-0.06),0.05,0.05,0,hh-0.012,'wood_dark')
    elif t=='togo':   # Ligne Roset Togo-style modules; back at local +y (corner also at +x); front at -y
        m=M[mt or 'togo']; pc=f.get('piece','settee')
        if pc=='footstool':
            B('blk',0,0,w-0.04,d-0.04,0,0.22,mt or 'togo',0.07)
            for i,dy in enumerate([-d/3.2,0,d/3.2]): roll(f'{nm}_r{i}',*local(x,y,r,0,dy),r,w-0.06,0.105,0.235,m)
        else:
            B('seat',0,-0.04,w-0.04,d-0.1,0,0.27,mt or 'togo',0.08)
            for i,dy in enumerate([-d/2+0.13,-d/2+0.36]): roll(f'{nm}_s{i}',*local(x,y,r,0,dy),r,w-0.05-0.017*i,0.12,0.27,m)
            for i,(dy,z,rr) in enumerate([(d/2-0.30,0.40,0.13),(d/2-0.21,0.52,0.12),(d/2-0.14,0.62,0.09)]):
                roll(f'{nm}_b{i}',*local(x,y,r,0,dy),r,w-0.084-0.017*i,rr,z,m)
            B('backblk',0,d/2-0.15,w-0.05,0.28,0,0.6,mt or 'togo',0.08)
            if pc=='corner':
                for i,(dx,z,rr) in enumerate([(w/2-0.30,0.40,0.13),(w/2-0.21,0.52,0.12),(w/2-0.14,0.62,0.09)]):
                    roll(f'{nm}_c{i}',*local(x,y,r,dx,0),r,d-0.059-0.017*i,rr,z,m,axis='y')
                B('sideblk',w/2-0.15,0,0.28,d-0.05,0,0.6,mt or 'togo',0.08)
    elif t=='floor_lamp':
        cyl(f'{nm}_base',x,y,0.14,0,0.03,M['brass'],col_furn); cyl(f'{nm}_pole',x,y,0.012,0.03,1.32,M['brass'],col_furn)
        cyl(f'{nm}_shade',x,y,0.21,1.28,0.30,M['shade'],col_furn); lamp(f'{nm}_L',x,y,1.42,f.get('wl',35))
    elif t=='table_lamp':
        z=f.get('z',0.6); cyl(f'{nm}_base',x,y,0.07,z,0.28,M['ceramic'],col_furn); cyl(f'{nm}_shade',x,y,0.16,z+0.26,0.2,M['shade'],col_furn)
        lamp(f'{nm}_L',x,y,z+0.35,f.get('wl',15))
    elif t=='pendant':
        z=f.get('z',1.55); cyl(f'{nm}_cord',x,y,0.004,z+0.2,H-z-0.2,M['black'],col_furn)
        sphere(f'{nm}_globe',x,y,z,f.get('r',0.2),M['shade']); lamp(f'{nm}_L',x,y,z,f.get('wl',30))
    elif t=='mirror':   # leaning floor mirror, glass faces local -y
        B('frame',0,0,w,0.04,0,f.get('h',1.75),'brass'); B('glass',0,-0.022,w-0.06,0.004,0.03,f.get('h',1.75)-0.06,'mirror')
    elif t=='art':      # framed print hung at z (light frame: adhesive strips / small picture hooks)
        z=f.get('z',1.3); hh=f.get('h',0.9)
        B('frame',0,0,w+0.06,0.03,z-0.03,hh+0.06,f.get('frame','wood_dark')); B('canvas',0,-0.017,w,0.004,z,hh,mt or 'art1')
    elif t=='wallpaper': B('wp',0,0,w,0.004,0,f.get('h',H-0.01),mt or 'wp_sage')
    elif t=='shelves':  # open shelving with books, back at +y
        hh=f.get('h',1.8); n=f.get('n',5); rnd=random.Random(nm+str(x))
        for sx in(-1,1): B(f'side{sx}',sx*(w/2-0.015),0,0.03,d,0,hh,mt or 'wood_light')
        for k in range(n):
            z=k*(hh-0.03)/(n-1); B(f'sh{k}',0,0,w,d,z,0.03,mt or 'wood_light')
            if k<n-1:
                px=-w/2+0.05
                while px<w/2-0.12 and rnd.random()>0.05:
                    bw=rnd.uniform(0.02,0.05); bh=rnd.uniform(0.18,0.30)
                    if rnd.random()<0.12: px+=0.12; continue
                    B(f'bk{k}_{px:.2f}',px+bw/2,0.02,bw,d*0.75,z+0.03,bh,f'book{rnd.randint(1,4)}'); px+=bw+0.003
                    if px>w/2*rnd.uniform(0.3,1.0) and rnd.random()<0.3: break
    elif t=='plant':
        rnd=random.Random(nm+str(x)); hh=f.get('h',1.2); pr=w/2*0.6; z0=f.get('z',0)
        cyl(f'{nm}_pot',x,y,pr,z0,0.38 if not z0 else 0.24,M[f.get('pot','terracotta')],col_furn)
        if f.get('kind','tree')=='tree':
            cyl(f'{nm}_trunk',x,y,0.02,z0+0.3,hh*0.55,M['wood_dark'],col_furn)
            for i in range(22):
                a=rnd.uniform(0,6.28); rr=rnd.uniform(0.02,w/2*0.85)
                sphere(f'{nm}_f{i}',x+rr*math.cos(a),y+rr*math.sin(a),z0+hh*rnd.uniform(0.6,0.95),rnd.uniform(0.09,0.16),M['plant'],0.75)
        else:
            for i in range(16):
                a=rnd.uniform(0,6.28); rr=rnd.uniform(0,pr*0.75); lh=rnd.uniform(0.35,hh-0.38)
                o=box(f'{nm}_l{i}',x+rr*math.cos(a),y+rr*math.sin(a),0.085 if not f.get('broad') else 0.16,0.01,z0+(0.22 if z0 else 0.36),lh,M['plant'],math.degrees(a)+90,col_furn)
                o.rotation_euler[0]=rnd.uniform(-0.25,0.25); o.rotation_euler[1]=rnd.uniform(-0.25,0.25)
    elif t=='batten': import pieces_batten; pieces_batten.batten(f,dict(M=M,col_furn=col_furn))
    elif t=='counter_stool': import pieces_batten; pieces_batten.counter_stool(f,dict(M=M,col_furn=col_furn))
    else:
        B('box',0,0,w,d,0,f.get('h',0.8),mt or 'wood_light')
if FURN:
    for f in spec.get('furniture',[]): furn(f)
# ---------- lights & world
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True
bg=w.node_tree.nodes['Background']
sky=w.node_tree.nodes.new('ShaderNodeTexSky')
try: sky.sky_type='MULTIPLE_SCATTERING'
except Exception:
    try: sky.sky_type='NISHITA'
    except Exception: pass
try: sky.sun_elevation=math.radians(35); sky.sun_rotation=math.radians(spec.get('sun_rot',200))
except Exception: pass
w.node_tree.links.new(sky.outputs['Color'],bg.inputs['Color']); bg.inputs['Strength'].default_value=spec.get('sky_strength',0.35)
for i,l in enumerate(spec.get('lights',[])):
    ld=bpy.data.lights.new(f'L{i}','AREA'); ld.energy=l.get('w',120); ld.size=l.get('s',1.0); ld.color=(1,0.95,0.88)
    o=bpy.data.objects.new(f'L{i}',ld); o.location=(l['x'],l['y'],H-0.05); link(o,col_arch)
# ---------- render setup
sc.view_settings.exposure=spec.get('exposure',-1.1)
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=SAMPLES; sc.cycles.use_denoising=True
sc.cycles.max_bounces=6; sc.view_settings.view_transform='AgX'
try: sc.view_settings.look='AgX - Medium High Contrast'
except Exception: pass
sc.render.film_transparent=False
os.makedirs(out,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out,spec['name']+'.blend'))
def cam(name,pos,look,lens=16,ortho=None,res=(1600,1000)):
    cd=bpy.data.cameras.new(name); o=bpy.data.objects.new(name,cd); sc.collection.objects.link(o)
    o.location=pos; d=Vector(look)-Vector(pos); o.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
    if ortho: cd.type='ORTHO'; cd.ortho_scale=ortho
    else: cd.lens=lens
    cd.clip_start=0.05; sc.camera=o; sc.render.resolution_x,sc.render.resolution_y=res
    return o
for v in spec.get('views',[]):
    if VIEWS and v['name'] not in VIEWS: continue
    top=v.get('top',False)
    col_ceil.hide_render=top
    if top:
        xs=[p[0] for f in spec['floors'] for p in f['poly']]; ys=[p[1] for f in spec['floors'] for p in f['poly']]
        cx,cy=(min(xs)+max(xs))/2,(min(ys)+max(ys))/2; ext=max(max(xs)-min(xs),(max(ys)-min(ys))*1.6/1.0)+1.0
        c=cam(v['name'],(cx,cy,20),(cx,cy+0.0001,0),ortho=ext,res=(1600,1000))
    else:
        c=cam(v['name'],v['pos'],v['look'],v.get('lens',16))
    sc.render.filepath=os.path.join(out,f"{spec['name']}_{v['name']}.png")
    bpy.ops.render.render(write_still=True); print('rendered',v['name'],flush=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out,spec['name']+'.blend'))
