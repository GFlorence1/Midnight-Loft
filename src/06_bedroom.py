import bpy,sys,os,json,math,random
from mathutils import Vector, Matrix
from math import pi,cos,sin,radians
from pathlib import Path
root=Path(__file__).resolve().parent
import numpy as np
import bpy_extras, bmesh, re
from mathutils import Euler
S=bpy.context.scene
O=bpy.data.objects; C=bpy.data.collections; M=bpy.data.materials
def rnd(v):return tuple(round(t,4) for t in v)
S.frame_set(47)
entry=S.camera
lights=C["10 | Lighting and cameras"]
def new(label,data):
    o=O.new(label,data);lights.objects.link(o);return o
def bs(m):return next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
def face(o,v):
    o.rotation_euler=(Vector(v)-o.location).to_track_quat('-Z','Y').to_euler()
def shot(label,loc,at,lens,clip=.025):
    cam=new('B09 | '+label,bpy.data.cameras.new(label));cam.location=loc;face(cam,at);cam.data.lens=lens;cam.data.clip_start=clip
    return cam
def unit(label,area):
    sub=C.new('B09 | '+label);area.children.link(sub);return sub
def unlink(area,starts,exact=()):
    for o in list(area.objects):
        if o.name.startswith(starts) or o.name in exact:
            area.objects.unlink(o)
def cube(label,group,loc,dim,mat,b=.006):
    m=bpy.data.meshes.new(label)
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1)
    for v in bm.verts:v.co=Vector(tuple(a*b for a,b in zip(v.co,dim)))
    bm.to_mesh(m);bm.free()
    o=O.new(label,m);group.objects.link(o);o.location=loc;m.materials.append(mat)
    if b:be=o.modifiers.new('Radius','BEVEL');be.width=b;be.segments=4
    return o
def cylinder(label,group,x,y,z,r,h,mat,b=.002,n=96):
    m=bpy.data.meshes.new(label);bm=bmesh.new()
    bmesh.ops.create_cone(bm,cap_ends=True,cap_tris=False,segments=n,radius1=r,radius2=r,depth=h)
    bm.to_mesh(m);bm.free()
    for f in m.polygons:f.use_smooth=len(f.vertices)==4
    o=O.new(label,m);group.objects.link(o);o.location=(x,y,z);m.materials.append(mat)
    if b:be=o.modifiers.new('Smooth edge','BEVEL');be.width=b;be.segments=3
    return o
def setv(m,inlet,val,node=None):
    tree=m.node_tree
    slot=(node or bs(m)).inputs[inlet]
    for l in list(slot.links):tree.links.remove(l)
    slot.default_value=val
def surface(name,col,metal=.0,r=.32,shine=0):
    m=M.new('B09 | '+name);m.use_nodes=True
    for k,v in zip(['Base Color','Metallic','Roughness'],[(*col,1),metal,r]):setv(m,k,v)
    if shine:
        setv(m,'Emission Color',(*col,1));setv(m,'Emission Strength',shine)
    m.diffuse_color=(*col,1)
    return m
chrome=surface('Mercury',(.55,.58,.64),.94,.19)
obsidian=surface('Smoke',(.019,.009,.019),.68,.215)
cerise=surface('Neon fuchsia',(1,.023,.076),.21,.27,4)
polar=surface('Frost',(.20,.81,.97),.1,.23,2.6)
def linklight(label,loc,at,size,power,color,group=lights):
    d=bpy.data.lights.new(label,'AREA');d.energy=power;d.color=color;d.shape='RECTANGLE';d.size=size[0];d.size_y=size[1]
    o=O.new('B09 | '+label,d);group.objects.link(o);o.location=loc;face(o,at)
    return o

top=C['07 | Dressing + sleep']
b09=top
from math import tau
def line(name,g,vertices,r,m,loop=False):
    cr=bpy.data.curves.new(name,'CURVE');cr.dimensions='3D'
    s=cr.splines.new('POLY');s.points.add(len(vertices)-1)
    s.points.foreach_set('co',np.asarray([(*v,1) for v in vertices],dtype='f').ravel())
    s.use_cyclic_u=loop;cr.bevel_depth=r;cr.bevel_resolution=3;cr.use_fill_caps=True
    ob=O.new(name,cr);g.objects.link(ob);cr.materials.append(m);return ob
