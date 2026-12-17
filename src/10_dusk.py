from pathlib import Path
import bpy,sys,time,random,json,math
from mathutils import Matrix,Vector,Euler
from math import pi,sin,cos,exp,sqrt,radians,atan2
import numpy as np
S=bpy.context.scene;D=bpy.data;O=D.objects;M=D.materials
import random
from mathutils import Matrix
rng=random.Random(12607)
M=D.materials
def mix(a,b,x):return (1-x)*a+x*b
def unit(n):
    c=D.collections.new('B13 | '+n)
    for s in D.scenes:s.collection.children.link(c)
    return c
def put(o,group=None):
    (group or arch).objects.link(o);return o
def node(m,name,col,row):
    n=m.node_tree.nodes.new('ShaderNode'+name);n.location=(col,row);return n
def join(m,x,y):m.node_tree.links.new(x,y)
def inp(m,p,v):
    if isinstance(v,bpy.types.NodeSocket):join(m,v,p)
    else:
        for link in list(p.links):m.node_tree.links.remove(link)
        p.default_value=v
def bs(m):
    return next(k for k in m.node_tree.nodes if k.type=='BSDF_PRINCIPLED')
def cfg(m,**args):
    p=bs(m)
    for k,v in args.items():
        k=k.replace('_',' ')
        if k in p.inputs:inp(m,p.inputs[k],v)
    return m
def mat(name,col,r=.5,metal=0.,**args):
    m=M.new('B13 | '+name);m.use_nodes=True;m.diffuse_color=(*col,1)
    return cfg(m,Base_Color=(*col,1),Roughness=r,Metallic=metal,**args)
def dupe(name,m):
    x=m.copy();x.name='B13 | '+name;return x
def tex(m,scale,detail=3,grain=.62,stretch=None,y=0):
    x=bs(m).location.x
    coord=node(m,'NewGeometry',x-1420,y).outputs['Position']
    if stretch:
        z=node(m,'VectorMath',x-1220,y);z.operation='MULTIPLY';join(m,coord,z.inputs[0]);z.inputs[1].default_value=stretch;coord=z.outputs[0]
    n=node(m,'TexNoise',x-985,y)
    join(m,coord,n.inputs['Vector'])
    n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=detail;n.inputs['Roughness'].default_value=grain
    return n.outputs['Fac']
def rangev(m,src,l,h,a,b,y):
    n=node(m,'MapRange',bs(m).location.x-660,y);n.clamp=True;n.interpolation_type='SMOOTHSTEP'
    join(m,src,n.inputs[0])
    for k,v in zip(('From Min','From Max','To Min','To Max'),(l,h,a,b)):n.inputs[k].default_value=v
    return n.outputs['Result']
def mathv(m,op,a,b,x,y):
    n=node(m,'Math',x,y);n.operation=op;inp(m,n.inputs[0],a);inp(m,n.inputs[1],b);return n.outputs[0]
def variation(m,src,c1,c2,y=120):
    r=node(m,'ValToRGB',bs(m).location.x-550,y)
    join(m,src,r.inputs[0])
    for p,v,pos in zip(r.color_ramp.elements,(c1,c2),(.22,.79)):
        p.position=pos;p.color=(*v,1)
    cfg(m,Base_Color=r.outputs['Color'])
def bump(m,src,d,strength=.24):
    n=node(m,'Bump',bs(m).location.x-310,-360)
    n.inputs['Strength'].default_value=strength;n.inputs['Distance'].default_value=d
    join(m,src,n.inputs['Height']);cfg(m,Normal=n.outputs[0])
def luminous(n,c,v):
    return mat(n,c,.35,0,Emission_Color=(*c,1),Emission_Strength=v)
def use(on,m):
    o=O[on] if isinstance(on,str) else on;o.active_material=m;return o
def applyn(m,names):
    for s in names:use(s,m)
def mesh(n,vs,fs,m,group=None):
    me=D.meshes.new('B13 | '+n);me.from_pydata(vs,[],fs);me.update()
    ob=put(O.new('B13 | '+n,me),group);me.materials.append(m);return ob
def bevel(o,b,segments=3):
    if b>0:
        mod=o.modifiers.new('Polished edge','BEVEL');mod.width=b;mod.segments=segments;mod.limit_method='ANGLE';mod.harden_normals=True
        n=o.modifiers.new('Normals','WEIGHTED_NORMAL');n.keep_sharp=True
    return o
