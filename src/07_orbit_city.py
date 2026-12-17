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
    cam=new('B10 | '+label,bpy.data.cameras.new(label));cam.location=loc;face(cam,at);cam.data.lens=lens;cam.data.clip_start=clip
    return cam
def unit(label,area):
    sub=C.new('B10 | '+label);area.children.link(sub);return sub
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
    m=M.new('B10 | '+name);m.use_nodes=True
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
    o=O.new('B10 | '+label,d);group.objects.link(o);o.location=loc;face(o,at)
    return o
from math import tau,sqrt
top=C['07 | Dressing + sleep'];shell=C['01 | Ground and window']
cabin=unit('Observatory',shell);sky=unit('Deep sky',C['09 | Skyline study'])
def obj(n,g,vs,fs,m):
    me=bpy.data.meshes.new(n);me.from_pydata(vs,[],fs);me.update()
    o=O.new(n,me);g.objects.link(o);me.materials.append(m);return o
def emit(name,color,strength=1):
    m=M.new('B10 | '+name);m.use_nodes=True
    t=m.node_tree;t.nodes.clear()
    em=t.nodes.new('ShaderNodeEmission');em.inputs[0].default_value=(*color,1);em.inputs[1].default_value=strength
    outn=t.nodes.new('ShaderNodeOutputMaterial');outn.location=(265,0);t.links.new(em.outputs[0],outn.inputs[0])
    m.diffuse_color=(*[min(1,q) for q in color],1)
    if hasattr(m.cycles,'emission_sampling'):m.cycles.emission_sampling='NONE'
    return m
def space(o):
    o.visible_shadow=False;o.visible_diffuse=False;o.visible_volume_scatter=False
    return o
def loopline(n,g,vs,r,mat,wrap=False):
    d=bpy.data.curves.new(n,'CURVE');d.dimensions='3D';d.bevel_depth=r;d.bevel_resolution=3
    p=d.splines.new('POLY');p.points.add(len(vs)-1)
    p.points.foreach_set('co',np.array([(*v,1) for v in vs],dtype='f').ravel())
    p.use_cyclic_u=wrap;d.use_fill_caps=True
    ob=O.new(n,d);g.objects.link(ob);d.materials.append(mat);return ob
black=surface('Anodised garnet',(.029,.013,.019),.67,.229)
brushed=surface('Palladium',(.216,.236,.277),.846,.275)
liner=surface('Quiet silver',(.365,.375,.395),.74,.294)
edge=emit('Courtesy light',(1,.405,.344),2.38)
pin=emit('Locator',(.46,.81,1),2.42)
red=emit('Pilot',(1,.029,.062),3.88)
Y,Z=4.409,4.969
W,H=3.742,2.575
def contour(x,offs=0.0):
    vs=[]
    r=.643+offs
    for k,(a,b) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
        for t in np.linspace(k*pi*.5,(k+1)*pi*.5,37):
            vs.append((x,Y+a*(W*.5-.643)+r*cos(t),Z+b*(H*.5-.643)+r*sin(t)))
    return vs
def bridge(n,g,loops,m,smooth=False,rev=False):
    vs=sum(loops,[]);count=len(loops[0]);fs=[]
    for p in range(0,len(vs)-count,count):
        for k in range(count):
            i=p+k;j=p+(k+1)%count
            face=(i,j,j+count,i+count)
            fs.append(face[::-1] if rev else face)
    ob=obj(n,g,vs,fs,m)
    if smooth:
        for f in ob.data.polygons:f.use_smooth=True
    return ob
