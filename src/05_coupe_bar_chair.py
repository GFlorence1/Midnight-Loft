stage_id='B04'
import bpy, bmesh, os, sys, math, json, random, hashlib
from math import pi,sin,cos,sqrt,atan2
from mathutils import Matrix,Vector
from pathlib import Path
S=bpy.context.scene
O=bpy.data.objects;C=bpy.data.collections;M=bpy.data.materials
origin=O['GT | move car']
carMat=origin.matrix_world.copy()
def detailview(p=(4.53,3.78,1.57),target=(1.35,.34,.45),length=51):
    cam=O.new("Detail | Fenders",bpy.data.cameras.new('GT study'))
    C['10 | Lighting and cameras'].objects.link(cam)
    cam.location=carMat@Vector(p)
    cam.rotation_euler=(carMat@Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=length;return cam
def color(h):
    if isinstance(h,tuple):return (*h,1.0)
    vals=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return (*[(v/12.92 if v<.04045 else ((v+.055)/1.055)**2.4) for v in vals],1.0)
def node(m,t,x,y):
    a=m.node_tree.nodes.new('ShaderNode'+t);a.location=x,y
    return a
def bind(m,output,target):
    m.node_tree.links.new(output,target)
def mat(n,h,r=.4,met=0,coat=0,glow=0,vel=0):
    m=bpy.data.materials.new(stage_id+' / '+n)
    if not m.node_tree:m.use_nodes=True
    b=m.node_tree.nodes.get('Principled BSDF')
    b.location=80,0
    m.node_tree.nodes.get('Material Output').location=415,0
    m.diffuse_color=color(h);m.roughness=r;m.metallic=met
    a=b.inputs
    a['Base Color'].default_value=color(h)
    a['Metallic'].default_value=met;a['Roughness'].default_value=r
    a['Coat Weight'].default_value=coat;a['Coat Roughness'].default_value=.115
    if glow:
        a['Emission Color'].default_value=color(h);a['Emission Strength'].default_value=glow
    if vel:
        a['Sheen Weight'].default_value=vel
        a['Sheen Roughness'].default_value=.41
        a['Sheen Tint'].default_value=color('ffa6a5' if h[0] in '456789a' else 'fbebe6')
    return m
def socket(m):return m.node_tree.nodes['Principled BSDF'].inputs
def noise(m,scale,detail=4,y=0):
    t=node(m,'NewGeometry',-1050,y)
    ns=node(m,'TexNoise',-806,y)
    ns.inputs['Scale'].default_value=scale;ns.inputs['Detail'].default_value=detail
    ns.inputs['Roughness'].default_value=.62
    bind(m,t.outputs['Position'],ns.inputs['Vector']);return ns
def rng(m,output,colors,x=-530,y=0):
    a=node(m,'ValToRGB',x,y);el=a.color_ramp.elements
    el.remove(el[1])
    for k,(pos,col) in enumerate(colors):
        e=el[0] if not k else el.new(pos)
        e.position=pos;e.color=color(col)
    bind(m,output,a.inputs[0])
    return a.outputs[0]
def shade(m,pal,scale,detail=4):
    f=noise(m,scale,detail)
    v=rng(m,f.outputs['Fac'],pal)
    bind(m,v,socket(m)['Base Color']);return v
def bump(m,scale,amount,distance):
    f=noise(m,scale,3,-460)
    b=node(m,'Bump',-227,-360)
    b.inputs['Strength'].default_value=amount;b.inputs['Distance'].default_value=distance
    bind(m,f.outputs['Fac'],b.inputs['Height']);bind(m,b.outputs[0],socket(m)['Normal'])
def luminous(m,strength,c):
    a=socket(m);a['Emission Strength'].default_value=strength
    if isinstance(c,str):a['Emission Color'].default_value=color(c)
    else:bind(m,c,a['Emission Color'])

T=2*pi;rad=math.radians
def link(o,p=(0,0,0)):
    G.objects.link(o)
    o.parent=parent
    o.matrix_basis=frame @ Matrix.Translation(p)
    return o
def mesh(name,v,f,m,p=(0,0,0),be=0,smooth=False):
    me=bpy.data.meshes.new(name)
    me.from_pydata(v,[],f)
    me.update()
    bm=bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(me)
    bm.free()
    me.materials.append(m)
    ob=link(bpy.data.objects.new(name,me),p)
    if smooth:
        for a in me.polygons:a.use_smooth=True
    if be:
        b=ob.modifiers.new('Radius','BEVEL')
        b.width=be;b.segments=4;b.limit_method='ANGLE';b.angle_limit=.36;b.harden_normals=True
        w=ob.modifiers.new('Face normals','WEIGHTED_NORMAL');w.keep_sharp=True
    return ob
def loft(n,rows,m,p=(0,0,0),be=0,smooth=False,loop=False):
    k=len(rows[0]);h=len(rows)
    f=[(j*k+i,j*k+(i+1)%k,((j+1)%h)*k+(i+1)%k,((j+1)%h)*k+i) for j in range(h if loop else h-1) for i in range(k)]
    if not loop:f+=[tuple(range(k)),tuple(range((h-1)*k,h*k))]
    return mesh(n,[pt for row in rows for pt in row],f,m,p,be,smooth)
def box(n,p,d,m,be=.02,rz=0):
    a,b,c=[q/2 for q in d]
    o=loft(n,[[(x,y,z) for x,y in ((-a,-b),(a,-b),(a,b),(-a,b))] for z in (-c,c)],m,p,be)
    if rz:o.rotation_euler.z+=rz
    return o
def tube(n,pts,r,m,closed=False):
    cu=bpy.data.curves.new(n,'CURVE');cu.dimensions='3D';cu.bevel_depth=r
    cu.bevel_resolution=3;cu.use_fill_caps=True
    sp=cu.splines.new('POLY');sp.points.add(len(pts)-1)
    for a,pt in zip(sp.points,pts): a.co=(*pt,1)
    sp.use_cyclic_u=closed
    cu.materials.append(m)
    return link(bpy.data.objects.new(n,cu))
def cir(p,r,a):return (p[0]+r*cos(a),p[1]+r*sin(a))
def ring(n,p,r,t,m):
    return tube(n,[(*cir(p,r,i*T/128),p[2]) for i in range(128)],t,m,True)
def disc(n,p,r,h,m,b=.01,k=64):
    return loft(n,[[(r*cos(T*i/k),r*sin(T*i/k),z) for i in range(k)] for z in (-h/2,h/2)],m,p,b)
def ball(n,p,d,m):
    bm=bmesh.new()
    bmesh.ops.create_uvsphere(bm,u_segments=44,v_segments=22,radius=1)
    me=bpy.data.meshes.new(n);bm.to_mesh(me);bm.free()
    ob=link(bpy.data.objects.new(n,me),p);ob.scale=d
    for q in me.polygons:q.use_smooth=True
    me.materials.append(m)
    return ob
def band(n,ctr,r1,r2,a,b,z1,z2,m,be=.005,k=96):
    full=abs(b-a-T)<.00001
    return loft(n,[[(*cir(ctr,r,a+(b-a)*i/k),z) for r,z in [(r1,z1),(r2,z1),(r2,z2),(r1,z2)]] for i in range(k+int(not full))],m,be=be,loop=full)
def poly(n,pts,bot,top,m,be=.01):
    return loft(n,[[(x,y,z) for x,y in pts] for z in (bot,top)],m,be=be)
def rect(n,p,w,h,r,t,m):
    pts=[]
    for i in range(4):
        u=cos(i*pi/2+pi/4)*sqrt(2);v=sin(i*pi/2+pi/4)*sqrt(2)
        for j in range(10):
            a=(i+j/9)*pi/2
            pts.append((p[0]+u*(w/2-r)+r*cos(a),p[1],p[2]+v*(h/2-r)+r*sin(a)))
    return tube(n,pts,t,m,True)
def oldlight(n,p,to,power,size,color=(1,.94,.88),height=None):
    L=bpy.data.lights.new(n,'AREA');L.energy=power;L.color=color
    L.shape='DISK' if height is None else 'RECTANGLE'
    L.size=size
    if height:L.size_y=height
    o=link(bpy.data.objects.new(n,L),p)
    o.rotation_euler=(Vector(to)-Vector(p)).to_track_quat('-Z','Y').to_euler()
    return o

def setgroup(which,par=None,matrix=None):
    global parent,G,frame
    parent=par;G=next(g for g in C if g.name.startswith('%02d |'%which))
    frame=Matrix.Identity(4) if matrix is None else matrix
def local(p,a=0):
    global frame
    frame=Matrix.Translation(p)@Matrix.Rotation(a,4,'Z')
def getm(n):return M['B02 / '+n]
def hide(ob):
    ob.hide_render=True;ob.hide_viewport=True
steel=getm('Brushed platinum'); chrome=getm('Liquid silver');matte=getm('Carbon')
nero=getm('Polished anthracite');sill=getm('Titanium')
paint=getm('Iridium clearcoat');ice=getm('GT ice')

shadeblack=M['B03 / Piano black'];inset=M['B03 / Vents'];carbon=M['B03 / Forged carbon']
red=getm('Lamps');ruby=getm('Black cherry lacquer')
cream=getm('Pearl composite');cove=getm('Reflected light');optic=getm('Smoke glass')
turq=M['B03 / Cold plasma'];neon=M['B03 / Vermilion tube'];white=M['B03 / Pearl display']
def rnd(n,m,power=2):
    a=n.modifiers.new('Finish','SUBSURF');a.levels=min(power,2);a.render_levels=power
    return n
def skin(n,rows,m,smooth=True):
    k=len(rows[0]); h=len(rows)
    faces=[(r*k+j,r*k+j+1,(r+1)*k+j+1,(r+1)*k+j) for r in range(h-1) for j in range(k-1)]
    return mesh(n,[p for row in rows for p in row],faces,m,smooth=smooth)
def clamp(v):return min(1,max(0,v))
def bez(ctrl,n=32):
    path=[]
    for i in range(n+1):
        t=i/n
        path.append(tuple(sum((math.comb(len(ctrl)-1,j)*t**j*(1-t)**(len(ctrl)-1-j))*p[k] for j,p in enumerate(ctrl)) for k in range(3)))
    return path
def fair(n,coords,r,m):
    return tube(n,bez(coords),r,m)
def bell(x):return math.exp(-x*x)
def ease(v):v=clamp(v);return v*v*(3-2*v)
def seq(p,q,n):return [p+(q-p)*j/n for j in range(n)]
def lettering(words,p,size,m,flat=False,angle=0,align='LEFT'):
    data=bpy.data.curves.new(words,'FONT');data.body=words;data.size=size
    data.space_character=1.11;data.align_x=align
    data.extrude=.0009;data.bevel_depth=.00021;data.bevel_resolution=1;data.materials.append(m)
    obj=link(O.new('Inscription | '+words,data),p)
    obj.matrix_basis=obj.matrix_basis@Matrix.Rotation(angle,4,'Z')@Matrix.Rotation(0 if flat else pi/2,4,'X')
    return obj

def photo_cam(name,eye,target,lens):
    c=O.new(stage_id+' | '+name,bpy.data.cameras.new(name))
    C['10 | Lighting and cameras'].objects.link(c)
    c.location=eye
    c.rotation_euler=(Vector(target)-c.location).to_track_quat('-Z','Y').to_euler()
    c.data.lens=lens
    c.data.display_size=.25
    return c

def group4(name,idx):
    global G,frame,parent
    setgroup(idx)
    k=C.new(stage_id+' | '+name);G.children.link(k);G=k
    return k
def light4(name,loc,target,watts,hexcode,width,height):
    ob=oldlight(name,loc,target,watts,width,color(hexcode)[:3],height)
    return ob
def smooth_tube(n,pts,r,m):
    a=tube(n,pts,r,m)
    return a
def line_strip(n,rows,m,be=.003):
    a=skin(n,rows,m,False)
    if be:
        b=a.modifiers.new('Wall','SOLIDIFY');b.thickness=.007;b.offset=-.5
        b=a.modifiers.new('Edge','BEVEL');b.segments=2;b.width=be
    return a

# Kestrel / a compact mid-engine coupe. The original tyre centers and the movable rig stay in place.
g4=group4('Kestrel / silver coupe',8)
for ob in list(origin.children):
    if not ob.name.startswith('GT | tyre'):hide(ob)
parent=origin
lacquer=mat('Luna / magnesium','bdc5d0',.249,.742,.338)
headMat=mat('Optic / diamond','cbeeff',.12,.15,.43,6.8)
outline=mat('Optic / frost','99e5ff',.2,.13,.25,4.4)
crown=mat('Chrome / warm','be9166',.24,.73,.14)
graphite=mat('Anthracite','262832',.26,.635,.244)
slot=mat('Tunnel','060912',.46,.18)
darkglass=mat('Grey canopy','121923',.153,.43,.49)
seam=mat('Coachline','0d1017',.36,.26)
brake=mat('Disc','535155',.43,.75,.15)
alloy=mat('Milled alloy','959399',.208,.93,.11)
def interp(table,x):
    if x<=table[0][0]:return table[0][1]
    if x>=table[-1][0]:return table[-1][1]
    i=next(i for i in range(len(table)-1) if table[i+1][0]>=x)
    a,b=table[i];c,d=table[i+1]
    def grad(i):
        x0,y0=table[max(0,i-1)];x1,y1=table[i];x2,y2=table[min(len(table)-1,i+1)]
        if i==0 or i==len(table)-1:return (y2-y0)/(x2-x0)
        if (y2-y1)*(y1-y0)<=0:return 0.
        v=(y2-y1)/(x2-x1);u=(y1-y0)/(x1-x0)
        return 2*u*v/(u+v)
    f=(x-a)/(c-a)
    return b+(d-b)*ease(f)+(c-a)*f*(1-f)*((1-f)*grad(i)-f*grad(i+1))
from functools import lru_cache
@lru_cache(None)
def width(x):
    return interp([(-2.37,.964),(-2.1,1.023),(-1.43,1.075),(-1.04,1.054),(-.70,1.012),(-.09,.979),(.708,.991),(1.43,1.054),(1.765,1.038),(2.051,.996),(2.45,.948)],x)
@lru_cache(None)
def spine(x):
    return interp([(-2.37,.665),(-2.24,.748),(-1.53,.762),(-.43,.796),(.35,.789),(.998,.724),(1.38,.641),(1.852,.552),(2.2,.492),(2.355,.452),(2.45,.410)],x)
@lru_cache(None)
def outer(x):
    return interp([(-2.37,.672),(-2.02,.806),(-1.43,.875),(-1.07,.848),(-.6,.804),(.25,.735),(.728,.721),(1.172,.785),(1.433,.823),(1.617,.802),(1.904,.714),(2.207,.577),(2.367,.508),(2.45,.440)],x)
def top(x,t,s=1):
    a=ease((x-1.745)/.705)
    X=x-a*(.108*t*t+.164*t**6)+.091*t**4*ease((-x-2.02)/.35)
    y=width(x)*t
    barrel=spine(x);fender=outer(x)
    w=ease((t-.151)/.785)
    hood=ease((x-.76)/.44)*ease((2.38-x)/.24)
    r=.52-.26*clamp((x-.94)/1.42)
    crease=(.014*bell((t-r)/.053)-.011*bell((t-r-.112)/.128))*hood
    crease+=.008*hood*bell(t/.124)
    z=barrel+(fender-barrel)*w+crease+.011*bell((t-.837)/.091)-.05*ease((t-.896)/.149)
    return (X,s*y,z)
def side(x,z,s,offset=0):
    a,b,h=top(x,1)
    v=clamp((h-z)/(h-.131))
    lip=.008*ease(v/.096)
    shape=ease((x+1.17)/.45)*ease((1.21-x)/.58)
    waist=-shape*(.082*bell((v-.604)/.311)-.012*bell((v-.208)/.087))
    cheek=ease((x-1.82)/.35)*(.011*ease((.48-v)/.27)-.005*ease((v-.31)/.45))
    y=b+lip+.014*sin(pi*v)+waist+cheek
    return (a-.012*v*ease((x-2.0)/.45),s*(y+offset),z)
XH=[-1.43,1.423]
R=.388
def stations():
    result=[];left=-2.37
    for hub in XH:
        result.extend((x,.131) for x in seq(left,hub-R-.013,39 if left<-2 else 106))
        result.extend((hub-R-.013*(1-u)**2,.131+.229*u) for u in seq(0,1,10))
        result.extend((hub-R*cos(t),.36+R*sin(t)) for t in seq(0,pi,73))
        result.extend((hub+R+.013*u*u,.36-.229*u) for u in seq(0,1,10))
        left=hub+R+.013
    result.extend((x,.131) for x in seq(left,2.45,57)+[2.45])
    return result
marks=stations()
for s in (-1,1):
    rows=[]
    for x,h in marks:
        z=top(x,1)[2]
        assert z>h,(x,z,h)
        rows.append([side(x,z+(h-z)*v/36,s) for v in range(37)])
    side_obj=skin('K4 | hip & wheel arch',rows,lacquer)
    # Tangents from the continuous panels keep the wheel opening from creasing the paint.
    ns=[]
    for (x,h),row in zip(marks,rows):
        for q in row:
            d=Vector(side(x+.0001,q[2],s))-Vector(side(x-.0001,q[2],s))
            e=Vector(side(x,q[2]+.0001,s))-Vector(side(x,q[2]-.0001,s))
            ns.append(d.cross(e).normalized()*(-s))
    if side_obj.data.polygons[0].normal.y*s<0:side_obj.data.flip_normals()
    side_obj.data.normals_split_custom_set_from_vertices(ns)
    roofmesh=skin('K4 | monocoque',[[top(x,t/76,s) for t in range(77)] for x,_ in marks],lacquer)
    if roofmesh.data.polygons[0].normal.z<0:roofmesh.data.flip_normals()
    for hub in XH:
        arc=[(x,z) for x,z in marks if abs(x-hub)<R+.01301]
        folded=[]
        for x,z in arc:
            a,b,h=side(x,z,s)
            folded.append([(a,b,h),(a,b-.006*s,h-.006),(a,s*.99,h-.007),(a,s*.716,h-.018)])
        skin('K4 | inner folded wheel housing',folded,slot)
        tube('K4 | rolled fender',[r[0] for r in folded],.0058,lacquer)
    # Door line and the intake cut across the rolled sill.
    def surf(x,z,d=.003):return side(x,z,s,d)
    door=[(.695,.681),(.824,.607),(.903,.541),(.898,.31),(.856,.259),(.732,.226),(.203,.204),(-.541,.233),(-.639,.288),(-.639,.54),(-.54,.719)]
    tube('K4 | door gap',[surf(x+(X-x)*v,z+(Z-z)*v,.004) for (x,z),(X,Z) in zip(door,door[1:]) for v in seq(0,1,24)],.0034,seam)
    tube('K4 | sill edge',[surf(x,.145,.033) for x in seq(-1.018,1.018,50)],.035,carbon)
    tube('K4 | light catcher',[surf(x,.203+.064*ease((-x-.17)/.83),.014) for x in seq(-1.01,1.015,56)],.009,alloy)
    for n,points,material in [('side intake',[(-1.038,.645),(-.668,.612),(-.711,.273),(-.875,.251),(-1.005,.358)],slot),('blade',[(-1.024,.693),(-.49,.645),(.53,.545),(-.67,.578),(-1.022,.635)],graphite)]:
        pts=[surf(x,z,.018) for x,z in points]
        if n=='blade':
            skin('K4 | waist blade',[[surf(-1.026+1.567*u,.648-u*.102+v*.065*(1-u),.009) for v in seq(0,1,10)+[1]] for u in seq(0,1,68)+[1]],material)
        else:
            skin('K4 | induction',[[surf(-.99+.319*u,.32+.319*v+.008*u-.05*u*v,.011) for v in seq(0,1,26)+[1]]for u in seq(0,1,14)+[1]],slot)
            for z in [.358,.43,.5,.57]:
                tube('K4 | strake',[surf(x,z+.044*(x+.99),.019) for x in seq(-.981,-.689,13)],.006,graphite)
    tube('K4 | intake edge',[surf(x,z,.021) for x,z in [(-1.024,.633),(-1.003,.351),(-.884,.235),(-.706,.245),(-.644,.58)]],.014,lacquer)
    tube('K4 | latch',[surf(x,.676,.007) for x in seq(-.526,-.36,11)],.012,steel)
    tube('K4 | chin side',[surf(x,.137,.008) for x in seq(1.832,2.45,39)+[2.45]],.024,carbon)
    tube('K4 | crease',[surf(x,.467-.103*(x-1.79),.002) for x in seq(1.796,2.45,57)],.0022,seam)
    tube('K4 | inset reflector',[surf(x,.397-.049*(x-1.894),.006) for x in seq(1.882,2.002,24)],.0101,graphite)
    tube('K4 | indicator',[surf(x,.397-.049*(x-1.894),.013) for x in seq(1.894,1.996,24)],.0044,alloy)
    # narrow smoked optical housings flush with bonnet, twin projector cores
    def surfT(x,t,d=.003):
        a,b,c=top(x,t,s);return (a,b,c+d)
    def lightUV(u,v,d=.008):
        t=.342+.564*u
        x=2.353-.192*u-.111*u*u
        wid=.003+.046*ease(u/.3)*(.93+.23*u)*ease((1-u)/.083)
        return surfT(x+v*wid,t,d)
    skin('K4 | dark lamp well',[[lightUV(u,v,.004) for v in seq(-1,1,8)+[1]] for u in seq(0,1,58)+[1]],slot)
    tube('K4 | brow',[lightUV(u,-.95,.007) for u in seq(.025,.995,52)],.0044,graphite)
    tube('K4 | blade',[lightUV(u,.642,.0095) for u in seq(.127,.949,53)],.0048,outline)
    for u in (.537,.683,.829):
        for dx,dy,dz,ma in [(.059,.532,.007,graphite),(.036,.352,.009,headMat)]:
            skin('K4 | matrix core',[[lightUV(u+dx*j,-.205+dy*k,dz) for j in seq(-1,1,6)+[1]] for k in seq(-1,1,5)+[1]],ma)
    tube('K4 | hood gap',[surfT(1.04+1.309*u,.599-.262*u,.004) for u in seq(0,1,73)+[1]],.0032,seam)
    tube('K4 | bonnet shut',[surfT(2.368-.024*(t/.342),t,.003) for t in seq(0,.34,26)],.003,seam)

box('K4 | floor pan',(0,0,.131),(4.294,1.76,.068),carbon,.045)

# Open front bumper. Silver hood overhang, dark intake tub, twin hollow hexagons with actual depth.
def lipx(y):
    t=min(1,abs(y)/.948)
    return 2.45-(.108*t*t+.164*t**6)
def end(y):return top(2.45,min(1,abs(y)/.948),1 if y>=0 else -1)
def face(y,z,dx):return (lipx(y)+dx,y,z)
ys=seq(-.948,.948,148)+[.948]
skin('K4 | shark edge',[[end(y),face(y,end(y)[2]-.012,.004),face(y,.372+.025*abs(y),.009),face(y,.362+.021*abs(y),.002),face(y,.359+.021*abs(y),-.029)] for y in ys],lacquer)
skin('K4 | intake inner',[[face(y,z+abs(y)*.019,d) for d,z in [(0,.363),(-.176,.335),(-.204,.277),(-.196,.158),(-.041,.132),(.017,.127)]] for y in ys],slot)
loft('K4 | integrated splitter',[[face(y,z+.021*abs(y)**3,d) for d,z in [(.036,.102),(.041,.116),(.025,.14),(-.194,.147),(-.225,.104)]] for y in ys],carbon,be=.006)
tube('K4 | polished lower lip',[face(y,.117+.021*abs(y)**3,.042) for y in ys],.0053,alloy)
for s in [-1,1]:
    def front(y,z,dx):return face(s*y,z,dx)
    # Lower trapezoidal centre intake vanes
    for j in range(4):
        z=.164+.034*j
        tube('K4 | rad fin',[front(y,z,-.075) for y in seq(0,.454-.027*j,33)],.009,graphite)
    for j in range(15):
        y=.019+j*.029
        tube('K4 | rad core',[front(y,.149,-.088),front(y,.311,-.087)],.0033,matte)
    wing=[]
    for h in seq(0,1,25)+[1]:
        x,z=.438+.07*h,.29-.145*h
        wing.append([front(x-.06+h*.078,z,-.029+.041*h),front(x+.038+h*.191,z-.003,-.073+.05*h),front(.733+h*.121,.168-h*.014,-.112+.118*h)])
    skin('K4 | wing',wing,lacquer)
    tube('K4 | hoop rake',[r[0] for r in wing],.008,lacquer)
    # Painted cheek with a real return into the air curtain
    cheek=[]
    for v in seq(0,1,32)+[1]:
        z=.398-.245*v
        y=.841+.056*math.sqrt(((v-.435)*2.18)**2+.006)-.014*v
        X,Y,Z=side(2.45,z,s)
        A,B,_=front(y,z,-.021)
        cheek.append([(A-.141,B,Z),(A-.034,B,Z),(A,B,Z),(A+.003,B+s*.012,Z),*bez([(A+.003,B+s*.012,Z),(A-.016,B+.034*s,Z),(X+.035,Y-s*.011,Z),(X,Y,Z)],8)[1:]])
    skin('K4 | cheek fairing',cheek,lacquer)
    for k in range(3):
        tube('K4 | slat',[front(y,.191+.052*k,-.128) for y in seq(.54,.866,28)],.006,graphite)
    def hexframe(w,h,d):
        return [front(.668+w*cos(t),.28+h*sin(t),d) for t in [j*pi/3 for j in range(6)]]
    outerRing=hexframe( .144,.086,-.012)
    innerRing=hexframe( .111,.062,-.004)
    for rx,rz,r,t in [(.144,.086,-.014,.012),(.111,.062,-.001,.0077)]:
        tube('K4 | hex DRL',hexframe(rx,rz,r),t,graphite if rx>.14 else outline,True)
    skin('K4 | hex channel',[list(w) for w in zip(outerRing+[outerRing[0]],innerRing+[innerRing[0]],hexframe(.088,.046,-.111)+[hexframe(.088,.046,-.111)[0]])],graphite,False)
    for a in [-1,1]:
        tube('K4 | lateral detail',[front(.668+a*t,.28,-.006) for t in [.089,.119,.146]],.005,low if 'low' in globals() else matte)
    start=front(.929,.15,.001)
    middle=side(2.45,.14,s,.005)
    tube('K4 | corner blade',bez([start,(start[0],s*.956,.139),middle,(middle[0]-.025,middle[1],.138)]),.014,lacquer)
    tube('K4 | front corner',bez([front(.931,.131,.033),front(.948,.131,.025),(middle[0]+.02,middle[1],.126),(middle[0]-.03,middle[1],.124)]),.016,carbon)
    tube('K4 | lower shoulder',[front(y,.149,.003) for y in seq(.505,.936,43)],.018,lacquer)
    skin('K4 | lower bevel',[[front(.506+.426*t,.144,.01),front(.506+.426*t,.162,-.014),front(.536+.412*t,.179,-.146)] for t in seq(0,1,51)+[1]],lacquer)
    light=top(2.407,.001,1)
# Charcoal crest, two small silver slashes
a,b,c=top(2.39,0)
crest=[(a+.043,0,c-.01),(a-.013,.034,c+.018),(a-.034,0,c+.025),(a-.013,-.034,c+.018)]
mesh('K4 | crest',crest,[(0,1,2,3)],graphite)
tube('K4 | crest edge',crest,.0026,crown,True)
# Tapered greenhouse. New continuous roofline and glazed corner windows.
can=[(-1.707,.747,.76),(-1.494,.735,.855),(-1.085,.708,1.022),(-.759,.697,1.163),(-.56,.696,1.191),(-.156,.694,1.18),(.036,.699,1.154),(.206,.717,1.104),(.56,.756,.942),(.958,.771,.759),(1.082,.754,.691)]
def roof(x,t,s=1):
    w=interp([(x,w) for x,w,h in can],x)
    z=interp([(x,h) for x,w,h in can],x)
    slope=ease((x+.095)/.42)
    return (x-.187*t*t*slope,s*t*w,z-(.059+.05*slope)*t**2-.012*t**10)
for s in [-1,1]:
    for name,l,r,m in [('rear glass',-1.707,-.846,darkglass),('roof',-.846,.01,lacquer),('front screen',.01,1.084,darkglass)]:
        skin('K4 | '+name,[[roof(x,t,s) for t in seq(0,1,32)+[1]] for x in seq(l,r,44)+[r]],m)
    def belt(x):return (x,s*(.851-.061*ease((x-.3)/.6)),.65+.099*ease((.831-x)/1.64))
    for name,l,r,m in [('blade',-1.707,-.782,lacquer),('quarter',-.782,-.486,darkglass),('division',-.486,-.446,graphite),('side glass',-.446,1.082,darkglass)]:
        skin('K4 | '+name,[[Vector(roof(x,1,s)).lerp(Vector(belt(roof(x,1,s)[0])),u) for u in seq(0,1,7)+[1]] for x in seq(l,r,41)+[r]],m)
    tube('K4 | A post',[roof(x,1,s) for x in seq(-1.612,1.051,99)],.025,lacquer)
    tube('K4 | seal',[roof(x,.953,s) for x in seq(.004,1.054,69)],.007,graphite)
    # side mirror
    tube('K4 | mirror base',[(.49,s*.852,.703),(.482,s*.905,.801),(.415,s*1.013,.828)],.025,graphite)
    ob=ball('K4 | mirror',(.441,s*1.017,.852),(.138,.113,.052),lacquer);ob.rotation_euler.z=-.32*s
    ball('K4 | mirror insert',(.379,s*1.018,.842),(.063,.112,.041),graphite)
    tube('K4 | mirror LED',[(.497,s*1.106,.857),(.419,s*1.13,.861),(.370,s*1.104,.862)],.0034,outline)
    # Rear cap
    skin('K4 | tail',[[top(-2.37,t,s),(-2.376,s*.984*t,.561),(-2.35,s*.98*t,.382),(-2.301,s*.981*t,.136)] for t in seq(0,1,35)+[1]],graphite)
    tube('K4 | light bar',[(-2.382,s*t,.619) for t in seq(0,.988,35)],.016,red)
    tube('K4 | red tip',[side(-2.365,.602,s,.002),side(-2.31,.593,s,.003),side(-2.198,.608,s,.003),side(-2.131,.623,s,.001)],.012,red)
    for hub in XH:
        def rimpt(u,v,d):return (hub+u,s*d,.36+v)
        def plate(n,y,r,h,m,be=.003):
            ob=disc('K4 | '+n,(hub,s*y,.36),r,h,m,be,72);ob.rotation_euler.x=pi*.5
        plate('barrel',1.036,.292,.034,graphite)
        plate('rotor',1.056,.222,.012,brake)
        plate('hat',1.067,.108,.021,graphite)
        plate('central lock',1.088,.053,.029,alloy)
        plate('cap',1.107,.037,.012,graphite)
        for rad1,d,dr,m in [(.303,1.041,.005,slot),(.287,1.058,.01,chrome),(.266,1.062,.006,alloy),(.24,1.063,.004,slot),(.078,1.081,.009,alloy),(.036,1.116,.002,crown)]:
            tube('K4 | bead',[rimpt(rad1*cos(t),rad1*sin(t),d) for t in seq(0,T,76)],dr,m,True)
        for j in range(5):
            ang=T*j/5+.136
            def pol(r,a,d):return rimpt(r*cos(a+ang),r*sin(a+ang),d)
            for direction in (-1,1):
                def bar(r,a,d):return pol(r,a*direction,d)
                span=[(.041,.101,1.104,.018),(.111,.151,1.087,.026),(.176,.184,1.082,.015),(.277,.353,1.062,.012)]
                row=[]
                for r,a,d,wd in span:
                    row.append([bar(r,a-wd/r,d),bar(r,a+wd/r,d),bar(r,a+wd/r,d-.024),bar(r,a-wd/r,d-.024)])
                loft('K4 | split Y',row,graphite,be=.004)
                tube('K4 | cut edge',[p[0] for p in row],.0046,alloy)
                tube('K4 | diamond cut',[p[1] for p in row],.0048,chrome)
            tube('K4 | rim bracing',[pol(.28,-.363,1.061),pol(.266,0,1.074),pol(.28,.363,1.061)],.008,graphite)
            ball('K4 | bolt',pol(.059,pi/5,1.104),(.007,.003,.007),chrome)
            for k in range(6):
                ball('K4 | cross drilled',pol(.196+.014*(k%2),k*.21,1.063),(.006,.001,.006),slot)
        box('K4 | caliper',(hub-.172,s*1.064,.388),(.059,.014,.167),M['B03 / Fashion red'],.006)
parent=None

# paint separation on wheels
frame=Matrix.Identity(4);parent=origin
light4('K4 | wheel wash',(.15,2.91,.891),(-.067,.96,.38),24,'d8edff',3.6,.219)
light4('K4 | catch light',(3.405,1.9,1.762),(2.19,.78,.33),12,'ffeeee',.517,.156)
light4('K4 | contour',(-1.6,2.66,.595),(-1.43,.88,.31),8,'ff8882',.182,.738)
parent=None

# Original and close inspection cameras remain available on reopening.
hero=detailview((5.22,5.39,1.31),(.369,.17,.624),47)
hero.name='B04 | Car and rail';hero.data.display_size=.23
front=detailview((5.94,0,1.01),(1.18,0,.501),56)
front.name='B04 | Front';front.data.display_size=.23
for sc in bpy.data.scenes:
    sc.use_fake_user=True
    sc.render.filepath='//B04-'+sc.name[:2]+'-'
    sc.render.use_border=False;sc.render.use_crop_to_border=False
    sc.render.resolution_percentage=100
    sc.cycles.samples=48;sc.cycles.adaptive_threshold=.022
S.render.resolution_x=1920;S.render.resolution_y=1080
S.render.use_motion_blur=True;S.render.motion_blur_shutter=.235
S.render.use_persistent_data=True
S.frame_start=1;S.frame_end=144;S.frame_set(47)
bpy.context.view_layer.update()
for k in [1,47,72,109,144]:
    S.timeline_markers.new({1:'01 | Approach',47:'02 | Window',72:'03 | In transit',109:'04 | Rear cabin',144:'05 | Clear track'}[k],frame=k)
assert S.camera.name=='CAM 01 | Entrance'

stage_id='B05'
# Keep B04 intact as the previous milestone. Clear camera case, gear and prints as one unit from B05.
setgroup(1)
oldSet=[o for o in list(G.objects) if -4<o.location.x<1 and o.location.y < -4 and o.location.z <1.2]
assert all(q.name.startswith(('Gear |','Inscription |','Case ','Lens','Tripod','Camera body','Viewfinder','Grip','Shutter','Dial','Travel tripod','Spare lens','Focus ring','Tear sheet','Selected frame')) for q in oldSet), [o.name for o in oldSet]
print('KIT',len(oldSet))
for o in oldSet:
    G.objects.unlink(o)
if 'Kit softbox' in O:hide(O['Kit softbox'])
# Maintain square projected pixels on the panoramic plate, in the actual entrance-camera plane.
def setplate(cam,x0,y0,width,tailWidth=520):
    depth=40.
    px=depth*cam.data.sensor_width/cam.data.lens/1920.
    def assign(n,x,y,w,h,d):
        a=O[n]
        for p,(u,v) in zip(a.data.vertices,[(0,0),(1,0),(1,1),(0,1)]):
            p.co=cam.matrix_world@Vector(((x+w*u-960)*px*d/depth,(540-y-h*(1-v))*px*d/depth,-d))
        a.data.update()
    assign('Exterior | projected city',x0,y0,width,width,depth)
    assign('Window | outer return',x0+width-.05,y0,tailWidth,width,depth+.008)
    long=O['Window | outer return']
    for i,p in enumerate([(.17,.019),(.531,.019),(.531,.547),(.17,.547)]):
        long.data.uv_layers.active.data[i].uv=p
    assign('Night | upper reveal',-520,-460,2020,680+y0,depth+.18)
setplate(S.camera,-11,199,701)
# Preserve all four real wheel dimensions and rotate only the turntable rig.
def heading(angle):
    global carMat
    old=origin.matrix_world.copy()
    origin.rotation_euler.z=rad(angle)
    bpy.context.view_layer.update()
    carMat=origin.matrix_world.copy()
    for ob in [O[n] for n in ['B04 | Front','B04 | Car and rail','Detail | Fenders']]:
        ob.matrix_world=carMat@old.inverted()@ob.matrix_world
heading(-130)
# Keep the charge post clear of the trailing shoulder
for ob in list(S.objects):
    if ob.name.startswith(('Lift control','Diagnostics','Inscription | 87%','Lift LED','Lift indicator','Coiled cable')):
        ob.location+=Vector((.178,.084,0))


g5=group4('Venturi / tail',8)
parent=origin
for o in list(origin.children):
    if o.name.startswith(('K4 | hip & wheel arch','K4 | monocoque','K4 | tail','K4 | light bar','K4 | red tip','K4 | rolled fender','K4 | inner folded','K4 | floor pan')):hide(o)
lacquer=M['B04 / Luna / magnesium'];graphite=M['B04 / Anthracite'];slot=M['B04 / Tunnel']
alloy=M['B04 / Milled alloy']
smoulder=mat('Neon garnet','ed0e26',.23,.26,.15,3.75)
lensred=mat('Bordeaux lens','770416',.21,.34,.26,1.49)
berry=mat('Garnet','770518',.21,.54,.44)
def interp(table,x):
    if x<=table[0][0]:return table[0][1]
    if x>=table[-1][0]:return table[-1][1]
    i=next(i for i in range(len(table)-1) if table[i+1][0]>=x)
    a,b=table[i];c,d=table[i+1]
    def grad(i):
        x0,y0=table[max(0,i-1)];x1,y1=table[i];x2,y2=table[min(len(table)-1,i+1)]
        if i==0 or i==len(table)-1:return (y2-y0)/(x2-x0)
        if (y2-y1)*(y1-y0)<=0:return 0.
        v=(y2-y1)/(x2-x1);u=(y1-y0)/(x1-x0)
        return 2*u*v/(u+v)
    f=(x-a)/(c-a)
    return b+(d-b)*ease(f)+(c-a)*f*(1-f)*((1-f)*grad(i)-f*grad(i+1))
from functools import lru_cache
@lru_cache(None)
def width(x):
    return interp([(-2.37,.785),(-2.248,.932),(-2.1,1.003),(-1.43,1.075),(-1.04,1.054),(-.70,1.012),(-.09,.979),(.708,.991),(1.43,1.054),(1.765,1.038),(2.051,.996),(2.45,.948)],x)
@lru_cache(None)
def spine(x):
    return interp([(-2.37,.702),(-2.25,.733),(-2.06,.722),(-1.53,.775),(-.43,.796),(.35,.789),(.998,.724),(1.38,.641),(1.852,.552),(2.2,.492),(2.355,.452),(2.45,.410)],x)
@lru_cache(None)
def outer(x):
    return interp([(-2.37,.659),(-2.02,.781),(-1.43,.846),(-1.07,.848),(-.6,.804),(.25,.735),(.728,.721),(1.172,.785),(1.433,.823),(1.617,.802),(1.904,.714),(2.207,.577),(2.367,.508),(2.45,.440)],x)
def top(x,t,s=1):
    a=ease((x-1.745)/.705)
    X=x-a*(.108*t*t+.164*t**6)+(.038*t*t+.086*t**4)*ease((-x-2.02)/.35)
    y=width(x)*t
    barrel=spine(x);fender=outer(x)
    w=ease((t-.151)/.785)
    hood=ease((x-.76)/.44)*ease((2.38-x)/.24)
    r=.52-.26*clamp((x-.94)/1.42)
    crease=(.014*bell((t-r)/.053)-.011*bell((t-r-.112)/.128))*hood
    crease+=.008*hood*bell(t/.124)
    z=barrel+(fender-barrel)*w+crease+.011*bell((t-.837)/.091)-.05*ease((t-.896)/.149)
    return (X,s*y,z)
def side(x,z,s,offset=0):
    a,b,h=top(x,1)
    v=clamp((h-z)/(h-.131-.177*ease((-x-1.844)/.526)))
    lip=.008*ease(v/.096)
    shape=ease((x+1.17)/.45)*ease((1.21-x)/.58)
    waist=-shape*(.082*bell((v-.604)/.311)-.012*bell((v-.208)/.087))
    cheek=ease((x-1.82)/.35)*(.011*ease((.48-v)/.27)-.005*ease((v-.31)/.45))
    rear=ease((-x-1.815)/.555)
    a+=rear*(.036*ease(v/.48)+.161*ease((v-.4)/.6))
    y=b+lip+.014*sin(pi*v)+waist+cheek-rear*(.019*ease(v/.38)+.106*ease((v-.44)/.62))
    return (a-.012*v*ease((x-2.0)/.45),s*(y+offset),z)
XH=[-1.43,1.423]
R=.388
def stations():
    result=[];left=-2.37
    for hub in XH:
        result.extend((x,.131) for x in seq(left,hub-R-.013,39 if left<-2 else 106))
        result.extend((hub-R-.013*(1-u)**2,.131+.229*u) for u in seq(0,1,10))
        result.extend((hub-R*cos(t),.36+R*sin(t)) for t in seq(0,pi,73))
        result.extend((hub+R+.013*u*u,.36-.229*u) for u in seq(0,1,10))
        left=hub+R+.013
    result.extend((x,.131) for x in seq(left,2.45,57)+[2.45])
    return [(x,z+.177*ease((-x-1.844)/.526)) for x,z in result]
marks=stations()
for s in (-1,1):
    rows=[]
    for x,h in marks:
        z=top(x,1)[2]
        assert z>h,(x,z,h)
        rows.append([side(x,z+(h-z)*v/36,s) for v in range(37)])
    side_obj=skin('K5 | hip & wheel arch',rows,lacquer)
    # Tangents from the continuous panels keep the wheel opening from creasing the paint.
    ns=[]
    for (x,h),row in zip(marks,rows):
        for q in row:
            d=Vector(side(x+.0001,q[2],s))-Vector(side(x-.0001,q[2],s))
            e=Vector(side(x,q[2]+.0001,s))-Vector(side(x,q[2]-.0001,s))
            ns.append(d.cross(e).normalized()*(-s))
    if side_obj.data.polygons[0].normal.y*s<0:side_obj.data.flip_normals()
    side_obj.data.normals_split_custom_set_from_vertices(ns)
    roofmesh=skin('K5 | monocoque',[[top(x,t/76,s) for t in range(77)] for x,_ in marks],lacquer)
    if roofmesh.data.polygons[0].normal.z<0:roofmesh.data.flip_normals()
    for hub in XH:
        arc=[(x,z) for x,z in marks if abs(x-hub)<R+.01301]
        folded=[]
        for x,z in arc:
            a,b,h=side(x,z,s)
            folded.append([(a,b,h),(a,b-.006*s,h-.006),(a,s*.99,h-.007),(a,s*.716,h-.018)])
        skin('K5 | inner folded wheel housing',folded,slot)
        tube('K5 | rolled fender',[r[0] for r in folded],.0058,lacquer)

    def tail(t,u):
        A,B,H=top(-2.37,t,s)
        h=top(-2.37,1)[2]
        x,y,z=side(-2.37,h+(.308-h)*u,s)
        return (A+(x-top(-2.37,1)[0])*(.86+.14*t)+(.117*ease((u-.44)/.56)-.028*bell((u-.44)/.12))*(1-t*t)*ease(u/.11),t*y,H*(1-u)+.308*u+.034*u*(1-t*t))
    def tailrow(t,a,b,n=12):
        return [tail(t,v) for v in seq(a,b,n)+[b]]
    def belt4(n,start,end,m):
        skin('K5 | '+n,[tailrow(t,start,end) for t in seq(0,1,62)+[1]],m)
    for name,l,r,m in [('rolled deck',0,.168,lacquer),('optic glass',.168,.41,shadeblack),('spoiler rim',.41,.486,lacquer),('mesh grille',.486,.88,slot),('lower valance',.88,1,graphite)]:
        belt4(name,l,r,m)
    # Tail lamp follows the shoulder in three dimensions
    def tailpath(u):
        pts=[]
        for t in seq(0,1,60)+[1]:
            X,Y,Z=tail(t,u)
            pts.append((X-.006,Y,Z))
        z=tail(1,u)[2]
        for k in seq(.01,1,50):
            p=side(-2.37+.454*k,z+.069*k+.022*ease(k),s,.008)
            pts.append(p)
        return pts
    path=tailpath(.278)
    smooth=[]
    for i,q in enumerate(path):
        p0=Vector(path[max(0,i-2)])
        p1=Vector(path[min(len(path)-1,i+2)])
        tangent=(p1-p0).normalized()
        delta=Vector((-tangent.y*s,tangent.x*s,0)).normalized() if i>0 else Vector((-1,0,0))
        if i<3:delta=Vector((-1,0,0))
        smooth.append(Vector(q)+delta*.012)
    for j in range(4):
        smooth=[smooth[0]]+[(a+b*2+c)*.25 for a,b,c in zip(smooth,smooth[1:],smooth[2:])]+[smooth[-1]]
    tube('K5 | blackout lens',smooth,.028,shadeblack)
    tube('K5 | midnight LED',[a+Vector((0,0,.006)) for a in smooth],.023,lensred)
    for dz,dr,rr in [(0,.029,.011),(-.016,.024,.0037)]:
        bandpath=[]
        for i,q in enumerate(smooth):
            tangent=(smooth[min(i+1,len(smooth)-1)]-smooth[max(0,i-1)]).normalized()
            delta=Vector((-tangent.y*s,tangent.x*s,0)).normalized()
            if i<3:delta=Vector((-1,0,0))
            bandpath.append(q+delta*dr+Vector((0,0,dz)))
        tube('K5 | neon signature',bandpath,rr,smoulder)
    for j in range(6):
        tube('K5 | grille vane',[(x-.008,y,z) for x,y,z in (tail(t,.51+j*.064) for t in seq(.025,.961,38))],.0055,graphite)
    # A swept underside: cut the squared vertical skirt away from the wheel.
    blade=[]
    for t in seq(0,1,48)+[1]:
        a,b,h=tail(t,1)
        blade.append([(a,b,h),(a-.013,b,h-.036),(a+.012,b,h-.071),(a+.151,b*.942,.16),(a+.336,b*.937,.135)])
    skin('K5 | diffuser',blade,carbon)
    tube('K5 | blade edge',[p[2] for p in blade],.007,alloy)
    for t in [.12,.32,.54]:
        a,b,h=tail(t,1)
        mesh('K5 | fin',[(a,b,h-.031),(a-.049,b,.185),(a+.102,b,.127),(a+.377,b,.131),(a+.287,b,h-.017)],[(0,1,2,3,4)],graphite).modifiers.new('blade','SOLIDIFY').thickness=.014
    rearSide=[]
    for x in seq(-2.37,-1.835,58)+[-1.835]:
        h=.131+.177*ease((-x-1.844)/.526)
        a,b,z=side(x,h,s)
        rearSide.append([(a,b,h),(a+.01,b-s*.022,.105+.129*ease((-x-1.844)/.526)),(a+.098,b-s*.154,.123),(a+.097,s*.61,.123)])
    skin('K5 | kick up',rearSide,carbon)
    tube('K5 | shadow rim',[p[0] for p in rearSide],.006,graphite)
    for j in range(4):
        x=-2.127+.101*j
        tube('K5 | deck vent',[(a,b,z+.003) for a,b,z in (top(x-.09*t,t,s) for t in seq(0,.66,17))],.014,graphite)
    tube('K5 | spoiler highlight',[(a,b,z+.012) for a,b,z in [top(-2.318,t,s) for t in seq(0,.94,37)]],.009,graphite)
box('K5 | low pan',(.145,0,.136),(3.964,1.516,.066),carbon,.031)
parent=None


# Standalone continuous hardtop rails. Match the glass to the rails, not vice versa.
parent=origin;frame=Matrix.Identity(4)
for o in list(origin.children):
    if o.name.split('.')[0] in ['K4 | '+p for p in ('side glass','division','quarter','blade','roof','front screen','rear glass','seal','A post','split Y','cut edge','diamond cut','rim bracing')] and not (o.name.startswith('K4 | blade') and o.type=='CURVE'):hide(o)
glazed=mat('Graphite glass','0e1521',.195,.418,.311)
edgeblack=mat('Body trim','101016',.24,.57,.21)
def joinline(a,b,k):
    t=clamp(.5+.5*(b-a)/k)
    return (1-t)*b+t*a-k*t*(1-t)
def cowl(x,s):
    # x = horizontal coordinate in the vehicle assembly. Straight lengths with filleted junctions.
    h=joinline(joinline(1.146-.003*x,1.151-.489*x,.073),1.145+.508*(x+.786),.079)
    width=.673+.12*(-joinline(.0,-x,.081))+.081*(-joinline(.0,x+.728,.08))
    return Vector((x,s*width,h))
def canopypt(x,t,s):
    p=cowl(x,s)
    f=ease((x+.015)/.881)
    return (p.x+.13*(1-t*t)*f,p.y*t,p.z+(.045+.026*f)*(1-t*t))
for s in (-1,1):
    for n,lo,hi,material in [('Rear screen',-1.681,-.828,glazed),('Roof',-.828,.042,lacquer),('Windscreen',.042,.978,glazed)]:
        skin('K5 | '+n,[[canopypt(x,t,s) for t in seq(0,1,40)+[1]] for x in seq(lo,hi,58)+[hi]],material)
    def wing(x,v):
        p=cowl(x,s)
        end=Vector((x,s*(.857-.056*ease((x-.32)/.57)),.692+.05*ease((.915-x)/1.419)))
        return p.lerp(end,v)
    for name,x0,x1,m in [('Sail trim',-1.681,-.845,lacquer),('Quarterlight',-.845,-.526,glazed),('B pillar',-.526,-.471,edgeblack),('Side window',-.471,.978,glazed)]:
        skin('K5 | '+name,[[wing(x,v) for v in seq(0,1,13)+[1]] for x in seq(x0,x1,54)+[x1]],m)
    for x in [-.845,-.525,-.474]:
        tube('K5 | pillar edge',[wing(x,v) for v in [0,1]],.006,graphite)
    # One rolled, continuous, constant-width extrusion for each side
    rows=[]
    for x in seq(-1.633,.944,138)+[.944]:
        p=cowl(x,s)
        d=(cowl(x+.001,s)-cowl(x-.001,s)).normalized()
        w=Vector((0,s,0));normal=d.cross(w).normalized()*s
        w=(w-d*d.dot(w)).normalized()
        rows.append([p+w*f+normal*h for f,h in [(-.044,-.02),(-.046,-.001),(-.039,.009),(-.018,.017),(.011,.013),(.02,.002),(.024,-.011),(.018,-.038),(.002,-.041)]])
    loft('K5 | Structural rail',rows,lacquer,smooth=True)
    tube('K5 | roof seal',[r[1] for r in rows],.0055,edgeblack)
    tube('K5 | window seal',[r[-2] for r in rows],.006,edgeblack)
    # Regular split spokes, set from the same polar coordinates on all four wheels.
    for hub in XH:
        for i in range(5):
            ang=i*T/5+pi/2
            def wheelp(r,a,y):return Vector((hub+r*cos(ang+a),s*y,.36+r*sin(ang+a)))
            for sign in [-1,1]:
                tip=wheelp(.277,.248*sign,1.066)
                base=wheelp(.054,.087*sign,1.098)
                axis=(tip-base).normalized()
                across=axis.cross(Vector((0,1,0))).normalized()
                shape=[]
                for k,wd in [(0,.014),(.163,.0145),(.88,.0118),(1,.0118)]:
                    p=base.lerp(tip,k)
                    shape.append([p+across*wd,p-across*wd,p-across*wd-Vector((0,.021*s,0)),p+across*wd-Vector((0,.021*s,0))])
                loft('K5 | alloy spoke',shape,graphite,be=.003)
                tube('K5 | cut face',[r[0] for r in shape],.0038,chrome)
                tube('K5 | cut face',[r[1] for r in shape],.0038,alloy)
parent=None


def newview(name,eye,tgt,lens):
    return photo_cam(name,carMat@Vector(eye),carMat@Vector(tgt),lens)
rearCam=newview('Rear',(-4.5,3.61,1.421),(-1.12,.13,.532),48)
rearCam.data.clip_start=2.85
profile=newview('Wheelbase',(0,5.125,.55),(0,0,.55),32)
profile.data.type='ORTHO';profile.data.ortho_scale=5.68
profile.data.clip_start=3.652


# Freestanding nickel wet bar, open bottle niche and one lacquer stool
gbar=group4('SILVER / minibar',1)
bar=link(O.new('B05 | Bar & stool',None),(-.74,-5.18,0))
bar.rotation_euler.z=rad(-9)
bar.scale=(.865,.866,.86)
bar.empty_display_size=.16
parent=bar
satin=mat('Palladium','e0e1ea',.237,.87,.331)
edge=mat('Bright trim','fbf9ff',.137,.93,.48)
smoke=mat('Smoky quartz','180e17',.14,.556,.506)
ox=mat('Oxblood gloss','91041a',.22,.16,.496)
redhide=mat('Patent leather','9f001e',.233,.13,.48)
creme=mat('Parchment','e9ccb1',.438,.06,.11)
champ=mat('Rose gold','e2ae86',.214,.8,.145)
midnight=mat('Ebony wood','170916',.35,.25)
tubeLED=mat('Raspberry light','ff1649',.18,.154,.24,4.92)
almond=mat('Vanilla LED','fff2e6',.19,.156,.201,2.45)
barmat=mat('Silver rib','a0a1ae',.268,.73,.321)
mirror=mat('Mirrored core','240e1a',.2,.58,.3)
def expo(v,p):return math.copysign(abs(v)**p,v)
def oval(a,b,p=.62,k=132):
    return [(a*expo(cos(t),p),b*expo(sin(t),p)) for t in seq(0,T,k)]
def stone(n,a,b,z1,z2,m,be=.018,p=.62):
    return loft(n,[[(x,y,z) for x,y in oval(a,b,p)] for z in (z1,z2)],m,be=be)
def trim(n,a,b,z,r,m,p=.62):
    return tube(n,[(x,y,z) for x,y in oval(a,b,p)],r,m,True)
def lathe(n,x,y,sections,m,k=48):
    return loft(n,[[(r*cos(t),r*sin(t),z) for t in seq(0,T,k)] for z,r in sections],m,(x,y,0),smooth=True)
stone('Luna | plinth',.752,.318,.002,.067,graphite,.021)
stone('Luna | inset',.706,.29,.046,.166,satin,.032)
trim('Luna | foot light',.708,.29,.094,.011,tubeLED)
stone('Luna | bottom shell',.863,.356,.134,.273,satin,.059)
trim('Luna | edge inlay',.844,.349,.21,.008,edge)
stone('Luna | sill',.79,.334,.268,.303,smoke,.012)
trim('Luna | perimeter',.773,.329,.292,.006,tubeLED)
box('Luna | wine mirror',(0,.185,.567),(1.37,.169,.592),mirror,.059)
for i in range(35):
    x=-.62+i*1.24/34
    tube('Luna | flutes',[(x,.093,.299),(x,.093,.825)],.0082,berry)
for s in [-1,1]:
    # Streamlined curved silver end supports wrap the opening.
    sections=[]
    for u in seq(0,1,42)+[1]:
        x=.646+.174*sin(pi*u)**.86
        radx=.117+.131*(cos(pi*u)**4)
        sections.append([(s*(x+radx*cos(a)),(.34+.029*cos(2*pi*u))*sin(a),.192+.733*u) for a in seq(0,T,72)])
    loft('Luna | liquid endcap',sections,satin,smooth=True)
    for j in [-1,1]:
        a=1.34+j*.108
        tube('Luna | polished flute',[(s*(.646+.174*sin(pi*u)**.86+(.117+.131*(cos(pi*u)**4))*cos(a)),-(.34+.029*cos(2*pi*u))*sin(a)-.002,.192+.733*u) for u in seq(.097,.951,52)],.005,edge)
    tube('Luna | inside glow',[(s*(.564+.176*sin(pi*u)**.8),-.116,.262+.591*u) for u in seq(0,1,48)],.008,tubeLED)
stone('Luna | canopy',.907,.366,.83,.91,satin,.038)
stone('Luna | top shadow',.903,.354,.9,.961,smoke,.017)
trim('Luna | floating edge',.905,.355,.924,.009,tubeLED)
stone('Luna | countertop',1.036,.435,.944,1.045,satin,.048)
stone('Luna | serving surface',.992,.394,1.04,1.058,graphite,.009)
trim('Luna | silver lip',.995,.399,1.041,.007,edge)
trim('Luna | neon vein',1.032,.432,.986,.005,almond)
tube('Luna | shelf wash',[(-.622,-.132,.825),(.622,-.132,.825)],.012,almond)
bottlemats=[mat('Apéritif / '+str(i),h,.158,.286,.51,.23)for i,h in enumerate(('39101a','185157','951827','8e3e16','d59549','141321','722341'))]
def bottle(x,y,z,r,h,i):
    n='Vintage %02d'%i
    neck=.657 if i%3==0 else .627 if i%3==1 else .54
    profile=[(0,.782),(.014,.929),(.052,1),(neck-.055,1),(neck,.993),(neck+.04,.941),(neck+.092,.536),(neck+.124,.323),(.942,.31),(.96,.398),(.981,.397),(.987,.233)]
    ob=lathe(n,x,y,[(z+h*f,r*w) for f,w in profile],bottlemats[i%7])
    disc(n+' | band',(x,y,z+h*.356),r*1.007,h*.27,[creme,graphite,berry,midnight][i%4],.002)
    for fh in [.222,.472]:
        ring(n+' | gilt',(x,y,z+fh*h),r*1.01,.002,champ)
    capmat=[champ,edge,graphite,redhide][i%4]
    disc(n+' | neck',(x,y,z+h*.941),r*.38,h*.142,capmat,.003)
    ball(n+' | seal',(x,y-r*1.008,z+h*.361),(r*.317,.003,r*.318),edge if i%4 in [1,2] else berry)
    if i in [0,2,3,4,6]:
        lettering('0'+str(i+1),(x,y-r*1.008-.004,z+h*.343),.0165,creme,align='CENTER')
    if i%2==0:ring(n+' | neck foil',(x,y,z+.756*h),r*.38,.0025,champ)
for i,h in enumerate([.357,.413,.33,.397,.365,.431,.328,.415]):
    bottle(-.552+i*.157,-.139+.023*cos(i*3.4),.304,.053+.014*(i%3==0),h,i)
for z in [.368,.401]:
    tube('Luna | rack',[(-.675,-.255,z),(.675,-.255,z)],.008,edge)
for x in [-.462,.462]:
    tube('Luna | pin',[(x,-.255,.301),(x,-.255,.407)],.008,edge)
# Cut crystal stemware and garnishes
glass=mat('Crystal','ece8ea',.077,.071,.207)
socket(glass)['Transmission Weight'].default_value=.94
socket(glass)['IOR'].default_value=1.47
juice=mat('Cranberry','da002d',.147,.111,.32,.29)
cherry=mat('Griotte','be0018',.145,0,.49,.24)
def coupe(x,y,z,angle):
    disc('Crystal | foot',(x,y,z+.005),.069,.01,glass,.0042)
    ring('Crystal | lip',(x,y,z+.006),.066,.002,edge)
    lathe('Crystal | stem',x,y,[(z+h,r)for h,r in [(0,.026),(.014,.019),(.022,.007),(.149,.006),(.172,.011),(.176,.018)]],glass)
    lathe('Crystal | bowl',x,y,[(z+h,r)for h,r in [(.167,.012),(.172,.022),(.268,.121),(.282,.13),(.284,.129),(.28,.126),(.268,.117),(.178,.019)]],glass)
    lathe('Cocktail',x,y,[(z+h,r)for h,r in [(.178,.016),(.184,.023),(.256,.103),(.261,.11),(.2615,.108)]],juice)
    ring('Cocktail | frost',(x,y,z+.283),.129,.0023,edge)
    tube('Cocktail | pin',[(x-.092*angle,y,z+.232),(x+.131*angle,y,z+.348)],.0027,champ)
    for i in range(2):
        ball('Cherry',(x+(.033+.036*i)*angle,y,z+.3+.019*i),(.023,.023,.024),cherry)
    ball('Cocktail | jewel',(x+.131*angle,y,z+.348),(.008,.008,.008),edge)
def shaker(x,y,z):
    lathe('Shaker',x,y,[(z+h,r)for h,r in [(.001,.042),(.005,.054),(.018,.057),(.192,.082),(.218,.082),(.228,.077),(.26,.042),(.267,.041),(.271,.045),(.311,.045),(.317,.041)]],edge)
    for h,r in [(.198,.082),(.218,.082),(.27,.042)]:ring('Shaker | lip',(x,y,z+h),r,.003,graphite)
surfZ=1.058
shaker(.479,.126,surfZ)
bottle(.703,.07,surfZ,.064,.422,0)
bottle(.301,.19,surfZ,.066,.311,4)
coupe(-.376,-.141,surfZ,1)
coupe(-.019,.021,surfZ,-1)
lathe('Bottle bucket',-.682,.067,[(surfZ+h,r)for h,r in [(.0,.112),(.01,.123),(.249,.157),(.258,.154),(.259,.145),(.245,.143),(.026,.11)]],satin)
ring('Bucket lip',(-.682,.067,surfZ+.26),.15,.009,edge)
for dx in [-.158,.158]:ball('Knob',(-.682+dx,.067,surfZ+.173),(.024,.024,.021),champ)
for j in range(12):
    t=j*2.399
    o=box('Ice',(-.682+.106*cos(t),.067+.104*sin(t),1.276+.051*sin(1.777*j)),(.069,.072,.085),glass,.009,t)
    o.rotation_euler.x=.3*j
frame=Matrix.Translation((-.682,.067,1.086))@Matrix.Rotation(-.31,4,'Y')
bottle(0,0,0,.062,.383,1)
frame=Matrix.Identity(4)
for j in range(8):box('Bar | smart controls',(.328+.029*j,-.228,1.061),(.016,.059,.005),tubeLED if j<3 else barmat,.002)
# Companion stool
local((1.352,-.117,0),-1.173)
lathe('Cherry | tulip pedestal',0,0,[(z,r)for z,r in [(.003,.226),(.024,.258),(.049,.229),(.068,.145),(.095,.069),(.15,.037),(.622,.035),(.66,.102),(.681,.229)]],satin)
ring('Cherry | footrest',(0,0,.296),.181,.014,edge)
for j in [-1,1]:
    tube('Footrest stay',[(0,0,.329),(.182*j,0,.296)],.01,edge)
disc('Cherry | seat pan',(0,0,.692),.265,.061,chrome,.026)
cushion=disc('Cherry | seat',(0,0,.77),.278,.134,redhide,.058)
cushion.modifiers[0].segments=12
ring('Cherry | piping',(0,0,.774),.279,.0045,ox)
pad=[]
for a in seq(-1.362,1.362,48)+[1.362]:
    h=.84+.234*cos(a)
    pad.append([(r*sin(a),r*cos(a),z)for z,r in [(.722,.265),(.728,.313),(h-.044,.321),(h,.306),(h+.018,.271),(h,.233),(h-.046,.224),(.768,.226)]])
rnd(loft('Cherry | back',pad,redhide,smooth=True),2)
tube('Cherry | piping',[p[4] for p in pad],.005,ox)
tube('Cherry | band',[p[1] for p in pad],.014,edge)
frame=Matrix.Identity(4)
def barlight(n,loc,target,power,code,w,h,gloss=True):
    l=light4(n,loc,target,power,code,w,h);l.visible_glossy=gloss
    return l
barlight('Niche light',(0,-.173,.807),(0,-.132,.31),5,'ff916c',1.146,.126,False)
barlight('Niche bounce',(0,-.214,.324),(0,-.122,.65),2,'ff1438',1.066,.079,False)
barlight('Silver | softbox',(-.39,-1.917,2.333),(0,0,.91),74,'fff4ee',1.36,.217)
barlight('Silver | edge',(-1.655,-.42,1.15),(0,0,.653),15,'3ae6f2',.065,1.361)
barlight('Silver | key',(1.906,.143,1.814),(.34,0,.695),41,'ff2557',.133,1.372)
barlight('Silver | underside',(0,0,.112),(0,0,0),4,'ff2038',1.051,.35,False)
parent=None
barCam=photo_cam('Cherry bar',(.535,-8.542,1.525),(-.443,-5.17,.645),41)

bpy.context.view_layer.update()
for sc in bpy.data.scenes:
    sc.use_fake_user=True
    sc.render.filepath='//B05-'+sc.name[:2]+'-'
    sc.render.resolution_percentage=100
    sc.render.use_border=False;sc.render.use_crop_to_border=False
S.frame_set(47)
S.render.use_motion_blur=True;S.render.motion_blur_shutter=.235
S.render.resolution_x=1920;S.render.resolution_y=1080
S.cycles.samples=48;S.cycles.adaptive_threshold=.022
for obj in [barCam,rearCam,profile]:obj.data.display_size=.22

stage_id='B06'
# The chair is drawn directly in Blender around its centre of suspension.
gchair=group4('Luna / hanging chair',6)
pod=link(O.new('B06 | Suspension axis',None),(7.314,2.534,0))
pod.rotation_euler.z=rad(-6)
pod.empty_display_size=.122
parent=pod
pearl=mat('Moon pearl','d6cdd8',.212,.617,.532)
lining=mat('Mulberry velvet','58061f',.61,.085,.05,0,.291)
piping=mat('Garnet satin','da3359',.316,.566,.226)
velour=mat('Cherry silk','8a0423',.24,.30,.27,0,.123)
holo=mat('Liquid pearl jacquard','d2c6d7',.219,.588,.312,0,.103)
lace=mat('Lustrous fringe','e0c2d6',.401,.454,.14,0,.25)
platinum=M['B05 / Bright trim']
warmstrip=mat('Pearl LED','ffe9df',.241,.341,.21,1.27)
for clothM in [lining,velour,lace]:bump(clothM,373,.35,.0017)
fac=node(holo,'LayerWeight',-851,124);fac.inputs['Blend'].default_value=.53
ir=rng(holo,fac.outputs['Facing'],[(0,'f3e0df'),(.17,'eaa5c7'),(.32,'82b4db'),(.53,'ca9ee9'),(.72,'fd8ebe'),(.86,'6cc4ce'),(1,'f7dfe5')])
bind(holo,ir,socket(holo)['Base Color'])
bump(holo,170,.22,.0007)
# The opening is cut deeper at the bottom for a returned, rounded sitting lip.
z0=1.332
def ecap(a):return 2.073-.128*sin(a)+.196*max(0,-sin(a))**3
def egg(a,phi,wall=0):
    u=sin(phi)*cos(a);v=cos(phi);w=sin(phi)*sin(a)
    return Vector(((.832-wall)*u*(1-.142*w),(.718-wall)*v-.048*(1-w),z0+(1.034-wall)*w))
def discgrid(n,coord,material,rows,ncol=164):
    grid=[[coord(i*T/ncol,j/rows) for i in range(ncol)] for j in range(rows+1)]
    f=[(j*ncol+i,j*ncol+(i+1)%ncol,(j+1)*ncol+(i+1)%ncol,(j+1)*ncol+i)for j in range(rows) for i in range(ncol)]
    f.append(tuple(range(ncol)))
    return mesh(n,[p for r in grid for p in r],f,material,smooth=True)
discgrid('Luna | egg shell',lambda a,t:egg(a,.004+(ecap(a)-.004)*t),pearl,95)
discgrid('Luna | upholstered well',lambda a,t:egg(a,.004+(ecap(a)-.015)*t,.075+.008*math.sin(a*13)**2*math.sin(pi*t)**.5),lining,82)
rolled=[]
for a in seq(0,T,164)+[T]:
    rolled.append([egg(a,ecap(a)+dp,d) for dp,d in [(0,0),(.017,.001),(.031,.009),(.043,.026),(.044,.039),(.042,.054),(.027,.065),(.006,.072),(-.012,.075)]])
skin('Luna | round return',rolled,pearl)
tube('Luna | fine silver edge',[p[3] for p in rolled[:-1]],.008,platinum,True)
tube('Luna | soft glow',[p[6] for p in rolled[:-1]],.006,warmstrip,True)
tube('Luna | welt',[egg(a,ecap(a)-.028,.083) for a in seq(0,T,164)],.011,piping,True)
# Ceiling rose, swivel, interlocking metal chain
disc('Luna | ceiling rose',(0,0,2.929),.124,.042,satin if 'satin' in globals() else steel,.012)
disc('Luna | ceiling boss',(0,0,2.896),.058,.045,chrome,.006)
disc('Luna | stud',(0,0,2.37),.068,.028,platinum,.009)
disc('Luna | stud cap',(0,0,2.389),.036,.037,alloy if 'alloy' in globals() else steel,.007)
def looplink(z,angle,w,l):
    pts=[]
    for a in seq(0,T,52):
        x=w*cos(a)
        pts.append((x*cos(angle),x*sin(angle),z+w*sin(a)+(l if sin(a)>=0 else -l)))
    tube('Luna | link',pts,.0092,platinum,True)
for i in range(7):
    looplink(2.428+i*.070,rad(24)+(i%2)*pi/2,.026,.02)
# Seat base, seams and quilted cushions.
base=ball('Luna | seat',(0,-.005,.676),(.61,.465,.151),velour)
tube('Luna | seat welt',[(.607*cos(t),-.005+.462*sin(t),.677) for t in seq(0,T,112)],.0065,piping,True)
def pillow(n,p,ang,d,m,sew,seed):
    global frame
    frame=Matrix.Translation(p)@Matrix.Rotation(ang[2],4,'Z')@Matrix.Rotation(ang[1],4,'Y')@Matrix.Rotation(ang[0],4,'X')
    w,h,b=d
    def puff(u,v,sign):
        U=max(0,1-u*u);V=max(0,1-v*v)
        edge=1-U*V
        ripple=(.0038*math.sin(18*u+seed+4*v)+.0021*math.sin(37*u+v)+.0025*math.cos(42*v+u+seed))*(edge**2)
        pinch=(.018*math.cos(16*v+4*u+seed)**8*(abs(u)**3)+.021*math.sin(15*u+v+seed)**8*(abs(v)**3))
        x=w*u*(1-.109*V+.029*cos(6*v+seed))
        z=h*v*(1-.087*U+.026*cos(u*7))
        y=.023*u*v+.013*sin(u*3+seed)+sign*(.003+max(.041,b-pinch)*(U*V)**.498)+ripple
        return (x,y,z)
    ns=seq(-1,1,60)+[1]
    for d in [-1,1]:skin(n,[[puff(u,v,d) for v in ns] for u in ns],m)
    pts=[]
    for j in range(4):
        for t in seq(-1,1,61):
            u,v=[(t,-1),(1,t),(-t,1),(-1,-t)][j]
            pts.append(puff(u,v,0))
    tube(n+' | cord',pts,.0054,sew,True)
    frame=Matrix.Identity(4)
pillow('Luna | rear cushion L',(-.275,.173,1.136),(-.275,-.19,.28),(.322,.365,.143),velour,piping,2)
pillow('Luna | rear cushion R',(.213,.159,1.14),(-.29,.148,-.17),(.331,.407,.168),holo,lace,12)
pillow('Luna | side cushion L',(-.414,-.149,1.017),(-.384,-.224,.526),(.244,.28,.117),holo,lace,5)
pillow('Luna | side cushion R',(.408,-.121,.993),(-.268,.297,-.567),(.236,.262,.112),velour,piping,1)
# Small throw following the front of the cushion, returning over the rim then hanging free.
knots=[(.048,.865),(-.104,.862),(-.287,.817),(-.454,.813),(-.602,.811),(-.679,.763),(-.715,.68),(-.731,.52),(-.742,.334),(-.773,.211)]
def shawl(u,v):
    q=v*(len(knots)-1);i=min(len(knots)-2,int(q));k=q-i
    y,z=[knots[i][j]*(1-k)+knots[i+1][j]*k for j in [0,1]]
    w=.19+.116*v**2
    x=-.032+.156*v**2+(2*u-1)*w+.011*sin(4*v+6*u)
    warp=u+.026*cos(14*u+5*v)+.031*sin(7*u-7*v)
    drape=.021*sin(21*warp+2*sin(3*v))+.007*cos(49*u+10*v)+.026*sin(10*warp-2.44*v)+.005*sin(71*warp+3*v)
    z+=drape*(1-.886*ease((v-.36)/.324))+.062*sin(6*u+.34)*v**6+.04*u*v**5
    y+=drape*(.2+ease((v-.3)/.43))-.046*v**4*u
    ell=1-(x/.61)**2-((y+.005)/.465)**2
    if ell>0:
        limit=.676+.151*sqrt(ell)+.016
        z=.5*(limit+z+sqrt((limit-z)**2+.000075))
    return (x,y,z)
throw=skin('Luna | silk throw',[[shawl(u,v) for u in seq(0,1,87)+[1]] for v in seq(0,1,65)+[1]],holo)
mj=throw.modifiers.new('Silk','SUBSURF');mj.levels=1;mj.render_levels=1
mj=throw.modifiers.new('Hem','SOLIDIFY');mj.thickness=.014
for u in [0,1]:tube('Luna | hem',[shawl(u,v) for v in seq(0,1,87)+[1]],.005,lace)
tube('Luna | bound edge',[shawl(t,1) for t in seq(0,1,88)+[1]],.006,lace)
for j in range(42):
    x,y,z=shawl((j+.5)/42,1)
    for k in [-1,0,1]:
        tube('Luna | fringe',[(x+.003*k,y,z),(x+.003*k+.004,y+.008*cos(j),z-.025),(x+.006*k+.006*sin(j),y+.008*sin(j),z-.059-.008*cos(4*j))],.0014,lace)
def podlamp(n,p,t,e,h,w,r):
    L=light4(n,p,t,e,h,w,r);L.visible_glossy=True;return L
podlamp('Luna | soft window',(-.636,-1.682,2.335),(0,0,1.172),34,'ffebfb',1.066,.338)
podlamp('Luna | interior',(0,-.323,1.948),(0,.092,.856),5,'ffbccd',.43,.136)
podlamp('Luna | rim',(.963,-.218,2.234),(.244,0,1.079),15,'ff2156',.112,1.236)
podlamp('Luna | bounce',(-1.137,.135,1.779),(-.35,-.29,1.12),11,'74ffff',.13,.973)
parent=None
chairCam=photo_cam('Moon chair',(5.329,-.934,1.618),(7.289,2.543,1.445),40)
chairCam.data.display_size=.16

for sc in bpy.data.scenes:
    sc.use_fake_user=True
    sc.render.filepath='//B06-'+sc.name[:2]+'-'
S.frame_set(47)
S.render.resolution_x=1920;S.render.resolution_y=1080
S.render.use_motion_blur=True;S.render.motion_blur_shutter=.235
S.cycles.samples=48;S.cycles.adaptive_threshold=.022
bpy.context.view_layer.update()
print('Suspension',pod.location[:],len(pod.children),'components',flush=True)