def oval(name,g,x,y,z,rx,ry,r,m,a=0,b=tau,vert=False):
    return line(name,g,[(x+rx*cos(t),y if vert else y+ry*sin(t),z+ry*sin(t) if vert else z) for t in np.linspace(a,b,125)],r,m,(b-a)>=tau)
def frame(name,g,x,y,z,w,h,c,r,m,upright=True):
    coords=[]
    for i,(sx,sy) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
        for t in np.linspace(i*pi/2,(i+1)*pi/2,20):
            v=(h/2-c)*sy+c*sin(t)
            coords.append((x+(w/2-c)*sx+c*cos(t),y if upright else y+v,z+v if upright else z))
    return line(name,g,coords,r,m,True)
def typ(name,g,body,x,y,z,sz,mat,align='CENTER'):
    d=bpy.data.curves.new(name,'FONT');d.body=body;d.size=sz;d.space_character=1.09;d.align_x=align;d.align_y='CENTER'
    o=O.new(name,d);g.objects.link(o);o.rotation_euler.x=pi*.5;o.location=x,y,z;d.materials.append(mat)
    return o
def clearcoat(m,k):
    t=m.node_tree;output=next(n for n in t.nodes if n.type=='OUTPUT_MATERIAL')
    trans=t.nodes.new('ShaderNodeBsdfTransparent');mix=t.nodes.new('ShaderNodeMixShader');mix.inputs[0].default_value=k
    t.links.new(trans.outputs[0],mix.inputs[1]);t.links.new(bs(m).outputs[0],mix.inputs[2]);t.links.new(mix.outputs[0],output.inputs[0])
    trans.location=(0,-460);mix.location=(360,160);output.location=(610,160);return m
pearl=surface('Porcelain',(.645,.639,.681),.47,.239)
warm=surface('Moonlight',(1,.664,.49),.2,.21,3.35)
ink=surface('Polished onyx',(.019,.012,.023),.28,.35)
crimson=surface('Candy apple',(.226,.0025,.013),.65,.212)
ice=surface('Afterglow',(.308,.746,.928),.32,.24,1.65)
pink=surface('Blossom',(1,.155,.264),.1,.25,3.3)
blackout=surface('Wine suede',(.049,.005,.018),.07,.44)
glass=clearcoat(surface('Optical glass',(.12,.195,.23),.65,.14),.063)
roseglass=clearcoat(surface('Ruby lens',(.56,.023,.061),.39,.155,.258),.195)
vfx=clearcoat(surface('Light sheet',(.09,.75,.93),.2,.26,2.4),.34)
steel=surface('Smoked titanium',(.15,.156,.19),.834,.25)
dream=unit("05  Sleep orbit",b09)
cx=6.78
for q in top.objects:
    if q.name.startswith("Reading |"):q.location.y-=.061
def slab(name,x,y,z,w,h,height,r,m):
    vs=[];fs=[]
    for zz in [z-height/2,z+height/2]:
        for i,(u,v) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
            for t in np.linspace(i*pi/2,(i+1)*pi/2,23):
                vs.append((x+(w/2-r)*u+r*cos(t),y+(h/2-r)*v+r*sin(t),zz))
    n=len(vs)//2;fs=[(k,(k+1)%n,(k+1)%n+n,n+k) for k in range(n)]
    fs.extend([list(range(n-1,-1,-1)),list(range(n,n*2))])
    m1=bpy.data.meshes.new(name);m1.from_pydata(vs,[],fs);m1.update()
    ob=O.new(name,m1);dream.objects.link(ob);m1.materials.append(m)
    for f in list(m1.polygons)[:n]:f.use_smooth=True
    be=ob.modifiers.new('Roll','BEVEL');be.width=min(.017,height*.29);be.segments=5
    return ob