def box(n,loc,size,m,r=0,angle=0,group=None):
    x,y,z=[v*.5 for v in size];p=[(a*x,b*y,h*z) for h in (-1,1) for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    f=[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)]
    o=mesh(n,p,f,m,group);o.location=loc;o.rotation_euler.z=angle;return bevel(o,r)
def disk(n,loc,r,h,m,b=0,N=48,group=None):
    vs=[(r*cos(i*2*pi/N),r*sin(i*2*pi/N),k*h*.5) for k in [-1,1] for i in range(N)]
    fs=[tuple(reversed(range(N))),tuple(range(N,2*N))]+[(i,(i+1)%N,(i+1)%N+N,i+N) for i in range(N)]
    o=mesh(n,vs,fs,m,group);o.location=loc
    for p in list(o.data.polygons)[2:]:p.use_smooth=True
    return bevel(o,b)
def line(n,pts,r,m,loop=False,group=None,smooth=False):
    d=D.curves.new('B13 | '+n,'CURVE');d.dimensions='3D';d.resolution_u=10;d.bevel_depth=r;d.bevel_resolution=3;d.use_fill_caps=True
    p=d.splines.new('BEZIER' if smooth else 'POLY')
    if smooth:
        p.bezier_points.add(len(pts)-1)
        for a,v in zip(p.bezier_points,pts):a.co=v;a.handle_left_type=a.handle_right_type='AUTO'
    else:
        p.points.add(len(pts)-1)
        for a,v in zip(p.points,pts):a.co=(*v,1)
    p.use_cyclic_u=loop;d.materials.append(m);return put(O.new('B13 | '+n,d),group)
def ring(n,loc,r,b,m,group=None,N=64):
    x,y,z=loc;return line(n,[(x+r*cos(k*2*pi/N),y+r*sin(k*2*pi/N),z) for k in range(N)],b,m,True,group)