# Exact opening through the 220 mm lacquer wall in the new copy.
wall=O['East partition']
mesh=wall.data.copy();mesh.name='B10 | East partition';wall.data=mesh
p0=contour(8.0);p1=contour(9.35);n=len(p0)
fs=[list(reversed(range(n))),list(range(n,n*2))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
tool=obj("Porthole | former",cabin,p0+p1,fs,black)
tool.display_type='WIRE';tool.hide_render=True
be=wall.modifiers.new('Full aperture','BOOLEAN');be.operation='DIFFERENCE';be.solver='EXACT';be.object=tool
wall.modifiers.move(len(wall.modifiers)-1,0)
bpy.context.view_layer.objects.active=wall
bpy.ops.object.modifier_apply(modifier=be.name)
cabin.objects.unlink(tool)
assert len(wall.data.vertices)>270
print("Aperture",len(wall.data.vertices),len(wall.data.polygons),flush=True)
for i in [5,6,7]:
    src=O['Wall | reveal.%03d'%i]
    shell.objects.unlink(src)
    y=3.1+(i-5)*1.58
    loopline('Wall | reveal B10',shell,[(8.591,y,.07),(8.591,y,3.503)],.011,src.data.materials[0])
    loopline('Wall | reveal B10',shell,[(8.591,y,6.417),(8.591,y,6.54)],.011,src.data.materials[0])
def trim(n,profile,m,smooth=True):
    return bridge('Oculus | '+n,cabin,[contour(x,o) for x,o in profile],m,smooth)
trim('outer',[(8.614,.131),(8.588,.13),(8.558,.111),(8.547,.095),(8.551,.04)],brushed)
trim('inlay',[(8.551,.042),(8.541,.026),(8.542,.008),(8.555,-.005)],black)
trim('chamfer',[(8.555,-.004),(8.59,-.031),(8.693,-.082),(8.717,-.086)],liner)
trim('gasket',[(8.716,-.086),(8.749,-.093),(8.805,-.079),(8.831,-.069),(8.831,.046),(8.817,.052)],obsidian)
for x,o,r,m in [(8.55,.069,.0098,chrome),(8.546,.045,.006,edge),(8.548,-.002,.008,chrome),(8.721,-.086,.0055,chrome)]:
    loopline('Oculus | luminous edge',cabin,contour(x,o),r,m,True)
for k in range(4):
    vs=contour(8.537,.029)[k*37+6:k*37+32]
    loopline("Oculus | cove",cabin,vs,.0078,red)
# Thin, low-reflectance viewport.
film=surface('Star glass',(.097,.15,.205),.75,.092)
nt=film.node_tree;ns=nt.nodes;nto=next(x for x in ns if x.type=='OUTPUT_MATERIAL')
v=ns.new('ShaderNodeBsdfTransparent');mix=ns.new('ShaderNodeMixShader');mix.inputs[0].default_value=.064
nt.links.new(v.outputs[0],mix.inputs[1]);nt.links.new(bs(film).outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],nto.inputs[0])
v.location=(0,-400);mix.location=(330,60);nto.location=(570,60)
vs=contour(8.761,-.075)
pane=obj('Oculus | single pane',cabin,vs,[list(reversed(range(len(vs))))],film)
cube('Oculus | sill',cabin,(8.501,Y,3.615),(.244,2.313,.056),chrome,.026)
cube('Oculus | touch',cabin,(8.386,Y,3.628),(.061,.411,.067),obsidian,.026)
for k in range(3):
    cube('Oculus | status',cabin,(8.353,Y+.082*(k-1),3.628),(.007,.042,.009),red if k==1 else pin,.003)
eye=Vector((8.6,Y,Z))
def direction(az,el):
    a=radians(az);e=radians(el)
    return Vector((cos(a)*cos(e),sin(a)*cos(e),sin(e)))