slab('Lift | inset',cx,5.147,3.308,1.805,2.193,.117,.36,obsidian)
slab('Lift | lower',cx,5.147,3.359,2.106,2.48,.044,.325,crimson)
slab('Lift | plate',cx,5.147,3.402,2.206,2.614,.072,.365,chrome)
frame('Lift | halo',dream,cx,5.147,3.356,2.105,2.498,.332,.011,pink,False)
frame('Lift | light',dream,cx,5.147,3.397,2.209,2.618,.363,.005,cerise,False)
for i in [-1,1]:
    linklight('Foot wash',(cx+i*.626,3.933,3.323),(cx+i*.767,3.77,3.239),(.732,.052),1.3,(1,.018,.084),dream)
    linklight('Skirt',(cx+i*1.018,4.87,3.334),(cx+i*1.14,4.81,3.254),(.047,1.186),1.48,(1,.025,.09),dream)
# An arched half hood. A shallow tilt keeps the pillow area open.
def arch(y,rad=.566,outer=0):
    X=1.161+outer;topz=6.086+outer-.185*(6.49-y)**2
    a=[(cx-X,y,3.49),(cx-X,y,topz-rad-outer)]
    for side in [-1,1]:
        for w in np.linspace(pi/2,0,33) if side==-1 else np.linspace(0,pi/2,33):
            a.append((cx+side*(1.161-rad+(rad+outer)*sin(w)),y,topz-rad-outer+(rad+outer)*cos(w)))
    return [a[0]]+a[2:]+[(cx+X,y,3.49)]
def canopy(start,end,name,mat,offs):
    vs=[];fs=[]
    for j,y in enumerate(np.linspace(start,end,24)):
        vv=arch(y,outer=offs)
        for i,(x,yy,z) in enumerate(vv):
            if z<3.6:
                yy=max(6.144,yy)
            vs.append((x,yy,z))
            n=len(vs)-1
            if i and j:fs.append((n-1-len(vv),n-len(vv),n,n-1))
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(vs,[],fs);mesh.update()
    obj=O.new(name,mesh);dream.objects.link(obj);mesh.materials.append(mat)
    for f in mesh.polygons:f.use_smooth=True
    return obj
canopy(6.511,6.171,'Orbit | aft',steel,.0)
canopy(6.159,5.769,'Orbit | skylight',roseglass,.0)
canopy(5.757,5.647,'Orbit | prow',chrome,.0)
for y,rad,m in [(6.518,.039,chrome),(6.487,.012,pink),(6.166,.019,chrome),(6.146,.008,cerise),(5.76,.02,steel),(5.666,.031,chrome),(5.624,.011,warm)]:
    verts=arch(y)
    for i in [0,-1]:verts[i]=(verts[i][0],max(6.144,y),verts[i][2])
    line('Orbit | seam',dream,verts,rad,m)
for side in [-1,1]:
    for k in range(8):
        y=6.051-k*.036
        line('Orbit | fins',dream,[(cx+side*1.142,y,5.265),(cx+side*1.142,y,5.504)],.008,chrome if k%3 else pink)
    for h in range(3):
        cylinder('Halo | anchor',dream,cx+side*1.161,6.167,3.605+h*.094,.071,.064,obsidian)
# Bedside controls seated on the foot rail.
cube('Dream | unit',dream,(cx,3.877,3.59),(.695,.079,.189),chrome,.037)
cube('Dream | front',dream,(cx,3.828,3.59),(.657,.025,.159),obsidian,.012)
typ('Dream | readout',dream,'22°',cx-.222,3.811,3.59,.077,ice)
typ('Dream | sleep',dream,'S L E E P',cx+.204,3.811,3.59,.037,warm)
for i in range(21):
    value=.013+.068*math.exp(-((i-11)/5)**2)*(.55+.44*sin(i*1.727+.42))
    cube('Dream | wave',dream,(cx-.13+i*.011,3.812,3.589),(.004,.006,value),pink,.001)