def lamp(n,loc,aim,pow,col,size,shape='DISK',sy=None):
    name='B13 | '+n;d=D.lights.new(name,'AREA');o=put(O.new(name,d),pract);o.location=loc
    o.rotation_euler=(Vector(aim)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    d.energy=pow;d.color=col;d.shape=shape;d.size=size
    if sy:d.size_y=sy
    return o
# Light groups with local sources. Exposure in scene-linear space before the AgX transform.
def dimmaterial(m,f):
    for n in m.node_tree.nodes:
        if n.type not in ('BSDF_PRINCIPLED','EMISSION'):continue
        k=n.inputs['Emission Strength' if n.type=='BSDF_PRINCIPLED' else 'Strength']
        if k.is_linked:
            src=k.links[0].from_socket
            inp(m,k,mathv(m,'MULTIPLY',src,f,n.location.x-163,n.location.y+304))
        else:k.default_value*=f
def source(o,f):
    x=O[o];x.active_material=dupe(o+' emission',x.active_material);dimmaterial(x.active_material,f)
for name,f in [('B02 / Champagne light',.62),('B02 / Lamps',.51),('B02 / Step light',.57),('B02 / Reflected light',.65),('B02 / OLED',.69),('B03 / Vermilion tube',.42),('B09 | Moonlight',.57),('B03 / Pearl display',.8),('B03 / Photo | premiere',.46),('B09 | Afterglow',.81),('B09 | Neon fuchsia',.68),('B02 / Orbit | source',.81),('B10 | Pilot',.62),('B10 | Courtesy light',.7),('B09 | Blossom',.56),('B02 / Merlot velvet',.36),('B05 / Vanilla LED',.6),('B10 | Drift',.74),('B10 | B10 | Ember',.89),('B10 | B10 | Pearl',1.09)]:
    if M.get(name):dimmaterial(M[name],f)
for n,f in [('Over lounge | light',.505),('Vanity outline',.422),('Reading | opal',1.98),('Reading | opal.001',1.98)]:
    if n in O:source(n,f)
for m in list(M):
    if m.name.startswith(('B04 / Saloon ','B04 / Plasma filament')):dimmaterial(m,.79)
S.world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.071
for sc in D.scenes:
    sc.view_settings.exposure=-.19
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.render.dither_intensity=1.15
# View-dependent extinction on just the distant city. Planet and train stay independent.
fog=D.node_groups.new('B13 | City air','ShaderNodeTree')
fog.interface.new_socket(name='Light',in_out='INPUT',socket_type='NodeSocketColor')
fog.interface.new_socket(name='Aerial view',in_out='OUTPUT',socket_type='NodeSocketColor')
def gn(t,x,y):
    n=fog.nodes.new(t);n.location=(x,y);return n
def merge(n,src):
    if isinstance(src,bpy.types.NodeSocket):fog.links.new(src,n)
    else:n.default_value=src
def mul(op,a,b,x,y):
    n=gn('ShaderNodeMath',x,y);n.operation=op;merge(n.inputs[0],a);merge(n.inputs[1],b)
    return n.outputs[0]
def blend(a,b,q,x,y):
    n=gn('ShaderNodeMix',x,y);n.data_type='RGBA'
    for s,v in zip((n.inputs[6],n.inputs[7],n.inputs[0]),(a,b,q)):merge(s,v)
    return n.outputs[2]
def remap(s,lo,hi,a,b,x,y):
    n=gn('ShaderNodeMapRange',x,y);n.interpolation_type='SMOOTHSTEP';n.clamp=True
    for k,v in zip(['Value','From Min','From Max','To Min','To Max'],[s,lo,hi,a,b]):merge(n.inputs[k],v)
    return n.outputs[0]
g=gn('ShaderNodeNewGeometry',-1230,-172);d=gn('ShaderNodeCameraData',-1250,278)
s=gn('ShaderNodeSeparateXYZ',-1000,-210);merge(s.inputs[0],g.outputs['Position'])
mist=gn('ShaderNodeTexNoise',-981,-484)
merge(mist.inputs['Vector'],g.outputs['Position']);mist.inputs['Scale'].default_value=.267
mist.inputs['Roughness'].default_value=.68;mist.inputs['Detail'].default_value=4.
distance=remap(d.outputs['View Distance'],21.1,48.6,.074,.433,-813,372)
below=remap(s.outputs[2],-6.6,3.4,.163,-.021,-644,95)
vapor=remap(mist.outputs[0],.245,.749,-.044,.054,-668,-234)
amount=mul('ADD',mul('ADD',distance,below,-424,259),vapor,-235,232)
warm=remap(s.outputs[1],12.6,26.3,.018,.382,-563,-540)
tone=blend((.016,.049,.087,1),(.104,.041,.038,1),warm,-258,-330)
air=blend(gn('NodeGroupInput',-222,461).outputs[0],tone,amount,27,278)
merge(gn('NodeGroupOutput',276,246).inputs[0],air)
count=0
for m in M:
    if not m.name.startswith(('B11 | District','B11 | Occultation','B10 | Skyline')):continue
    for n in list(m.node_tree.nodes):
        if n.type!='EMISSION':continue
        s=n.inputs[0]
        nf=m.node_tree.nodes.new('ShaderNodeGroup');nf.node_tree=fog;nf.location=(n.location.x-220,n.location.y)
        if s.is_linked:join(m,s.links[0].from_socket,nf.inputs[0])
        else:nf.inputs[0].default_value=s.default_value[:]
        inp(m,s,nf.outputs[0]);count+=1
print('AERIAL',count,flush=True)
assert count>25
# Thin reflective glass. Control brightness at glancing angles, maintain a clear view through the centre.
glass=M['B10 | Star glass']
cfg(glass,Base_Color=(.326,.408,.475,1),Roughness=.172,Metallic=.95)
mixgl=next(n for n in glass.node_tree.nodes if n.type=='MIX_SHADER')
lw=node(glass,'LayerWeight',-840,-38)
inp(glass,mixgl.inputs[0],rangev(glass,lw.outputs['Facing'],.034,.621,.056,.146,-104))
for n,f in [('B03 / Vermilion tube',.47),('B03 / Photo | premiere',.68),('B02 / OLED',.64),('B02 / Champagne light',.84),('B09 | Moonlight',.73),('B02 / Brushed platinum',.95),('B10 | Drift',.93),('B04 / Bogie enamel',.6)]:
    dimmaterial(M[n],f)
