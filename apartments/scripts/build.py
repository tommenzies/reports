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
 'tv':mat('tv',(0.01,0.01,0.01),0.1),'plant':mat('plant',(0.12,0.3,0.1),0.7),
 'light':mat('light',(1,1,1),0.5,emit=((1,0.95,0.85),8)),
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
def local(cx,cy,rot,dx,dy):
    c,s=math.cos(math.radians(rot)),math.sin(math.radians(rot)); return cx+dx*c-dy*s, cy+dx*s+dy*c
def furn(f):
    t=f['type']; x,y,w,d,r=f['x'],f['y'],f['w'],f['d'],f.get('rot',0); nm=f.get('label',t)
    B=lambda n,dx,dy,ww,dd,z0,hh,m,bev=0.0: box(f'{nm}_{n}',*local(x,y,r,dx,dy),ww,dd,z0,hh,M[m],r,col_furn,bev)
    mt=f.get('mat')
    if t=='bed':   # headboard at +d/2 side (local +y)
        B('frame',0,-0.01,w-0.02,d-0.02,0.0,0.30,mt or 'wood_light'); B('mattress',0,-0.02,w-0.04,d-0.08,0.30,0.25,'linen',0.03)
        B('head',0,d/2-0.04,w,0.08,0.0,1.05,mt or 'wood_light')
        B('duvet',0,-0.18,w-0.02,d-0.55,0.55,0.05,'fabric2',0.02)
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
        if t=='tv_stand' and f.get('tv',True):
            tw=f.get('tv_w',1.45); B('tv',0,0,tw,0.05,hh+0.1,tw*0.5625,'tv'); B('tvst',0,0,0.3,0.2,hh,0.1,'black')
    elif t=='chair':
        B('seat',0,0,w,d,0.43,0.05,mt or 'wood_light'); B('back',0,d/2-0.03,w-0.02,0.04,0.48,0.42,mt or 'wood_light')
        for lg in [(-1,-1),(1,-1),(-1,1),(1,1)]: B(f'leg{lg}',lg[0]*(w/2-0.03),lg[1]*(d/2-0.03),0.03,0.03,0,0.43,'wood_dark')
    elif t=='office_chair':
        cyl(f'{nm}_base',x,y,w/2,0,0.06,M['black'],col_furn); cyl(f'{nm}_post',x,y,0.03,0.06,0.4,M['black'],col_furn)
        B('seat',0,0,w*0.8,d*0.8,0.46,0.08,mt or 'fabric'); B('back',0,d*0.38,w*0.8,0.06,0.54,0.55,mt or 'fabric')
    elif t=='rug': B('rug',0,0,w,d,0,0.012,mt or 'rug')
    elif t=='plant':
        cyl(f'{nm}_pot',x,y,w/2*0.7,0,0.35,M['cab_white'],col_furn); cyl(f'{nm}_leaf',x,y,w/2,0.35,f.get('h',1.2)-0.35,M['plant'],col_furn,12)
    elif t=='tv_wall':
        B('tv',0,0,w,0.05,f.get('z',1.0),w*0.5625,'tv')
    elif t=='piano':
        B('body',0,0,w,d,0,1.2,'black'); B('keys',0,-d/2-0.12,w-0.1,0.25,0.72,0.06,'porcelain')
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