# Native Cycles shaders, geometry is built in room space.
class Painter:
    def __init__(self,name):
        self.m=emit(name,(1,1,1))
        self.t=self.m.node_tree;self.nodes=self.t.nodes
        self.em=next(n for n in self.nodes if n.type=='EMISSION')
        self.count=0;self.depth={}
        self.geo=self.node('NewGeometry');self.p=self.geo.outputs['Position']
        self.d=self.vec('NORMALIZE',self.vec('SUBTRACT',self.p,tuple(eye)))
    def node(self,kind):
        n=self.nodes.new('ShaderNode'+kind);self.count+=1;return n
    def put(self,n,k,src):
        if isinstance(src,bpy.types.NodeSocket):self.t.links.new(src,n.inputs[k])
        else:n.inputs[k].default_value=src
    def op(self,mode,a,b,vector=False):
        n=self.node('VectorMath' if vector else 'Math');n.operation=mode;self.put(n,0,a)
        if b is not None:self.put(n,1,b)
        return n.outputs[1 if mode=='DOT_PRODUCT' else 0]
    def vec(self,mode,a,b=None):return self.op(mode,a,b,True)
    def mul(self,a,b):return self.op('MULTIPLY',a,b)
    def add(self,a,b):return self.op('ADD',a,b)
    def sub(self,a,b):return self.op('SUBTRACT',a,b)
    def mix(self,a,b,f,mode='MIX'):
        n=self.node('MixRGB');n.blend_type=mode
        for k,v in enumerate([f,a,b]):self.put(n,k,v)
        return n.outputs[0]
    def ramp(self,value,cols,it='EASE'):
        n=self.node('ValToRGB');c=n.color_ramp;c.interpolation=it
        c.elements.remove(c.elements[1])
        for i,(p,v) in enumerate(cols):
            el=c.elements.new(p) if i else c.elements[0];el.position=p
            el.color=(*v,1)
        self.put(n,0,value);return n.outputs[0]
    def noise(self,p,scale,detail=6,rough=.59,dist=0):
        n=self.node('TexNoise')
        for k,x in [('Vector',p),('Scale',scale),('Detail',detail),('Roughness',rough),('Distortion',dist)]:self.put(n,k,x)
        return n.outputs[0]
    def finish(self,col):
        self.put(self.em,0,col)
        def depth(n):
            if n.name not in self.depth:self.depth[n.name]=1+max([depth(l.from_node) for p in n.inputs for l in p.links] or [0])
            return self.depth[n.name]
        heights={}
        for n in self.nodes:
            d=depth(n);n.location=(d*365,-heights.get(d,0));heights[d]=heights.get(d,0)+ (545 if n.type=='TEX_NOISE' else 344)
        return self.m
def orb(name,g,at,r,m,n=128):
    shape=bpy.data.meshes.new(name);bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=n,v_segments=n//2,radius=r)
    bm.to_mesh(shape);bm.free();o=O.new(name,shape);g.objects.link(o);o.location=at;shape.materials.append(m)
    for f in shape.polygons:f.use_smooth=True
    return space(o)
def planet(name,center,radius,cool=False):
    q=Painter(name)
    norm=q.geo.outputs['Normal']
    view=q.vec('DOT_PRODUCT',norm,q.geo.outputs['Incoming'])
    # Turbulent cloud belts and rifts over a dark planet.
    t=q.vec('MULTIPLY',norm,(1.15,1.29,1.8))
    bands=q.noise(t,10.45,10,.625,.45)
    fine=q.noise(norm,116,6,.64,.1)
    haze=q.noise(norm,26,7,.58,.64)
    alt=q.add(q.add(q.mul(bands,.485),q.mul(fine,.24)),q.mul(haze,.275))
    colors=[(.22,(.001,.001,.004)),(.407,(.004,.003,.007)),(.468,(.012,.001,.004)),(.498,(.05,.001,.003)),(.517,(.178,.006,.003)),(.556,(.691,.018,.007)),(.634,(1.86,.351,.061))]
    if cool:colors=[(.22,(.003,.004,.012)),(.464,(.235,.184,.167)),(.502,(.536,.411,.383)),(.582,(.818,.716,.67))]
    base=q.ramp(alt,colors)
    lit=q.vec('DOT_PRODUCT',norm,tuple(Vector((.21,-.038,.975) if not cool else (-.424,.83,-.545)).normalized()))
    amp=q.mul(q.op('POWER',q.op('MAXIMUM',lit,0.),2.25),1.69)
    litmap=q.mix(base,(.01,.01,.02,1),.95,'MULTIPLY')
    litmap=q.mix(litmap,q.vec('MULTIPLY',base,q.vec('MULTIPLY',(1,1,1),amp)),1,'ADD')
    rim=q.ramp(view,[(0,(5,3.47,2.7)),(.038,(5.08,1.27,.37)),(.09,(1.499,.104,.034)),(.163,(.287,.009,.002)),(.351,(0,0,0))] if not cool else [(0,(3.28,2.89,2.78)),(.115,(.046,.016,.022)),(.32,(0,0,0))])
    col=q.mix(litmap,rim,1,'ADD')
    return orb(name,sky,center,radius,q.finish(col),432 if not cool else 148)
