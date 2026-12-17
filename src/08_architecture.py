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
    c=D.collections.new('B11 | '+n)
    S.collection.children.link(c)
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
    m=M.new('B11 | '+name);m.use_nodes=True;m.diffuse_color=(*col,1)
    return cfg(m,Base_Color=(*col,1),Roughness=r,Metallic=metal,**args)
def dupe(name,m):
    x=m.copy();x.name='B11 | '+name;return x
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
    me=D.meshes.new('B11 | '+n);me.from_pydata(vs,[],fs);me.update()
    ob=put(O.new('B11 | '+n,me),group);me.materials.append(m);return ob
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
    d=D.curves.new('B11 | '+n,'CURVE');d.dimensions='3D';d.resolution_u=10;d.bevel_depth=r;d.bevel_resolution=3;d.use_fill_caps=True
    p=d.splines.new('BEZIER' if smooth else 'POLY')
    if smooth:
        p.bezier_points.add(len(pts)-1)
        for a,v in zip(p.bezier_points,pts):a.co=v;a.handle_left_type=a.handle_right_type='AUTO'
    else:
        p.points.add(len(pts)-1)
        for a,v in zip(p.points,pts):a.co=(*v,1)
    p.use_cyclic_u=loop;d.materials.append(m);return put(O.new('B11 | '+n,d),group)
def ring(n,loc,r,b,m,group=None,N=64):
    x,y,z=loc;return line(n,[(x+r*cos(k*2*pi/N),y+r*sin(k*2*pi/N),z) for k in range(N)],b,m,True,group)
