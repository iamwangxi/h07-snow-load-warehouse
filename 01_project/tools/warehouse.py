"""H07. Procedural scene for an original fictional warehouse animation.
Dimensions and masses are animation parameters.
Run in a clean output directory with Python 3.11 and bpy 4.5.9.
Use --out run --save, or add --paint all for an OptiX render.
Run --test light or --test braced with a different output directory.
"""
import bpy as b
import math
import json
from pathlib import Path

FRAMES = 96
def build_rig(case):
    b.ops.wm.read_factory_settings(use_empty=True)
    sc=b.context.scene
    sc.render.fps=24
    sc.frame_start=1
    sc.frame_end=FRAMES
    def new(name, pos, data=None):
        ob=b.data.objects.new(name,data)
        sc.collection.objects.link(ob)
        ob.location=pos
        b.context.view_layer.objects.active=ob
        return ob
    def box(name, pos, size, mass=0, slope=0):
        mesh=b.data.meshes.new(name)
        x,y,z=[v*0.5 for v in size]
        mesh.from_pydata([(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)],[],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
        mesh.update()
        a=new(name,pos,mesh)
        a.rotation_euler.y=slope
        b.ops.rigidbody.object_add()
        r=a.rigid_body
        r.type='ACTIVE' if mass else 'PASSIVE'
        r.mass=mass or 1
        r.collision_shape='BOX'
        r.use_margin=True
        r.collision_margin=0.003
        r.friction=0.68
        r.restitution=0.025
        r.linear_damping=0.055
        r.angular_damping=0.22
        return a
    ground=box('Floor',(0,0,-0.12),(21,24,0.24))
    def link(name, pos, body, limit, hinge=False):
        ob=new(name,pos)
        ob.empty_display_size=0.1
        if hinge:ob.rotation_euler.x=math.pi/2
        b.ops.rigidbody.constraint_add()
        con=ob.rigid_body_constraint
        con.type='HINGE' if hinge else 'FIXED'
        con.object1=body
        con.object2=ground
        con.disable_collisions=False
        con.use_breaking=limit is not None
        if limit is not None:con.breaking_threshold=limit
    roof=[];loft=[];snow=[];packs=[];chips=[]
    for i in range(5):
        y=(i-2)*1.52
        a=box('Roof %02d'%i,(1.79,y,5.9),(3.56,1.493,0.185),1.3,0.18)
        link('Outer eave %02d'%i,(3.52,y,5.585),a,(1.26,1.57,2.42,1.39,3.10)[i],True)
        link('Ridge seat %02d'%i,(0.20,y,6.19),a,None if case=='braced' else 0.37)
        roof.append(a)
        floor=box('Loft %02d'%i,(1.72,y,3.38),(3.37,1.50,0.18),1.55)
        link('Loft seat %02d'%i,(1.72,y,3.38),floor,1.6)
        loft.append(floor)
        # Three separate loaded snow pieces and ten loose fragments per bay.
        split,small=3,10
        import random
        rng=random.Random(132+i)
        mass=0.05 if case=='light' else (2.85,4.1,4.7,3.9,0.18)[i]
        for j in range(split):
            dx=(j-(split-1)*.5)*1.98/split
            drift=box('Drift %02d.%d'%(i,j),(1.22+math.cos(.18)*dx,y,6.37+(0.335,0.24,0.12,0.34,0.05)[i]-math.sin(.18)*dx),
                     (1.98/split-.012,1.41,.44),mass/split,.18)
            packs.append(drift)
            if j==1:snow.append(drift)
        for k in range(small):
            dx=1.12+.22*(k//5)
            dy=(k%5-2)*.26
            edge=rng.uniform(.121,.211)
            chips.append(box('Ice %02d.%02d'%(i,k),(1.22+math.cos(.18)*dx,y+dy,6.37+(0.335,0.24,0.12,0.34,0.05)[i]-math.sin(.18)*dx-.04+rng.uniform(0,.172)),(edge,edge,edge),.008,.18))
    world=sc.rigidbody_world
    world.substeps_per_frame=12
    world.time_scale=0.60
    world.solver_iterations=28
    pc=world.point_cache
    pc.frame_start=1;pc.frame_end=FRAMES
    return sc,pc,roof,loft,snow,packs,chips

def bake(case,sc,pc,roof,loft,snow,packs,chips):
    sc.frame_set(1)
    with b.context.temp_override(scene=sc, point_cache=pc):
        b.ops.ptcache.bake(bake=True)
    assert pc.is_baked and not any(x.animation_data for x in roof+loft+snow)
    trace=[]; motion=[]
    bodies=roof+loft+packs+chips
    assert all(o.animation_data is None and not o.rigid_body.kinematic for o in bodies)
    for fr in range(1,FRAMES+1):
        sc.frame_set(fr)
        motion.append([[round(c,7) for c in (*o.matrix_world.translation,*o.matrix_world.to_quaternion())] for o in bodies])
        trace.append([[round(obj.matrix_world.translation.z,5) for obj in layer] for layer in (roof,loft,snow)])
    first=[[next((f+1 for f,v in enumerate(trace) if round(trace[0][j][i]*100000)-round(v[j][i]*100000)>12000),None) for i in range(5)] for j in (0,1)]
    print('RESULT',case,'roof',first[0],'loft',first[1],flush=True)
    sc.frame_set(1)
    return dict(first=first,z=trace,names=[o.name for o in bodies],sizes=[[round(float(max(v.co[a] for v in o.data.vertices)-min(v.co[a] for v in o.data.vertices)),6) for a in range(3)] for o in bodies],motion=motion)

import random, argparse
from functools import lru_cache
from mathutils import Vector
from math import sin,cos,pi
rng=random.Random(1207)
opt=argparse.ArgumentParser()
opt.add_argument('--out',type=Path,required=True)
opt.add_argument('--test',choices=('main','braced','light'),default='main')
opt.add_argument('--save',action='store_true')
opt.add_argument('--samples',type=int,default=64)
opt.add_argument('--percent',type=int,default=100)
opt.add_argument('--paint',default='')
args=opt.parse_args()
out=args.out
out.mkdir(parents=True,exist_ok=False)
rig=build_rig(args.test)
sc=b.context.scene
sc.name='H07 | Freight depot'
sc.unit_settings.system='METRIC'
sc.render.engine='CYCLES'
sc.cycles.samples=args.samples
sc.cycles.use_adaptive_sampling=False
sc.cycles.device='GPU'
sc.cycles.use_denoising=True
sc.cycles.denoiser='OPENIMAGEDENOISE'
sc.cycles.denoising_use_gpu=True
sc.cycles.max_bounces=4
sc.cycles.diffuse_bounces=2
sc.render.resolution_x=1280
sc.render.resolution_y=720
sc.render.resolution_percentage=args.percent
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGB'
sc.render.image_settings.color_depth='16'
sc.render.image_settings.compression=32
sc.render.filepath='//../04_render/wide/H07_'
sc.render.threads_mode='FIXED';sc.render.threads=4
sc.render.use_persistent_data=True
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.world=b.data.worlds.new('Cold skylight');sc.world.use_nodes=True
bg=sc.world.node_tree.nodes.get('Background')
bg.inputs['Color'].default_value=(.445,.62,.86,1)
bg.inputs['Strength'].default_value=.50

def collection(name):
    g=b.data.collections.new(name)
    sc.collection.children.link(g)
    return g
wood=collection('02 | Timber and doors')
detail=collection('03 | Freight and fittings')
land=collection('04 | Alpine yard')
lights=collection('05 | Camera and light')
def mat(name,c,rough=.68,metal=0,grain=False,lit=0):
    m=b.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True
    n=m.node_tree.nodes;l=m.node_tree.links
    shader=n.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(*c,1)
    shader.inputs['Metallic'].default_value=metal;shader.inputs['Roughness'].default_value=rough
    if lit:
        shader.inputs['Emission Color'].default_value=(*c,1)
        shader.inputs['Emission Strength'].default_value=lit
    if grain:
        tc=n.new('ShaderNodeTexCoord');tc.location=(-950,0)
        mp=n.new('ShaderNodeVectorMath');mp.operation='MULTIPLY';mp.location=(-740,0);mp.inputs[1].default_value=(14,14,1.3)
        no=n.new('ShaderNodeTexNoise');no.inputs['Scale'].default_value=2.8;no.inputs['Detail'].default_value=4;no.location=(-530,0)
        ra=n.new('ShaderNodeValToRGB');ra.location=(-290,150)
        for t,f,at in zip(ra.color_ramp.elements,(.38,1.27),(.21,.74)):
            t.color=(*[i*f for i in c],1);t.position=at
        l.new(tc.outputs['Generated'],mp.inputs[0]);l.new(mp.outputs[0],no.inputs[0]);l.new(no.outputs['Fac'],ra.inputs[0]);l.new(ra.outputs[0],shader.inputs['Base Color'])
        bump=n.new('ShaderNodeBump');bump.location=(-270,-155);bump.inputs['Strength'].default_value=.23;bump.inputs['Distance'].default_value=.014
        l.new(no.outputs['Fac'],bump.inputs['Height']);l.new(bump.outputs['Normal'],shader.inputs['Normal'])
    if name in ('Snow','Ice','Rock'):
        tc=n.new('ShaderNodeTexCoord');tc.location=(-940,0)
        no=n.new('ShaderNodeTexNoise');no.location=(-680,0)
        no.inputs['Scale'].default_value=27 if name!='Rock' else 9
        no.inputs['Detail'].default_value=3
        bump=n.new('ShaderNodeBump');bump.location=(-300,-120)
        bump.inputs['Strength'].default_value=.155
        bump.inputs['Distance'].default_value=.005
        l.new(tc.outputs['Object'],no.inputs['Vector'])
        l.new(no.outputs['Fac'],bump.inputs['Height'])
        l.new(bump.outputs[0],shader.inputs['Normal'])
    return m
timbers=[mat('Cedar %02d'%i,c,grain=True) for i,c in enumerate([(.268,.101,.039),(.255,.093,.029),(.415,.185,.062),(.19,.067,.023),(.30,.102,.035)])]
t=timbers[1]
red=mat('Iron oxide',(.246,.022,.019),grain=True)
stain=mat('Tar',(.073,.035,.02),grain=True)
iron=mat('Cast fittings',(.047,.064,.075),.32,.72)
tin=mat('Tin',(.19,.235,.245),.34,.58)
white=mat('Porcelain',(.85,.782,.579))
amber=mat('Lamp glass',(1,.56,.15),lit=4)
glass=mat('Blue windows',(.051,.114,.178),.19,.23)
gold=mat('Hazard ochre',(.90,.32,.03))
snow=mat('Snow',(.89,.945,1.0),.80)
frost=mat('Ice',(.55,.73,.84),.57)
rock=mat('Rock',(.22,.29,.35))
pine=mat('Spruce',(.024,.094,.083))
kraft=mat('Cargo',(.64,.347,.12),grain=True)

def obj(name,data,xyz,g,parent=None):
    a=b.data.objects.new(name,data);g.objects.link(a)
    if parent is not None:a.parent=parent
    a.location=xyz
    return a
def mesh(name,verts,faces,m):
    d=b.data.meshes.new(name)
    d.from_pydata(verts,[],faces);d.materials.append(m);d.update();return d
@lru_cache(None)
def cube(size,m):
    x,y,z=[d*.5 for d in size]
    return mesh(m.name,[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)
def bevel(a,w):
    if w:
        v=a.modifiers.new('Rounded edges','BEVEL');v.width=w;v.segments=3;v.harden_normals=True
    return a
def box(name,loc,size,m=t,g=wood,w=0.0,parent=None,angle=0):
    a=obj(name,cube(tuple(size),m),loc,g,parent);a.rotation_euler.y=angle
    return bevel(a,w)
def beam(p,q,width,m=t,g=wood,parent=None):
    p,q=Vector(p),Vector(q);v=q-p
    a=box('Frame',(p+q)/2,(width,width,v.length),m,g,min(.01,width*.09),parent)
    a.rotation_euler=v.to_track_quat('Z','Y').to_euler()
    return a
@lru_cache(None)
def spindle(r,R,h,m,n):
    verts=[(rad*cos(2*pi*i/n),rad*sin(2*pi*i/n),z) for rad,z in [(r,-h/2),(R,h/2)] for i in range(n)]
    return mesh('Turned '+m.name,verts,[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]+[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))],m)
def post(name,p,r,h,m,g=detail,rt=None,n=20):
    return obj(name,spindle(r,r if rt is None else rt,h,m,n),p,g)
def label(text,loc,sz,m=white):
    c=b.data.curves.new('Enamel','FONT');c.body=text;c.size=sz;c.align_x='CENTER';c.align_y='CENTER';c.extrude=.004;c.materials.append(m)
    a=obj('Depot lettering',c,loc,detail);a.rotation_euler.x=pi/2
    return a

def bank(name,pos,dims,m,g,parent=None,angle=0,seed=0):
    """Sculpted drifts. Six varying contours wrap around the footprint."""
    rr=random.Random(649+seed)
    x,y,z=(v*.5 for v in dims)
    vert=[];faces=[];n=52
    for band,(width,height) in enumerate(((.82,-.96),(1.,-.72),(1.0,-.03),(.902,.63),(.68,.97),(.33,1.1))):
        for i in range(n):
            t=2*pi*i/n
            def edge(c):return math.copysign(abs(c)**.48,c)
            wobble=.042*math.sin(5*t+seed)+.024*math.cos(9*t+seed)+rr.uniform(-.014,.014)
            u=width+wobble
            vert.append((x*u*edge(cos(t)),y*u*edge(sin(t)),z*(height+.07*math.cos(5*t)+rr.uniform(-.087,.087)+.19*math.cos(t+seed))))
            if band:
                h=(band-1)*n
                k=(i+1)%n
                faces.append((h+i,h+k,h+k+n,h+i+n))
    faces.append(tuple(range(n-1,-1,-1)))
    j=len(vert);vert.append((0,0,z*1.07))
    for i in range(n):faces.append((5*n+i,5*n+(i+1)%n,j))
    a=obj(name,mesh(name,vert,faces,m),pos,g,parent)
    for p in a.data.polygons:p.use_smooth=True
    a.rotation_euler.y=angle
    return a

def fir(x,y,h,seed):
    rr=random.Random(710+seed)
    bundle=[];faces=[];tops=[]
    for j in range(19):
        z=(.125+.046*j)*h
        radius=h*(.187-.0086*j)*rr.uniform(.88,1.10)
        count=rr.randint(11,16)
        angle=rr.uniform(0,2*pi)
        for k in range(count):
            a=angle+2*pi*k/count+rr.uniform(-.10,.10)
            c,s=math.cos(a),math.sin(a)
            r=radius*rr.uniform(.69,1.18)
            u=rr.uniform(-.032,.04)*h
            w=r*.25
            start=len(bundle)
            for distance,off,dz in [(0,0,.074*h),(.44*r,-w,.004*h),(.99*r,-w*.13,u-.037*h),(.44*r,w,.013*h),(.50*r,0,.032*h),(.38*r,0,-.026*h)]:
                bundle.append((distance*c-s*off,distance*s+c*off,z+dz))
            for tri in [(0,1,4),(1,2,4),(2,3,4),(3,0,4),(0,5,1),(1,5,2),(2,5,3),(3,5,0)]:
                faces.append(tuple(start+v for v in tri));tops.append(4 in tri and rr.random()>.24)
    m=mesh('Spruce branches',bundle,faces,pine);m.materials.append(frost)
    for p,cap in zip(m.polygons,tops):p.material_index=int(cap)
    obj('Snow spruce',m,(x,y,0),land)
    post('Trunk',(x,y,h*.44),h*.015,h*.88,stain,land,rt=h*.004,n=9)

# Build the roof skin, exposed rafters and mezzanine boards on the individual dynamic bodies.
b.data.objects['Floor'].hide_render=True
for i in range(5):
    roof=b.data.objects['Roof %02d'%i]
    loft=b.data.objects['Loft %02d'%i]
    # Match the visible boards and ribs to the collision envelope.
    for plate in (roof,loft):
        plate.hide_render=True
        plate.display_type='WIRE'
    box('Roof deck',(0,0,.0435),(3.56,1.493,.098),stain,wood,.006,roof)
    box('Mezzanine',(0,0,.038),(3.37,1.50,.063),t,wood,.005,loft)
    for side in (-1,1):
        box('Knee iron',(-1.56,.586*side,-.049),(.09,.18,.103),iron,detail,.01,roof)
        beam((-1.69,.58*side,-.080),(-.97,.58*side,-.026),.035,timbers[3],wood,roof)
        box('Rafter',(0,.59*side,-.048),(3.55,.136,.089),timbers[i],wood,.012,roof)
        box('Joist',(0,.56*side,-.038),(3.369,.126,.104),timbers[i],wood,.009,loft)
    for j in range(8):
        box('Deck board',(0,(j-3.5)*.185,.079),(3.366,.176,.022),timbers[(j+i)%5],wood,.004,loft)
    for r in range(7):
        box('Soffit planks',(0,(r-3)*.21,-.013),(3.55,.205,.018),timbers[(i+r*2)%5],wood,.002,roof)
    for x in (-1.23,0,1.39):
        box('Loft ties',(x,0,-.027),(.083,1.44,.08),timbers[(i+2)%5],wood,.004,loft)
    box('Snow lip',(1.13,0,.212),(1.32,1.499,.257),snow,wood,.085,roof)
    box('Roof underpack',(-.59,0,.185),(2.33,1.494,.19),frost,wood,.06,roof)
    for j in range(3):
        cp=b.data.objects['Drift %02d.%d'%(i,j)]
        cp.hide_render=True
        cp.display_type='WIRE'
        bank('Windpack',(0,0,.025),(.79,1.529,.535),snow,wood,cp,seed=i*3+j)
        bank('Packed snow',(-.042,0,.152),(.76,1.49,.376-.047*j),snow,wood,cp,seed=i*3+j+67)
    # The wind curls the drift over its loose downhill edge.
    edge_cap=b.data.objects['Drift %02d.2'%i]
    bank('Overhanging snow',(.368,0,-.046),(.953,1.519,.447),snow,wood,edge_cap,seed=i+96)
    bank('Crust',(.166,.03,.079),(.937,1.553,.30),snow,wood,edge_cap,seed=i+102)
    for k in range(10):
        ice=b.data.objects['Ice %02d.%02d'%(i,k)]
        ice.hide_render=True
        ice.display_type='WIRE'
        width=2*max(v.co.x for v in ice.data.vertices)
        bank('Loose granule',(0,0,0),(width*1.16,width*1.05,width*.94),snow,wood,ice,seed=i*10+k+995)
    bank('Soft drift',(-.59,0,.284),(2.57,1.53,.49),snow,wood,roof,seed=i+70)
    bank('Settled bed',(-.54,0,.215),(2.48,1.525,.30),snow,wood,roof,seed=i+123)
    bank('Eave snow',(1.01,0,.244),(1.82,1.58,.31),snow,wood,roof,seed=i+81)
    box('Ridge board',(-1.72,0,.009),(.12,1.486,.196),timbers[3],wood,.008,roof)
    box('Loft rim',(-1.59,0,-.024),(.13,1.48,.132),timbers[2],wood,.006,loft)
    for j in range(4):
        box('Edge plate',(-1.64,(j-1.5)*.347,.001),(.12,.085,.191),iron,detail,.003,roof)
    for j in range(6):
        box('Ruffle',(1.77,(j-2.5)*.245,.14),(.1,.22,rng.uniform(.14,.28)),snow,wood,.04,roof)
# The fixed wing and gable frames.
box('West roof',(-2.22,0,5.84),(4.52,8.28,.21),stain,w=.02,angle=-.18)
box('West snow',(-2.24,0,6.11),(4.57,8.32,.416),snow,w=.12,angle=-.18)
for i in range(5):
    yy=(i-2)*1.52
    box('Ridge block',(-.211,yy,5.885),(.20,.305,.403),timbers[1],w=.01)
    box('Gusset',(-.104,yy,5.891),(.038,.367,.42),iron,w=.006)
    for yoff in (-.124,.124):
        box('Bolt',(-.076,yy+yoff,5.998),(.035,.049,.048),tin,detail,w=.008)
for y in (-4.02,4.02):
    for x in (-4.05,-.24,3.68):
        h=6.13 if x==-.24 else 5.45
        box('Sawn post',(x,y,h/2),(.29,.29,h),timbers[2],w=.018)
        box('Iron shoe',(x,y,.245),(.337,.341,.49),iron,w=.016)
        for z in (1.2,3.26,5.08):
            box('Strap',(x,y,z),(.32,.325,.112),iron,w=.006)
            for dx in (-.08,.08):box('Bolt',(x+dx,y-.17,z),(.034,.025,.033),tin,detail,.004)
    for x,z in ((-4.4,5.38),(3.76,5.51)):
        beam((-.15,y,6.155),(x,y,z),.20,timbers[2])
        beam((-.15,y,6.39),(x,y,z+.235),.14,snow)
    box('Header',(-.13,y,5.23),(8.1,.185,.2),timbers[2],w=.015)
    for x in (-3.9,3.55):
        beam((x,y,4.17),(x-(1 if x>0 else -1),y,5.19),.132,timbers[3])
    beam((-.21,y,5.27),(1.38,y,5.90),.112)
    beam((-.21,y,5.27),(-1.81,y,5.84),.112)
for j in range(22):
    x=-4.03+j*.184
    h=5.25
    box('Plank siding',(x,-3.943,h/2),(.176,.115,h),rng.choice(timbers))
for j in range(45):
    x=-4.08+j*.176
    box('Rear plank',(x,4.12,2.65),(.171,.10,5.30),rng.choice(timbers))
    box('West plank',(-4.1,-3.87+j*.176,2.63),(.115,.173,5.26),rng.choice(timbers))
# Split the eave plate around the pivot of the swinging middle leaf.
for side in (-1,1):
    box('Eave beam',(3.68,side*2.50,5.23),(.218,3.30,.225),timbers[1],w=.012)
    box('Hinge cheek',(3.55,side*.874,5.404),(.177,.092,.469),iron,detail,.014)
    beam((3.68,side*.91,5.14),(3.68,side*2.26,4.46),.094,timbers[3])
    box('Bearing pad',(3.56,side*.874,5.572),(.255,.135,.198),iron,detail,.017)
rod=post('Eave axle',(3.52,0,5.585),.046,1.94,tin)
rod.rotation_euler.x=pi/2
for y in (-3.05,-1.5,1.5,3.05):
    box('Eave bracket',(3.598,y,5.427),(.17,.21,.208),timbers[2],w=.012)
    box('Plate',(3.596,y,5.522),(.195,.27,.042),iron,detail,.008)
for x in (-4.06,-2.07,-.27):
    box('Long plate',(x,0,5.23 if x!=-.27 else 6.04),(.208,8.27,.223),timbers[1],w=.012)
for y in (-3.85,-2.29,2.29,3.85):
    box('East pier',(3.69,y,2.64),(.185,.21,5.28),t,w=.011)
    box('Base shoe',(3.69,y,.34),(.23,.24,.68),iron,w=.012)
for j in range(32):
    x=-4.16+rng.random()*7.84
    z=6.44-abs(x+.13)*.19
    size=rng.uniform(.07,.34)
    post('Frost',(x,-4.087,z-size*.5),.003,size,frost,detail,rt=.025,n=6)
for k in [-1,1]:
    for i in range(9 if k==1 else 2):
        box('Side siding',(3.74,k*(3.82-i*.179),2.625),(.108,.171,5.25),timbers[i%5])
    for z in ((1.37,3.25,5.14) if k==1 else (5.14,)):box('Rail',(3.81,3.10*k,z),(.13,1.78,.126),t,w=.01)
for y in (-2.30,2.30):
    beam((3.70,y,4.09),(3.70,y-(1 if y>0 else -1),5.17),.10,timbers[2])
box('Sliding door',(-2.18,-4.18,1.94),(3.43,.15,3.86),red,w=.012)
for i in range(17):box('Door stile',(-3.78+.2*i,-4.275,1.93),(.037,.036,3.77),stain)
for z in (.17,1.88,3.71):box('Door frame',(-2.18,-4.315,z),(3.44,.106,.116),timbers[2],w=.01)
for x in (-3.78,-.56):box('Door frame',(x,-4.315,1.94),(.11,.106,3.68),timbers[2],w=.01)
for a,h in ((.22,1.83),(3.66,1.94)):beam((-3.72,-4.32,a),(-.63,-4.32,h),.125,timbers[2])
box('Sliding rail',(-.16,-4.22,4.00),(7.92,.093,.103),iron,w=.01)
box('Depot sign',(-2.17,-4.108,4.61),(3.16,.16,.89),red,w=.042)
label('TIMBER  /  07',(-2.17,-4.199,4.58),.39)
box('Sign frost',(-2.17,-4.12,5.081),(3.21,.215,.124),snow,w=.055)
for z in (1.3,3.85):
    for x in (-2.28,1.81):
        box('Window',(x,4.032,z),(2.62,.065,1.37),glass)
        for i in range(5):box('Muntin',(x-1.31+i*.655,3.979,z),(.065,.079,1.475),timbers[2])
        for dz in (-.705,0,.705):box('Rail',(x,3.972,z+dz),(2.72,.075,.064),timbers[2])

def crate(x,y,z,s):
    box('Freight',(x,y,z+s/2),(s,s*.82,s),kraft,detail,.024)
    for dx in (-.425,.425):
        for dy in (-.424,.424):
            box('Cleat',(x+dx*s,y+dy*s,z+.5*s),(.095*s,.068*s,.95*s),t,detail,.007)
    for dz in (.12,.89):
        box('Batten',(x,y-.475*s,z+s*dz),(.938*s,.058*s,.087*s),t,detail,.005)
    beam((x-.393*s,y-.455*s,z+.155*s),(x+.393*s,y-.455*s,z+.85*s),.061*s,t,detail)
    box('Stencil',(x-.179*s,y-.452*s,z+.68*s),(.205*s,.015,.164*s),white,detail)
for x,y,n in [(-3.18,-.36,2),(-2.0,-.2,1),(-2.9,1.29,3),(-1.58,2.6,2),(5.82,3.08,2),(6.99,2.79,1),(5.61,4.02,1),(-5.35,-4.56,1),(-6.6,-4.2,1),(-5.4,-3.56,2)]:
    for i in range(n):crate(x,y,.04+i,1.0)
    if x<-4 or x>4:box('Drift',(x,y,n+.06),(1.02,.88,.14),snow,detail,.058)
for x in (-4.18,-.32,3.85):
    post('Guard',(x,-4.68,.56),.095,1.1,gold)
    for z in (.59,.835):post('Stripe',(x,-4.68,z),.098,.119,iron)
    post('Cap',(x,-4.68,1.145),.115,.088,snow,rt=.076)
for x in (1.54,-2.2):
    beam((x,-4.05,5.40),(x,-4.68,5.40),.052,iron,detail)
    post('Shade',(x,-4.64,5.306),.264,.182,iron,rt=.08)
    post('Bulb',(x,-4.64,5.181),.128,.079,amber)
for x,y in ((1.,-1.6),(-1.,-3.4),(1.7,1.35)):
    data=b.data.lights.new('Warmth','POINT');data.energy=132;data.color=(1.,.512,.219);data.shadow_soft_size=.71
    obj('Yard lamp',data,(x,y,3.03),lights)
box('Snow field',(0,0,-.121),(260,260,.20),snow,land)
for i in range(37):
    x=rng.uniform(-16,12);y=rng.uniform(5.5,13.8)
    bank('Snowbank',(x,y,-.19),(rng.uniform(1.65,4),rng.uniform(1.3,3.1),rng.uniform(.5,1.37)),snow,land,seed=153+i)
for i in range(4):
    bank('West drift',(-2.15,(i-1.5)*2,6.31),(3.76,2.14,.46),snow,wood,angle=-.18,seed=71+i)
for x,y in [(-4.46,-1),(-4.4,1.8),(-5.,-6.1),(-4.3,-3.75),(-3.2,-4.49),(3.72,-4.),(4.16,-3.82),(4.71,3.98),(6.53,2.75),(7.6,3.0)]:
    bank('Windrow',(x,y,-.007),(1.54,1.69,rng.uniform(.41,.86)),snow,land,seed=int((x+5)*144))
box('Dock',(-.12,.04,-.084),(8.48,8.36,.168),rock,land,w=.046)
for x in (-7,-7.95,1.29,2.83):
    for j in range(35):
        y=-4.78-.40*j
        box('Tracks',(x+.132*sin(j*.10),y,-.020),(.165,.375,.013),frost,land,w=.006)
for i in range(105):
    x=rng.uniform(-55,55);y=rng.uniform(8.0,48.0)
    if i<32: x=-rng.uniform(8.8,23.0);y=rng.uniform(-5,15)
    h=rng.uniform(5,13)
    fir(x,y,h,i)
# Smaller banks and scattered granules along the ploughed edges.
yard_rng=random.Random(815)
for group,(cx,cy) in enumerate([(-3.2,-4.9),(-5.7,-5.1),(4.1,-4.45),(5.7,2.28),(7.2,1.76),(-7.42,-6.4)]):
    for j in range(13):
        size=yard_rng.uniform(.04,.26)
        x=cx+yard_rng.uniform(-1.08,1.08)
        y=cy+yard_rng.uniform(-.59,.59)
        bank('Snow clod',(x,y,-.027),(size*1.37,size,size*.61),snow,land,seed=1300+group*13+j)
for i in range(22):
    x=rng.uniform(-91,91);y=rng.uniform(51,78);h=rng.uniform(13,30)
    post('Ridge',(x,y,h*.45),rng.uniform(12,25),h,rock,land,rt=.6,n=8)
    post('Snow line',(x,y,h*.7),9,h*.57,snow,land,rt=.56,n=8)
for y in (-6.0,1.0,8.0):
    for j in range(5):
        x=9.4
        box('Fence',(x,y+j*1.39,.75),(.14,.16,1.51),t,land)
    for z in (.51,1.18):
        box('Rail',(9.39,y+3,z),(.19,7.22,.157),t,land)
        box('Snow cap',(9.39,y+3,z+.114),(.21,7.22,.116),snow,land,w=.04)
ld=b.data.lights.new('Winter','SUN');ld.energy=4.1;ld.color=(1.0,.826,.648);ld.angle=.16
sun=obj('Sun',ld,(0,0,20),lights)
sun.rotation_euler=Vector((-.68,1,-.65)).to_track_quat('-Z','Y').to_euler()
lens=b.data.cameras.new('38 mm');lens.lens=38
cam=obj('Dolly',lens,(0,0,0),lights);sc.camera=cam
for f,p,v in [(1,(10.91,-17.85,9.57),(.05,-.67,2.87)),(48,(11.05,-15.24,7.32),(.69,-.36,2.76)),(96,(10.34,-15.51,5.8),(1.22,-.44,2.76))]:
    cam.location=p;cam.rotation_euler=(Vector(v)-Vector(p)).to_track_quat('-Z','Y').to_euler()
    cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_euler',frame=f)
sc.timeline_markers.new('01 | Loading bay',frame=1).camera=cam
sc.frame_set(1)
lens.dof.use_dof=True
lens.dof.focus_distance=18.25
lens.dof.aperture_fstop=1.25
# Keep the render clean, and do not export workstation metadata in PNGs.
sc.render.use_stamp=False
for attr in dir(sc.render):
    if attr.startswith('use_stamp_') and isinstance(getattr(sc.render,attr),bool):setattr(sc.render,attr,False)
sc.render.use_file_extension=True
sc.render.use_motion_blur=True
sc.render.motion_blur_shutter=.31
sc.use_preview_range=False
sc['Shot']='H07 / Snow load / 1-96'
sc['Cache']='Embedded rigid bodies. Duplicate the file before freeing the bake.'
sc['Layers']='Roof / Loft / Drift / Ice. Bay 00 is closest to the entrance.'
b.data.objects['Floor'].display_type='WIRE'
for area in b.context.screen.areas if b.context.screen else []:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.region_3d.view_perspective='CAMERA'
        space.overlay.show_overlays=False
        space.shading.color_type='MATERIAL'
for screen in b.data.screens:
    for area in screen.areas:
        for space in area.spaces:
            if space.type=='FILE_BROWSER' and space.params:
                space.params.directory=b'_'*max(len(space.params.directory),64)
                space.params.directory=b'//'
# No video editor strips are used. Clear its factory file-browser history.
if sc.sequence_editor is not None:
    assert not sc.sequence_editor.strips
    sc.sequence_editor_clear()
# Bake only after all geometry, transforms and rig settings are final.
record=bake(args.test,*rig)
(out/(args.test+'.json')).write_text(json.dumps(record))
if args.save:
    print('CACHE',sc.rigidbody_world.point_cache.info,flush=True)
    assert sc.rigidbody_world.point_cache.is_baked
    b.ops.wm.save_as_mainfile(filepath=str((out/'H07.blend').resolve()),compress=False,relative_remap=False)
if args.paint:
    prefs=b.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='OPTIX';prefs.refresh_devices()
    for device in prefs.devices: device.use=device.type=='OPTIX'
    active=[d.name for d in prefs.devices if d.use]
    print('GPU',active,flush=True)
    if not active:raise RuntimeError("No OptiX")
    for f in (range(1,FRAMES+1) if args.paint=='all' else map(int,args.paint.split(','))):
        sc.frame_set(f)
        sc.render.filepath=str((out/('frame%04d.png'%f)).resolve())
        b.ops.render.render(write_still=True)
        print('FRAME',f,flush=True)
print('DONE',args.test)