focus=direction(62.41,PLANET_ELEVATION)
body=planet('B10 | Ember',eye+focus*242,242*sin(radians(41.67)))
moon=planet('B10 | Pearl',eye+direction(37.48,5.46)*103,3.482,True)
# Transparent outer atmospheric shell with a view-angle gradient.
q=Painter('Solar haze')
d=q.vec('DOT_PRODUCT',q.geo.outputs['Normal'],q.geo.outputs['Incoming'])
air=q.ramp(d,[(0,(0,0,0)),(.104,(.003,.0007,.001)),(.195,(.033,.002,.001)),(.241,(.137,.011,.004)),(.271,(.711,.108,.041)),(.292,(.142,.006,.001)),(.369,(.004,.0001,.001)),(.445,(0,0,0))])
atmo=q.finish(air)
nt=atmo.node_tree;output=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
tr=nt.nodes.new('ShaderNodeBsdfTransparent');add=nt.nodes.new('ShaderNodeAddShader')
tr.location=q.em.location+Vector((0,-330));add.location=output.location.copy();output.location.x+=300
nt.links.new(q.em.outputs[0],add.inputs[0]);nt.links.new(tr.outputs[0],add.inputs[1]);nt.links.new(add.outputs[0],output.inputs[0])
outer=orb('B10 | Atmospheric limb',sky,eye+focus*242,242*sin(radians(41.67))*1.038,atmo,320)
# A distant luminous veil. The entire skydome lies outside the room.
q=Painter('Drift')
n=q.noise(q.d,4.68,10,.69,.49)
u=q.noise(q.d,36.8,9,.665,.51)
cloud=q.add(q.mul(n,.66),q.mul(u,.34))
bi=q.vec('DOT_PRODUCT',q.d,(.32,-.232,-.915))
mist=q.sub(cloud,q.mul(q.op('ABSOLUTE',q.add(bi,-.097),None),.372))
starsky=q.ramp(mist,[(.138,(.00026,.00065,.0035)),(.328,(.00094,.0024,.009)),(.414,(.002,.004,.011)),(.474,(.008,.008,.027)),(.521,(.044,.021,.062)),(.559,(.158,.084,.122)),(.613,(.415,.258,.28)),(.736,(.7,.436,.289))])
galaxy=q.mix(starsky,q.ramp(u,[(.31,(.05,.05,.08)),(.448,(.219,.348,.39)),(.60,(.78,1.36,1.61)),(.704,(1.83,2.13,2.189))]),.74,'MULTIPLY')
skymat=q.finish(galaxy)
vs=[];fs=[];steps=128
for h in np.linspace(-71,71,70):
    for a in np.linspace(-89.99,89.99,steps):
        i=len(vs);vs.append(tuple(eye+direction(a,h)*298))
        if i>=steps and i%steps:fs.append((i-steps-1,i-1,i,i-steps))
dome=space(obj('B10 | Star vault',sky,vs,fs,skymat))
for f in dome.data.polygons:f.use_smooth=True
rng=random.Random(7425)
vs=[];fs=[];mats=[]
def spark(p,across,up,sz,sx,sy,slot):
    i=len(vs)
    for a,b in [(0,1),(-.707,.707),(-1,0),(-.707,-.707),(0,-1),(.707,-.707),(1,0),(.707,.707)]:
        vs.append(tuple(p+across*(sz*sx*a)+up*(sz*sy*b)))
    fs.append(tuple(range(i,i+8)));mats.append(slot)