def lamp(n,loc,aim,pow,col,size,shape='DISK',sy=None):
    name='B11 | '+n;d=D.lights.new(name,'AREA');o=put(O.new(name,d),pract);o.location=loc
    o.rotation_euler=(Vector(aim)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    d.energy=pow;d.color=col;d.shape=shape;d.size=size
    if sy:d.size_y=sy
    return o
arch=unit('01  Finishes');setdress=unit('02  Night shift');textiles=unit('03  Tailoring');pract=unit('04  Light')
silver=mat('Pale nickel',(.48,.475,.46),.26,.9)
dark=mat('Shadow seam',(.011,.007,.013),.53,.07)
brass=mat('Rosé alloy',(.57,.316,.204),.284,.92)
wine=mat('Oxblood trim',(.125,.006,.012),.36,.09,Coat_Weight=.23)
onyx=mat('Piano black',(.013,.008,.013),.21,.28,Coat_Weight=.28)
warm=luminous('Champagne',(.99,.487,.24),3.8)
# Nonmetalllic stone, identical roughness function to the selected floor test.
m=dupe('C  Honed basalt',O['Floor | open well'].active_material)
use('Floor | open well',m)
cloud=rangev(m,tex(m,1.09,5,.59,y=-870),.28,.72,.265,.615,-940)
grain=rangev(m,tex(m,16,3,.59,y=-1390),.20,.80,-.062,.062,-1420)
seam=mathv(m,'MULTIPLY',m.node_tree.nodes['Math.006'].outputs[0],.16,-290,-1080)
cfg(m,Metallic=0,Coat_Weight=0,Roughness=mathv(m,'ADD',mathv(m,'ADD',cloud,grain,-286,-1430),seam,-65,-1210))
# Brush direction follows the horizontal runs of the stair balustrade.
steel=mat('Hairline stainless',(.285,.265,.26),.4,.89,Anisotropic=.45)
src=tex(steel,9,3,.48,(.28,.25,85),-110);bump(steel,src,.00013,.19)
cfg(steel,Roughness=rangev(steel,src,.24,.78,.25,.46,250))
applyn(steel,['Helical flank','Helical flank.001','Mezzanine | 300 mm'])
for ob in ['Helical flank','Helical flank.001']:
    o=O[ob];verts=[o.matrix_world@v.co for v in o.data.vertices]
    for j,step in enumerate([.91,.058]):
        points=[]
        for i in range(0,len(verts),4):
            v=verts[i+2].lerp(verts[i+1],step);v+=(verts[i+1]-verts[i]).normalized()*.0008;points.append(v)
        line('Continuous bronze inlay',points,.005 if j==0 else .006,brass if j else dark)
    pts=[(verts[i+2]+verts[i+3])*.5+Vector((0,0,.008)) for i in range(0,len(verts),4)]
    line('Rolled handrail',pts,.018,silver)
tread=dupe('Satin tread',M['B02 / Luminous stair']);cfg(tread,Metallic=.25,Coat_Weight=.05,Roughness=.46)
bump(tread,tex(tread,160,3,y=-310),.0004)
for o in S.objects:
    if o.name.startswith(('Riser ','Access ')) and o.active_material==M['B02 / Luminous stair']:use(o,tread)
# Padded wall returns and shadow gaps
cherry=mat('Bordeaux stippled suede',(.06,.004,.009),.62,0,Sheen_Weight=.095)
variation(cherry,tex(cherry,3.2,4,y=150),(.024,.002,.006),(.093,.008,.014));bump(cherry,tex(cherry,198,4,y=-315),.00085,.23)
applyn(cherry,['Studio backing','East partition'])
for j in range(8):
    box('Upholstered return',(8.578,-6.70+j*.979,1.76),(.048,.965,3.36),cherry,.019)
for j in range(37):
    y=1.34+.011*j
    box('Reeding',(8.536,y,1.52),(.019,.008,2.92),brass if j%7==0 else onyx,.003)
for h,mat0,width in [(0.061,dark,.108),(.119,brass,.009),(3.317,dark,.103),(3.372,brass,.007)]:
    box('Wall skirting',(8.544,-.3,h),(.036,13.67,width),mat0,.002)
for i in range(44):
    x=5.34+.055*i
    if 5.66<x<7.86:continue
    box('Fine ribs behind sconce',(x,6.572,4.879),(.048,.044,3.145),cherry,.015)
floorup=dupe('Velvet graphite',M['B02 / Brushed platinum'])
cfg(floorup,Metallic=.12,Roughness=.445,Coat_Weight=.03,Base_Color=(.13,.099,.093,1))
bump(floorup,tex(floorup,71,y=-425),.0009)
up=O['Mezzanine | 300 mm'];up.data.materials.append(floorup)
for p in up.data.polygons:
    if p.normal.z>.86:p.material_index=len(up.data.materials)-1
for name,f in [('B02 / Champagne light',.72),('B02 / Step light',.71),('B02 / Lamps',.84),('B03 / Brushed plum pile',.46)]:
    if M.get(name):
        q=bs(M[name]).inputs['Emission Strength']
        if not q.is_linked:q.default_value*=f
import numpy as np
# More convincing curtain wall modules, thin glass louvres, mechanical roofs.
sky=unit('05  East glass')
city=O['B10 | East terminal and skyline'];coords=np.empty(len(city.data.vertices)*3,dtype='f');city.data.vertices.foreach_get('co',coords)
chunks=coords.reshape(-1,8,3);centers=chunks.mean(1);sizes=np.ptp(chunks,axis=1)
def unlit(name,col):
    m=M.new('B11 | '+name);m.use_nodes=True;m.diffuse_color=(*col,1)
    t=m.node_tree;t.nodes.clear()
    sh=t.nodes.new('ShaderNodeEmission');sh.inputs[0].default_value=(*col,1)
    out=t.nodes.new('ShaderNodeOutputMaterial');out.location=(245,0);t.links.new(sh.outputs[0],out.inputs[0])
    if hasattr(m.cycles,'emission_sampling'):m.cycles.emission_sampling='NONE'
    return m
dusk=[unlit('District %02d'%j,c) for j,c in enumerate([(.006,.007,.015),(.009,.014,.023),(.024,.035,.055),(.048,.061,.068),(.098,.125,.146),(.169,.246,.3),(.52,.84,1.),(1.32,.716,.338),(.41,.14,.06),(.85,.018,.012),(.06,.043,.066),(.16,.5,.62),(.21,.13,.089)])]
sv=[];sf=[];sm=[];town=random.Random(7723)
def block(x,y,z,dx,dy,dz,m):
    i=len(sv)
    for h in [-1,1]:
        for f,g in [(-1,-1),(1,-1),(1,1),(-1,1)]:sv.append((x+f*dx/2,y+g*dy/2,z+h*dz/2))
    for k in range(4):
        j=(k+1)%4;sf.append((i+k,i+j,i+j+4,i+k+4));sm.append(m)
    sf.extend([(i+4,i+5,i+6,i+7),(i+3,i+2,i+1,i)]);sm.extend([m,m])
def skin(x,y,top,w,d,h,fog):
    for side in [0,1]:
        sidew=w if side==0 else d
        def wall(l,z,span,dh,off,m):
            if side==0:block(x+l,y-.5*d-off,z,span,.006,dh,m)
            else:block(x-.5*w-off,y+l,z,.006,span,dh,m)
        nc=int(sidew/.116);gap=sidew/nc;sl=.177
        for row in range(int(h/sl)):
            z=top-.108-sl*row
            wall(0,z+.015,sidew,.033,.019,town.choice([0,1,1,2,10]) if not fog else 2)
            direction=town.random()
            if direction<.16:continue
            for j in range(nc):
                a=(j+.5)*gap-sidew*.5
                choice=town.random()
                if choice<.58:continue
                if choice<.86:
                    m=town.choice([1,2,4,3,3,2,10,4]) if not fog else town.choice([2,3,4])
                else:m=town.choice([5,12,12,4,5,6,8,11,7,5,4])
                wall(a,z-.028,.76*gap,.058 if choice<.97 else .085,.018,m)
        for j in range(1,nc,2):
            wall(j*gap-.5*sidew,top-h*.5,.012,h,.024,town.choice([1,2,10]))
    for t in range(4):
        dx=town.uniform(-.32,.32)*w;dy=town.uniform(-.3,.3)*d
        b=town.uniform(.08,.26);block(x+dx,y+dy,top+.33+b*.5,.173,.152,b,town.choice([1,2,10]))
        if t==1:
            block(x+dx,y+dy,top+.36+b,.078,.019,.039,7)
            block(x+dx,y+dy,top+.6+b,.013,.013,.54,2)
            block(x+dx,y+dy,top+.88+b,.023,.023,.025,9)
for (x,y,z),(w,d,h) in zip(centers,sizes):
    if 25<x<36 and 7<y<24 and h>14 and 1<w<3.2:skin(x,y,z+h*.5,w,d,4.96,False)
for x,y,zt,w,d in [(43.,30.8,1.8,1.97,1.63),(42.4,24.52,.92,1.43,1.54),(38.03,22.2,2.64,1.19,1.18),(39.77,20.52,1.28,1.37,1.5),(42.43,16.07,1.48,1.67,1.29),(41.17,13.48,.06,1.55,1.98),(36.57,9.74,.39,1.27,1.19)]:
    block(x,y,zt-4,w,d,8,2);block(x,y,zt+.166,w*.71,d*.74,.33,3);skin(x,y,zt,w,d,4.1,True)
dist=mesh('Louvres and warm windows',sv,sf,dusk[0],sky)
for m in dusk[1:]:dist.data.materials.append(m)
dist.data.polygons.foreach_set('material_index',np.array(sm,dtype='i'))
dist.visible_shadow=dist.visible_diffuse=dist.visible_glossy=dist.visible_volume_scatter=False
# Cool far side, dark recess and restrained orbital rim. Align a corner light
# with a handful of the original and new towers.
for m,col in zip(dusk[:4],[(.003,.004,.009),(.006,.009,.015),(.012,.017,.027),(.027,.038,.052)]):
    next(n for n in m.node_tree.nodes if n.type=='EMISSION').inputs[0].default_value=(*col,1)
rim=[unlit('Occultation '+str(i),c) for i,c in enumerate([(.065,.013,.013),(.237,.044,.015),(.353,.056,.021),(.031,.013,.019),(.138,.049,.033),(.512,.127,.036)])]
sv=[];sf=[];sm=[]
eastc=np.array([k for k in chunks if 25<k[:,0].mean()<36 and 7<k[:,1].mean()<24 and np.ptp(k[:,2])>14 and 1<np.ptp(k[:,0])<3.2])
def lip(x,y,t,w,d,far=False):
    x0=x-w*.5;y0=y-d*.5
    block(x0-.028,y,t-.05,.011,d+.025,.031,4 if far else 1)
    block(x,y0-.026,t-.077,w,.009,.016,3 if far else 0)
    block(x0-.029,y+d*.5-.024,t-1.89,.011,.027,3.778,1 if far else 2)
    block(x,y+d*.5-.016,t+.012,w,.032,.028,1 if far else 2)
    for k in range(4):
        z=t-.15-k*.177
        block(x0-.028,y+d*.445,z,.01,.032,.092,1 if k<2 else 0)
for group in eastc:
    x,y,z=group.mean(0);w,d,h=np.ptp(group,axis=0);lip(x,y,z+h*.5,w,d)
for x,y,zt,w,d in [(43.,30.8,1.8,1.97,1.63),(42.4,24.52,.92,1.43,1.54),(38.03,22.2,2.64,1.19,1.18),(39.77,20.52,1.28,1.37,1.5),(42.43,16.07,1.48,1.67,1.29),(41.17,13.48,.06,1.55,1.98),(36.57,9.74,.39,1.27,1.19)]:
    lip(x,y,zt,w,d,True)
    block(x-.063*w,y,zt+.355,w*.553,d*.58,.064,3)
    block(x-.063*w,y+d*.28,zt+.399,w*.554,.012,.017,4)
    block(x-.214*w,y+.061*d,zt+.433,w*.226,d*.381,.086,3)
    block(x-.298*w,y+.161*d,zt+.67,.012,.012,.39,0)
    block(x-.298*w,y+.161*d,zt+.872,.018,.017,.026,5)
glint=mesh('Red light on the skyline',sv,sf,rim[0],sky)
for m in rim[1:]:glint.data.materials.append(m)
glint.data.polygons.foreach_set('material_index',np.array(sm,dtype='i'))
glint.visible_shadow=glint.visible_diffuse=glint.visible_glossy=glint.visible_volume_scatter=False
print('RETAKE',len(eastc),len(glint.data.polygons),flush=True)