for i in range(STAR_COUNT):
    az=rng.uniform(-55,88);elev=rng.uniform(-33,42)
    dr=direction(az,elev);pos=eye+dr*rng.uniform(225,275)
    across=dr.cross(Vector((0,0,1))).normalized();up=across.cross(dr)
    a=rng.random()**7;sz=.044+.174*a
    spark(pos,across,up,sz,1,1,(i%3)+(3 if a>.48 else 0))
    if a>.967:
        spark(pos,across,up,sz,3.42,.178,2);spark(pos,across,up,sz,.149,4.08,0)
bulbs=[emit('Firefly %d'%i,c) for i,c in enumerate([(.83,.65,.739),(.36,.74,1.356),(.99,.96,.83),(3.2,5.1,6.3),(6.8,4.2,2.72),(4.03,3.5,4.6)])]
cloud=space(obj('B10 | Constellations',sky,vs,fs,bulbs[0]))
for m in bulbs[1:]:cloud.data.materials.append(m)
cloud.data.polygons.foreach_set('material_index',np.array(mats,dtype='i'))


# New, distant city along the east extension of the existing train line.
district=unit('Terminus',sky)
sv=[];sf=[];sm=[]
colors=[(.004,.005,.011),(.004,.009,.015),(.009,.024,.036),(.024,.043,.051),(.083,.175,.228),(.28,.594,.72),(.736,.85,.799),(1.06,.481,.235),(.164,.003,.006),(1.248,.011,.017),(3.41,.034,.019),(.048,.028,.057),(.48,.28,.212),(.018,.086,.105)]
lamps=[emit('Skyline %02d'%i,c) for i,c in enumerate(colors)]
def block(x,y,z,dx,dy,dz,slot):
    i=len(sv)
    for sg in [-1,1]:
        for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]:sv.append((x+u*dx*.5,y+v*dy*.5,z+sg*dz*.5))
    for k in range(4):
        m=(k+1)%4;sf.append((i+k,i+m,i+m+4,i+k+4))
        sm.append((slot+1 if k in [1,3] else slot) if slot<3 else slot)
    sf.extend([(i+4,i+5,i+6,i+7),(i+3,i+2,i+1,i)])
    sm.extend([slot+1 if slot<2 else slot,slot])
def windows(x,y,z,w,d,height,step,power):
    for side in (0,1):
        width=w if side==0 else d
        a=x if side==0 else x-w*.5-.004
        b=y-d*.5-.004 if side==0 else y
        count=max(1,int(width/(step*1.24)))
        span=width/count
        for i in range(count):
            shift=(i-(count-1)*.5)*span
            for j in range(int(height/step)):
                zc=z-(j+.8)*step
                if rng.random()>.58:continue
                k=rng.choice([power,power,13,3,3,11,2,4,12])
                if rng.random()<.068:k=rng.choice([5,6,7,8,9])
                dx,dy=(span*.596,.012) if side==0 else (.012,span*.596)
                block(a+(shift if side==0 else 0),b+(shift if side==1 else 0),zc,dx,dy,step*.38,k)
def highrise(x,y,z,w,d,s,cap=True):
    bottom=-17
    block(x,y,(z+bottom)/2,w,d,z-bottom,rng.choice([0,1,1,2]))
    windows(x,y,z,w,d,min(7*s,z-bottom),.218*s,rng.choice([2,4,5,8]))
    block(x,y,z,w+0.047,d+.047,.089*s,1)
    if not cap:return
    block(x+.043,y,z+.17*s,w*.702,d*.868,.328*s,0)
    kc=rng.choice([9,9,4,5,8,1])
    block(x-.483*w,y-.515*d,z-.93*s,.047*s,.047*s,1.82*s,kc)
    block(x-.511*w,y+.257*d,z-1.386*s,.024*s,.066*s,2.747*s,rng.choice([3,4,9]))
    for layer in range(rng.randrange(1,4)):
        block(x,y,z-.165*s-.35*s*layer,w+.026,d+.026,.039*s,kc)
    if rng.random()<.54:
        h=rng.uniform(.56,1.708)*s
        block(x,y,z+.304*s+.5*h,.054*s,.054*s,h,1)
        block(x,y,z+.301*s+h,.075*s,.075*s,.067*s,10)
rng=random.Random(CITY_SEED)
for i in range(51):
    y=-25+i*1.51+rng.uniform(-.177,.177)
    x=rng.uniform(41.8,51.6)
    z=rng.uniform(-6.15,-2.363)
    highrise(x,y,z,rng.uniform(1.05,2.16),rng.uniform(1,1.99),1.69,rng.random()<.73)
for i in range(27):
    y=-17+i*2.343
    if 11.5<y<18:continue
    x=rng.uniform(29.89,38.7)
    highrise(x,y,rng.uniform(-6.68,-2.47),rng.uniform(1.23,2.36),rng.uniform(1.22,2.12),1.36)
# The old open track end, at X 31.2 and Y 14.7, now enters a station.
block(31.38,14.697,-6.827,4.32,3.944,11.849,0)
block(31.38,14.697,-.886,4.411,3.966,.215,4)
for y in [13.104,16.258]:
    block(31.47,y,.092,4.01,.498,2.449,0)
    for x in [29.467,30.81,32.256]:block(x,y,.079,.063,.524,2.324,3)
block(31.36,14.693,1.292,4.376,4.043,.296,1)
block(31.36,14.693,1.196,4.43,4.1,.07,9)
block(31.36,14.693,1.462,4.236,3.906,.062,3)
highrise(33.634,14.714,1.765,2.104,3.821,1.03)
highrise(30.345,17.396,1.053,1.942,1.538,1.243)
highrise(28.438,18.962,1.82,1.217,1.457,.97)
highrise(30.697,20.704,-.415,2.953,1.6,.894)
highrise(26.543,9.606,-.485,1.21,1.391,.922)
highrise(32.073,8.23,-.178,1.609,1.584,1.06)
for j in range(11):
    block(29.247+j*.355,12.672,.259,.269,.022,.743,rng.choice([3,4,5,7]))
block(31.173,12.666,.942,4.003,.053,.038,5)
for j in range(5):
    block(29.336,13.076+j*.764,1.459,.036,.106,.042,7)
for i in range(18):
    block(29.179,12.835+i*.205,1.248,.063,.108,.064,9 if i%3 else 6)
    block(29.456+i*.216,12.639,.871,.133,.046,.056,4 if i%4 else 5)
for i in range(6):
    block(30.003+i*.404,14.72,1.544, .119,3.19,.153,1)
    block(29.444,12.917+i*.68,.079,.067,.039,1.933,9 if i%3 else 4)
for k in range(16):
    block(29.353+k*.25,12.639,-.516,.215,.02,.14,2 if k%4 else 7)
for y in [13.478,15.868]:
    block(29.272,y,.147,.079,.054,1.923,5)
for j in range(32):
    x=rng.uniform(62,72);y=-30+j*3.1
    highrise(x,y,rng.uniform(-10.75,-4.58),rng.uniform(2.0,3.42),rng.uniform(1.7,2.71),1.414)
terminal=space(obj("B10 | East terminal and skyline",district,sv,sf,lamps[0]))
for m in lamps[1:]:terminal.data.materials.append(m)
terminal.data.polygons.foreach_set('material_index',np.array(sm,dtype='i'))
print('District',len(sv),len(sf),flush=True)
linklight("Port | red return",(8.55,4.91,4.623),(6.489,4.82,4.1),(2.138,.479),17.22,(1,.068,.028),cabin).visible_glossy=False
linklight("Port | key",(8.44,4.292,5.694),(6.58,4.51,4.259),(1.876,1.198),20,(.535,.694,1),cabin).visible_glossy=False
