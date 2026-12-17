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
    m=bpy.data.materials.new('B03 / '+n)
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
shadeblack=mat('Piano black','0b0c11',.185,.58,.47)
inset=mat('Vents','06070b',.59,.1)
red=getm('Lamps');ruby=getm('Black cherry lacquer')
cream=getm('Pearl composite');cove=getm('Reflected light');optic=getm('Smoke glass')
turq=mat('Cold plasma','68f6f5',.21,.15,0,3.)
neon=mat('Vermilion tube','ff152a',.21,.0,0,6.8)
white=mat('Pearl display','fff3ec',.35,.04,0,2.6)
carbon=mat('Forged carbon','25222a',.33,.38,.36)
shade(carbon,[(.26,'070711'),(.71,'302d32')],125)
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
# Build a new skin continuously around circular arch hems, independent from the B02 proxy.
setgroup(8,origin)
keep={'tyre','rim','hub','spoke','inner','stalk','mirror','panoramic canopy','window trim','A pillar'}
for ob in list(origin.children):
    if ob.name.startswith('GT | ') and ob.name.split(' | ')[1].split('.')[0] not in keep:hide(ob)
def bell(x):return math.exp(-x*x)
def ease(v):v=clamp(v);return v*v*(3-2*v)
def width(x):
    return .952+.105*bell((x-1.425)/.686)+.12*bell((x+1.45)/.75)-.085*ease((x-2.04)/.33)-.091*ease((-x-2.04)/.37)
def top(x,t,s=1):
    # t is fraction from centreline to shoulder, including the fender crown
    a=clamp((x-1.81)/.54)
    xx=x-a*a*(.061*t*t+.082*t**6)
    w=width(x)
    z=.682-.037*x-.126*clamp((x-.80)/1.55)**1.65+.044*bell((x+1.96)/.37)-.043*a**7
    peak=.713-.032*x+.196*bell((x-1.425)/.546)+.136*bell((x+1.45)/.57)-.173*a*a-.054*a**7
    z+=(peak-z)*ease((t-.31)/.56)
    z+=.017*bell((t-.63)/.064)-.010*bell((t-.397)/.19)-.048*ease((t-.88)/.12)
    return (xx,s*w*t,z)
def arch(x):
    d=min(abs(x-1.423),abs(x+1.43))
    return .36+sqrt(max(0,.395**2-d*d)) if d<=.395001 else .14
def hem(x,s,h=None):
    z=arch(x) if h is None else h
    u=top(x,1,s)
    return (u[0]+.022,s*(width(x)+.009),z)
def seq(p,q,n):return [p+(q-p)*j/n for j in range(n)]
def side(x,z,s):
    xx,yy,topZ=top(x,1,s)
    v=clamp((topZ-z)/(topZ-.14))
    u=ease(v/.18)
    return (xx+.022*v,s*(abs(yy)+.009*u+sin(pi*v)*(.011-.061*bell((x+.48)/.645))),z)
# Vertical spring points and 64-segment semicircles avoid a sloped cut across the tyre.
stations=[]
l=-2.29
for hubx in [-1.43,1.423]:
    stations.extend([(x,.14) for x in seq(l,hubx-.395,34 if l<-2 else 85)])
    stations.append((hubx-.395,.14))
    stations.extend([(hubx-.395*cos(a),.36+.395*sin(a)) for a in [pi*i/64 for i in range(65)]])
    l=hubx+.395
stations.extend([(x,.14) for x in seq(l,2.35,33)]+[(2.35,.14)])
# Separate fender and door patches with a precise open arch, no subdivision shrinkage.
for s in [-1,1]:
    xs=sorted(set(x for x,z in stations))
    skin('V3.GT | Shoulder',[[top(x,i/36,s) for i in range(37)] for x in xs],paint)
    panels=[]
    for x,h in stations:
        xx,y,z=top(x,1,s)
        a=clamp((x-1.82)/.53)
        sculpt=bell((x+.461)/.627)
        w=abs(y)
        dz=z-h
        panels.append([side(x,z-(z-h)*t/28,s) for t in range(29)])
    skin('V3.GT | Valance continuous to arch',panels,paint)
    for i,hub in enumerate((-1.43,1.423)):
        p=[(hub-.395,.14)]+[(hub-.395*cos(t),.36+.395*sin(t)) for t in [j*pi/64 for j in range(65)]]+[(hub+.395,.14)]
        rows=[]
        for x,h in p:
            xx,y,z=side(x,h,s)
            rows.append([(xx,y,z),(xx,y-s*.022,z-.004),(xx-.001,s*.728,z-.005)])
        skin('V3.GT | Turned arch lip',rows,carbon)
        tube('V3.GT | Wheel opening', [r[0] for r in rows],.008,paint)
        # Rim highlights follow the tyre centre, not the body silhouette.
        for radius,tubeR,material in [(.33,.003,carbon),(.29,.008,chrome),(.271,.004,steel),(.163,.006,steel),(.048,.006,matte)]:
            tube('V3.GT | Rim bead',[(hub+radius*cos(t),s*(1.046 if radius>.3 else 1.066),.36+radius*sin(t)) for t in [T*i/56 for i in range(56)]],tubeR,material,True)
        for j in range(12):
            t=j*pi/6
            tube('V3.GT | Split spoke',[(hub+rr*cos(t+aa),s*yy,.36+rr*sin(t+aa)) for rr,aa,yy in ((.09,.016,1.091),(.156,-.042,1.083),(.261,-.029,1.065))],.009,steel)
        box('V3.GT | Caliper',(hub-.164,s*1.066,.36),(.072,.021,.235),ruby,.009)
    def hood(x,t,lift):
        xx,yy,zz=top(x,t,s)
        return (xx,yy,zz+lift)
    runners=[]
    for t in [j/40 for j in range(41)]:
        x=2.245-.428*t**1.36
        u=.448+.482*t
        w=.077+.029*sin(pi*t)
        runners.append([hood(x+w*b,u,.006) for b in seq(-1,1,7)+[1.]])
    skin('V3.GT | Smoked light recess',runners,inset)
    for j,d in enumerate((.027,-.037)):
        tube('V3.GT | Single light contour',[hood(2.245-.428*t**1.36+d,.448+.482*t,.012) for t in seq(.029+.14*j,.966,57)],.006 if j else .0095,ice)
    tube('V3.GT | Clamshell shut line',[hood(1.046+1.13*t,.566-.195*t,.0038) for t in seq(0,1,52)],.0038,matte)
    def surf(x,z,d=.003):
        xx,yy,zz=side(x,z,s);return (xx,yy+s*d,zz)
    door=[(.78,.607),(.822,.453),(.80,.216),(.211,.191),(-.80,.184)]
    tube('V3.GT | Shutline',[surf(x,z) for x,z,q in bez([(x,y,0) for x,y in door])],.0035,matte)
    tube('V3.GT | Handle',[surf(x,.604,.013) for x in seq(-.497,-.298,11)],.014,steel)
    tube('V3.GT | Front sill',[surf(x,.155,.009) for x in seq(1.856,2.34,22)],.026,carbon)
    tube('V3.GT | Skirt',[(-.996,s*1.046,.146),(-.75,s*1.01,.131),(.53,s*.984,.125),(.989,s*1.03,.147)],.043,carbon)
    skin('V3.GT | Sculpted intake',[[surf(-.998+.713*u,.297+.208*u+.277*(1-u)*v+.017*sin(pi*u),.006) for v in seq(0,1,18)+[1]] for u in seq(0,.99,28)],carbon)
    tube('V3.GT | Side blade',[surf(-.998+.723*u,.296+.210*u+.017*sin(pi*u),.017) for u in seq(0,1,26)],.014,paint)
    fair('V3.GT | Rear LED',[(-2.285,s*.94,.647),(-2.34,s*.76,.641),(-2.312,s*.52,.656),(-2.312,0,.652)],.018,red)
# Complete front and rear, with an unbroken curved bumper below the lamps.
def nose(y,z,dx=0):return 2.35+.025*(.46-z)/.32-.061*(abs(y)/.909)**2-.082*(abs(y)/.909)**6+dx
for end in (2.35,-2.29):
    rr=[]
    for j in range(-36,37):
        xx,y,h=top(end,abs(j)/36,1 if j>=0 else -1)
        ss=1 if j>=0 else -1
        rr.append([(xx+.022*t,y+ss*min(1,abs(y)*8)*(.009*ease(t/.18)+sin(pi*t)*(.011-.061*bell((end+.48)/.645))),h+(.14-h)*t) for t in [i/28 for i in range(29)]])
    skin('V3.GT | Bumper skin',rr,paint)
def grille(path,d):
    return mesh('V3.GT | Recess',[(nose(y,z,d),y,z) for y,z in path],[tuple(range(len(path)))],inset)
for s in (-1,1):
    q=[(.036,.158),(.401,.158),(.302,.315),(.038,.308)]
    grille([(s*y,z) for y,z in q],.014)
    # grid-like horizontal slats below curved light
    pts=[(.443,.142),(.836,.148),(.856,.353),(.555,.313)]
    skin('V3.GT | Air channel',[[(nose(s*y,z,.027),s*y,z) for y,z in [(.44+t*.392,.148),(.555+t*.301,.313+t*.039)]] for t in seq(0,1,14)+[1]],inset)
    for k in range(3):
        tube('V3.GT | Louver',[(nose(y,.178+.046*k,.033),s*y,.178+.046*k) for y in seq(.48+.032*k,.836,14)],.007,sill)
    tube('V3.GT | Splitter strake',[(nose(y,z,.028),s*y,z) for y,z in [(.379,.145),(.517,.326),(.86,.374)]],.015,carbon)
xs=seq(-.878,.878,68)+[.878]
loft('V3.GT | Front splitter',[[(nose(y,.14,d),y,z) for d,z in [(.036,.101),(.047,.132),(-.343,.149),(-.343,.106)]] for y in xs],carbon,be=.01)
box('V3.GT | dark undertray',(0,0,.129),(4.28,1.465,.059),inset,.022)

socket(ice)['Emission Strength'].default_value=6.7
# New physical backplate, repositioned for the existing camera. Panels reference the same campaign.
setgroup(9)
plate=bpy.data.images['Crimson-Orbit.png']
for material in [getm('Orbit | source'),getm('OLED')]:
    for n in material.node_tree.nodes:
        if n.type=='TEX_IMAGE':n.image=plate
        if n.type=='EMISSION':n.inputs['Strength'].default_value=1.48
for ob in S.objects:
    if ob.name.startswith('Display | city'):
        i=int(ob.name.partition('.')[2] or '0')
        area=[(.09,.08,.65,.325),(.839,.265,1,.622),(.03,.34,.313,.63)][i]
        x1,y1,x2,y2=area
        for k,co in enumerate([(x1,y1),(x2,y1),(x2,y2),(x1,y2)]):ob.data.uv_layers.active.data[k].uv=co
cam=S.camera
plateob=O['Exterior | projected city']
d=40;w=36/cam.data.lens*d;h=w*9/16
for i,(u,v) in enumerate([(0,0),(1,0),(1,1),(0,1)]):
    plateob.data.vertices[i].co=cam.matrix_world@Vector((w*(-.547+.452*u),h*(-.214+.573*v),-d))
plateob.data.update()
# Rear wall bounce and reversed spectrum
def lamp(n,p,to,e,c,w,h,df=1,spec=1):
    if n in O:ob=O[n]
    else:
        ob=O.new(n,bpy.data.lights.new(n,'AREA'))
        C['10 | Lighting and cameras'].objects.link(ob)
    d=ob.data
    d.energy=e;d.color=color(c)[:3];d.shape='RECTANGLE'
    d.size=w;d.size_y=h;d.diffuse_factor=df;d.specular_factor=spec
    ob.location=p;ob.rotation_euler=(Vector(to)-Vector(p)).to_track_quat('-Z','Y').to_euler()
    return ob
def relight(n,e,c):
    L=O[n].data;L.energy=e;L.color=color(c)[:3]

for key,e,hue in [('Facade blue',54,'15dddd'),('Window softbox',138,'5ccfd9'),('City reflection',31,'32fded'),('City edge',51,'ef1040'),('City line cherry',16,'ff1537'),('City line blue',16,'05fed3'),('Facade red',27,'ff0e39'),('GT silhouette',17,'59dbf5'),('Paint strip cool',32,'abe6f4'),('Warm stair',9,'ff7b72'),('Pit wash',7,'ffaf79'),('Pit key',28,'ffd9bc'),('Console edge',25,'39d6fa'),('Ground ambient',25,'ff9b79'),('Cove light',20,'ff714c'),('Landing reveal',46,'ffdfd6')]:
    relight(key,e,hue)
lamp('Eclipse',(-5.7,3.2,4.7),(-4,-.3,.6),15,'ff4146',4.1,.35)
lamp('Traffic',(-7.5,-3.14,1.2),(-4,-1.1,.15),18,'11e7e1',.08,2.65)
lamp('Laser wash',(-2.04,2.45,3.35),(.2,.55,1.44),41,'ff153a',1.29,1.98)
lamp('Sign bleed',(7.21,1.92,1.65),(8.6,1,1.54),24,'ff0833',.55,1.61)
lamp('Pulse',(-7.3,.43,3.06),(2.85,-2.66,1.2),34,'f80a28',2.52,.56)
lamp('Right bounce',(6.8,-2.1,2.8),(4.7,-2.2,.07),67,'40dce5',.36,2.15)
socket(getm('Step light'))['Emission Strength'].default_value=6.9
socket(getm('Luminous stair'))['Base Color'].default_value=color('928b91')
socket(getm('Pearl composite'))['Base Color'].default_value=color('89848c')
for x in ['Tread inlay','Sill wash']:
    for o in S.objects:
        if o.name.startswith(x):o.active_material=getm('Champagne light')
# Edge return and printed campaign imagery from the same original texture
def texcoords(o,area):
    uv=o.data.uv_layers.new(name='Print')
    x,y,X,Y=area
    for p,c in enumerate([(x,y),(X,y),(X,Y),(x,Y)]):uv.data[p].uv=c
    return o
extra=mesh('Window | outer return',[cam.matrix_world@Vector((w*(-.095+.227*u),h*(-.214+.573*v),-d)) for u,v in [(0,0),(1,0),(1,1),(0,1)]],[(0,1,2,3)],getm('Orbit | source'))
texcoords(extra,(.03,0,.53,1))
# Replace the narrow side return with a single tower view; avoid repeating the planetary limb.
for i,(u,v) in enumerate([(.49,.081),(.60,.081),(.60,.547),(.49,.547)]):
    extra.data.uv_layers.active.data[i].uv=(u,v)
blackSky=mat('Overhead black sky','020409',.99)
cap=mesh('Night | upper reveal',[cam.matrix_world@Vector((w*(-.547+.78*u),h*(.3585+.21*v),-40.05)) for u,v in [(0,0),(1,0),(1,1),(0,1)]],[(0,1,2,3)],blackSky)
cap.visible_shadow=False;cap.visible_diffuse=False
extra.visible_shadow=False;extra.visible_diffuse=False
printmat=mat('Photo | proof','ffffff',.41,0,.21)
poster=mat('Photo | premiere','ffffff',.34,.05,.08)
for m,strength in [(printmat,.18),(poster,.88)]:
    tex=node(m,'TexImage',-400,20);tex.image=plate
    bind(m,tex.outputs[0],socket(m)['Base Color']);luminous(m,strength,tex.outputs[0])
paper=mat('Ivory stock','dfd1bb',.59)
whiteink=mat('Pearl type','fbd6ab',.26,.28,0,.24)
cerise=mat('Fashion red','ae0827',.31,.34,.26)
paperblack=mat('Print | velvet','130e14',.54)
photoAreas=[(.836,.24,.999,.654),(.564,.06,.792,.61),(.18,.14,.5,.604),(.059,.266,.342,.914),(.242,.75,.81,.969)]
def posterquad(name,p,w,h,crop,m=poster,upright=True):
    x,y,z=p
    vertices=[(x+(u-.5)*w,y if upright else y+(v-.5)*h,z+(v-.5)*h if upright else z) for u,v in [(0,0),(1,0),(1,1),(0,1)]]
    return texcoords(mesh(name,vertices,[(0,1,2,3)],m),crop)
def lettering(words,p,size,m,flat=False,angle=0,align='LEFT'):
    data=bpy.data.curves.new(words,'FONT');data.body=words;data.size=size
    data.space_character=1.11;data.align_x=align
    data.extrude=.0009;data.bevel_depth=.00021;data.bevel_resolution=1;data.materials.append(m)
    obj=link(O.new('Inscription | '+words,data),p)
    obj.matrix_basis=obj.matrix_basis@Matrix.Rotation(angle,4,'Z')@Matrix.Rotation(0 if flat else pi/2,4,'X')
    return obj
def proof(x,y,z,width,i,rot):
    height=width*1.3
    global frame
    prev=frame
    frame=prev@Matrix.Translation((x,y,z))@Matrix.Rotation(rot,4,'Z')
    box('Tear sheet',(0,0,.003),(width,height,.005),paper,.002)
    posterquad('Selected frame',(0,.03*height,.0065),width*.925,height*.85,photoAreas[i],printmat,False)
    lettering('ORBIT    /   0'+str(i+1),(-width*.45,-height*.465,.007),.048*width,paperblack,True)
    frame=prev
def cylY(n,x,y,z,r,h,m):
    ob=disc(n,(x,y,z),r,h,m,min(.006,h*.2),32)
    ob.matrix_basis=ob.matrix_basis@Matrix.Rotation(pi/2,4,'X')
    return ob
def proCam(p,ang=0):
    global frame
    prev=frame;frame=prev@Matrix.Translation(p)@Matrix.Rotation(ang,4,'Z')
    box('Camera body',(0,0,.101),(.27,.114,.189),nero,.027)
    box('Viewfinder',(.0,.0,.198),(.105,.116,.057),matte,.014)
    box('Grip',(-.12,-.042,.093),(.073,.133,.167),carbon,.022)
    for j in range(7):
        cylY('Lens ring',.015,-.066-j*.027,.091,.084 if j not in [1,3] else .078,.029,[matte,ruby,carbon,steel,matte,carbon,matte][j])
    cylY('Lens',.015,-.258,.091,.072,.008,optic)
    disc('Shutter',(-.095,-.014,.2),.024,.024,steel)
    disc('Dial',(.099,0,.207),.032,.026,matte)
    frame=prev
def books(p,count,seed=13):
    x,y,z=p;rr=random.Random(seed)
    for i in range(count):
        w=rr.uniform(.026,.072);h=rr.uniform(.217,.356)
        box('Books',(x+w*.5,y,z+h*.5),(w,.201,h),rr.choice([paper,pillMat,slate,carbon,ruby,steel]),.003)
        box('Spine',(x+w*.5,y-.102,z+h*.72),(w*.83,.005,.012),rr.choice([paper,cerise,nero]),.0006)
        x+=w+.005
slate=getm('Titanium');pillMat=getm('Bordeaux silk')
setgroup(6)
# Creative desk, edits in progress
box('Equipment shelf',(5.39,5.931,2.208),(5.13,.53,.069),matte,.018)
tube('Task strip',[(2.91,5.69,2.164),(7.87,5.69,2.164)],.014,cove)
for x in (3.01,4.45,5.9,7.78): box('Bracket',(x,6.101,2.044),(.034,.17,.315),steel,.01)
books((2.96,5.83,2.245),13)
books((6.67,5.827,2.245),9,42)
for x in [3.92,4.39,7.56]:
    box('Archive',(x,5.9,2.405),(.407,.329,.319),nero,.012)
    box('Archive | card',(x,5.729,2.416),(.241,.018,.068),paper,.002)
lettering('02:17',(5.404,5.932,2.338),.392,neon,align='CENTER')
box('Clock glass',(5.388,6.023,2.51),(1.494,.11,.494),shadeblack,.055)
for x in [3.712,7.205]:
    box('Monitor speaker',(x,5.74,1.107),(.341,.327,.602),matte,.041)
    for z,r in [(.991,.128),(1.256,.057)]:
        cylY('Speaker lip',x,5.56,z,r,.042,sill)
        cylY('Driver',x,5.53,z,r*.87,.03,shadeblack)
        cylY('Dome',x,5.505,z,r*.393,.018,steel)
    tube('Cable',bez([(x,5.826,.885),(x,6.419,.58),(x+.29,6.1,.29),(x+.17,5.89,.055)]),.012,matte)
# A physical reel display and sound rack to fill the far side
for x in [2.841,7.984]:
    box('Tower',(x,5.86,.677),(.312,.74,1.333),carbon,.035)
    for j in range(13):
        box('Rack module',(x,5.481,.15+j*.09),(.272,.04,.067),nero,.007)
        box('Rack LED',(x-.092,5.458,.15+j*.09),(.021,.008,.011),turq if j%4 else red,.001)
        box('Rack vent',(x+.024,5.458,.15+j*.09),(.135,.01,.021),matte,.001)
for k in range(10):
    box('Channel strip',(6.065+.038*k,5.282,.826),(.026,.218,.033),matte,.004)
    box('Fader',(6.065+.038*k,5.282+.065*cos(k),.849),(.021,.029,.018),whiteink if k%3 else red,.003)
proCam((4.097,5.211,.81),.18)
# Seat arms and spare cards on the desk
for j in range(3):proof(4.65+.062*j,5.315+.022*j,.811+j*.009,.254,j,.208*j)
# Grid wall beside the editing alcove
setgroup(6)
local((8.535,3.202,1.59),-pi/2)
box('Proof rack',(0,.006,0),(2.765,.074,2.225),shadeblack,.034)
for j in range(13):
    box('Clip rail',(-1.30+.214*j,-.046,0),(.009,.012,2.089),sill,.002)
for j in range(10):box('Cross rail',(0,-.046,-1+.223*j),(2.61,.018,.011),sill,.003)
for j,(x,z,wid,ht) in enumerate([(-.879,.142,.792,1.415),(-.035,.43,.736,.782),(.747,.331,.644,.99),(-.04,-.393,.62,.635),(.746,-.547,.706,.467)]):
    box('Poster border',(x,-.064,z),(wid+.044,.014,ht+.044),paper,.002)
    posterquad('Campaign proof',(x,-.073,z),wid,ht,photoAreas[j])
    box('Pin',(x,-.092,z+ht*.5),(.091,.018,.049),steel,.003)
tube('Red vertical',[(1.368,-.065,-1.089),(1.368,-.065,1.089)],.012,neon)
lettering('NIGHT   SHIFT',(-1.27,-.09,-.92),.131,white)
# Left workstation pier 
local((1.854,5.527,0))
box('Film column',(0,.18,1.415),(.965,.511,2.83),carbon,.092)
posterquad('Campaign / full bleed',(0,-.082,1.556),.834,1.98,photoAreas[0])
lettering('ORBIT',(-.398,-.092,.317),.195,white)
for x in [-.438,.438]:tube('Campaign | light',[(x,-.081,.22),(x,-.081,2.565)],.008,red)
setgroup(5)
hide(O['Magazine'])
proof(4.135,-2.95,.018,.381,0,-.092)
proof(4.303,-3.106,.032,.284,1,-.287)
# Lipstick and compact next to printouts
disc('Compact',(3.841,-3.338,.043),.089,.04,chrome)
disc('Lipstick case',(3.653,-3.242,.082),.023,.125,chrome)
disc('Red lipstick',(3.653,-3.242,.17),.017,.06,cerise)
tube('Studio headphones',[(3.717+.17*cos(t),-2.865+.167*sin(t),.057) for t in [rad(-23+221*j/45) for j in range(46)]],.022,matte)
for sx in [3.58,3.858]:
    disc('Headphones | earcup',(sx,-2.942,.068),.091,.079,matte)
    disc('Headphones | cap',(sx,-2.942,.111),.073,.027,chrome)
    disc('Headphones | center',(sx,-2.942,.128),.051,.012,carbon)
disc('Drink lid',(3.47,-3.09,.21),.068,.022,cream)
# Foreground after a shoot. Outside the stairs/sofa circulation.
setgroup(1)
local((-.983,-5.003,.0),-.26)
def roadcase(x,y,w,d,z,h):
    box('Gear | case',(x,y,z+h*.5),(w,d,h),carbon,.038)
    for loc in [z+.04,z+h-.04,z+h*.76]:
        box('Gear | nickel rim',(x,y,loc),(w+.024,d+.023,.026),steel,.008)
    for sign in (-1,1):
        for sy in (-1,1):
            box('Gear | edge',(x+sign*w*.473,y+sy*d*.467,z+h*.50),(.062,.062,h-.018),sill,.011)
        box('Gear | latch',(x+sign*w*.343,y-d/2-.021,z+h*.729),(.094,.046,.13),chrome,.009)
        box('Gear | lock',(x+sign*w*.343,y-d/2-.042,z+h*.729),(.054,.019,.066),shadeblack,.003)
    box('Gear | handle',(x,y-d/2-.029,z+h*.55),(.294,.069,.074),matte,.015)
    lettering('ORBIT   /   UNIT  03',(x-w*.401,y-d/2-.019,z+.097),.056,whiteink)
    box('Case stripe',(x+w*.30,y-d/2-.023,z+.123),(.22,.017,.061),cerise,.002)
roadcase(0,0,1.38,.773,.027,.627)
for x in [-.5,.5]:box('Case | foot',(x,0,.021),(.15,.54,.042),matte)
# Folded aluminium tripod, a souvenir flight tag and silver camera with lens
proCam((-.353,-.097,.665),-.27)
for i in range(3):
    tube('Travel tripod',[(-.393,.225+.036*i,.704),(.512,.164+.036*i,.704)],.02,carbon)
for x in [-.28,.344]:
    box('Tripod | clasp',(x,.239,.704),(.071,.161,.076),sill)
for x,r in [(.298,.082),(.502,.067)]:
    disc('Spare lens',(x,-.127,.776),r,.242,matte)
    for z in [.681,.763,.857,.89]:
        disc('Focus ring',(x,-.127,z),r+.004,.011,steel if z==.857 else shadeblack,.003)
    disc('Lens cap',(x,-.127,.898),r*.77,.009,optic)
proof(-.01,-.077,.66,.311,2,.18)
# Temporary print trail 
for j,(x,y,a) in enumerate([(.973,-.124,.38),(1.077,-.276,-.22),(1.335,-.064,-.59)]):
    proof(x,y,.007+j*.006,.333,[1,0,3][j],a)
# Loop of thin flexible cable
tube('Gear | charge lead',bez([(-.611,.251,.568),(-1.078,.60,.28),(-1.699,.32,.06),(-1.324,-.149,.02),(-1.032,.096,.022)],42),.013,matte)
for i in range(3):
    tube('Gear | Coil',[(-1.172+.237*cos(j*T/56),-.051+.222*sin(j*T/56),.016+.021*i) for j in range(56)],.011,matte,True)
# Recessed texture of entry into the circular lounge
local((0,0,0))
for r,m in [(2.721,sill),(2.757,matte)]:
    tube('Edge | radial seam',[(3.82+r*cos(a),-3.05+r*sin(a),.006) for a in [j*T/128 for j in range(128)]],.006,m,True)
# Lift deck
setgroup(8)
for j in range(88):
    a=T*j/88
    p,q=(2.79,2.97) if not j%11 else (2.79,3.045)
    tube('Lift | marker',[(-5.2+r*cos(a),.44+r*sin(a),.008) for r in (p,q)],.007 if j%11 else .013,sill if j%11 else red)
for r in (2.769,3.083):
    tube('Lift | inlay',[(-5.2+r*cos(a),.44+r*sin(a),.005) for a in [T*j/128 for j in range(128)]],.007,sill,True)
lettering('L I F T    /    0 7',(-5.11,-2.928,.008),.129,whiteink,True,.008,'CENTER')
# Single discreet charging column
local((-3.10,2.72,0),-.29)
box('Lift control',(0,0,.684),(.467,.3,1.37),nero,.068)
box('Diagnostics',(0,-.165,1.064),(.37,.044,.417),matte,.022)
lettering('87%',(-.143,-.19,1.066),.116,turq)
for i in range(11):box('Lift indicator',(-.14+.028*i,-.189,.961),(.016,.013,.049),turq if i<9 else sill,.003)
tube('Lift LED',[(-.191,-.135,.15),(-.191,-.135,.753)],.012,neon)
tube('Coiled cable',bez([(-.17,.0,1.12),(-.93,.1,1.435),(-.53,.135,.118),(-.291,.108,.209),(-.196,0,.63)]),.031,matte)
# Right-hand end cap of window. Perforated instrument column.
setgroup(1)
box('Lift | structural blade',(-.593,6.417,3.24),(2.268,.31,6.415),nero,.075)
for x in [-1.634,-1.43,.161,.415]:
    box('Rib',(x,6.22,3.23),(.065,.059,6.21),steel,.01)
for z in [1.44,4.79]:
    for x in [-1.487,.286]:
        tube('Tram beacon',[(x,6.18,z-.766),(x,6.18,z+.666)],.013,red)
for j in range(8):
    box('Vent',(-.591,6.206,5.816+.068*j),(1.268,.087,.027),sill,.006)
lettering('07',(-.612,6.224,4.856),.863,white,align='CENTER')
lettering('S E C T O R',(-.611,6.224,4.638),.117,red,align='CENTER')
# A few amber dashes, soft fill on the photo kit
lamp('Kit softbox',(-1.28,-6.19,2.465),(-.95,-5,.25),41,'ffe6cf',1.36,.286).visible_glossy=False
lamp('Wall rim',(6.7,1.936,2.10),(7.97,3.833,1.33),18,'19f5da',.108,1.14).visible_glossy=False
# Bedding goes over the existing 2.17 m mattress. Preserve bed and wardrobe footprint.
setgroup(7)
silk=getm('Silver silk');claret=getm('Bordeaux silk')
for ob in S.objects:
    if ob.name.startswith(('Duvet','Fold','Pillow')) or (ob.name.split('.')[0] in ('Disc','Post','Shade','Glow') and ob.location.x>8.14 and ob.location.z>3.6):hide(ob)
for i,x in enumerate([6.20,7.26]):
    p=box('Sleep | back pillow',(x,5.775,4.195),(.986,.45,.672),silk,.199)
    p.rotation_euler.x=-.307
    p.rotation_euler.y=.12-.204*i
    p=box('Sleep | pillow',(x+(.133 if i==0 else -.084),5.43,4.102),(.86,.486,.521),claret,.217)
    p.rotation_euler.x=-.38;p.rotation_euler.y=(-.18,.33)[i]
def cloth(n,mat,knots,x0,x1,width,shift,amp,rows=98,cols=112):
    grid=[]
    for j in range(rows):
        v=j/(rows-1)
        q=v*(len(knots)-1);k=min(int(q),len(knots)-2);q-=k
        y,z=[knots[k][i]*(1-q)+knots[k+1][i]*q for i in [0,1]]
        line=[]
        for i in range(cols):
            u=i/(cols-1)
            x=x0+(x1-x0)*u+shift*sin(.75+v*3.3)
            spill=max(0,abs(x-6.78)-1.087)
            fold=.62*sin(28*u+3*sin(2.3*v)+2.8*v)+.36*sin(53*u-6*v+2*sin(7*v))+.22*sin(97*u+10*v)+.34*sin(8*u+14*v)
            warp=u+.056*sin(8*u+v*3.57)+.014*cos(3*u-5*v)
            peak=.49*sin(18*warp-3*v)+.24*cos(47*warp-2*v)+.164*cos(84*warp+11*v)
            wave=.18*sin(23*v+2.4*sin(7*u)+.42)+.31*cos(11*u+6*v)
            offset=amp*(peak+wave+.13*fold)
            drop=width*(spill**1.24)
            line.append((x, y+.115*sin(6*u+.35)*v**6+offset*(.26-.98*cos(2.6*v)),z+offset-.61*drop+(.088*sin(6.81*u-.655)-.112*cos(2.56*u+.55)-.102*math.exp(-((u-.869)/.11)**2))*(1-v)**4))
        grid.append(line)
    o=skin(n,grid,mat)
    sub=o.modifiers.new('Drape','SUBSURF');sub.levels=1;sub.render_levels=1
    so=o.modifiers.new('Fabric','SOLIDIFY');so.thickness=.028;so.offset=0
cloth('Silk duvet | gathered',silk,[(3.686,3.493),(3.622,3.832),(3.722,3.993),(4.27,4.056),(4.75,4.101),(5.09,4.079),(5.227,4.173),(5.33,4.044)],5.477,8.007,2.15,.044,.065)
cloth('Wine runner',claret,[(3.472,3.468),(3.49,3.735),(3.562,3.957),(3.709,4.079),(4.087,4.176),(4.28,4.205)],5.477,6.344,1.22,.084,.041,56,62)
for x in (5.414,8.149):
    if x>6:hide(O['Bedside'])
    disc('Bedside | console',(x,5.82,3.567),.248,.634,nero)
    ring('Bedside | reveal',(x,5.82,3.854),.247,.006,cerise)
    disc('Reading | plinth',(x,5.785,3.918),.131,.052,chrome)
    disc('Reading | stem',(x,5.785,4.19),.014,.547,steel)
    ball('Reading | opal',(x,5.785,4.464),(.179,.179,.079),cove)
    ball('Reading | cap',(x,5.785,4.54),(.194,.194,.115),chrome)
# Sequential fashion images on a narrow backlit strip in the bedroom
for i in range(3):
    x=6.156+.62*i
    box('Dye-transfer',(x,6.55,5.307),(.566,.069,.802),sill,.026)
    posterquad('Campaign | print',(x,6.51,5.307),.516,.748,photoAreas[[3,0,1][i]],printmat)
for i,(x,m) in enumerate([(1.283,nero),(1.452,silk),(2.134,ruby),(2.976,claret)]):
    y=6.11
    tube('Rack hook',[(x,y,5.606),(x,y,5.463),(x-.105,y,5.33),(x+.105,y,5.33),(x,y,5.463)],.011,steel)
    rows=[]
    for h,w in [(4.16+i*.083,.121),(4.553,.094),(4.901,.099),(5.177,.152),(5.344,.101),(5.39,.059)]:
        rows.append([(w*cos(t)+.017*sin(6*t),.187*sin(t),h) for t in seq(0,T,32)])
    loft('Off-duty layers',rows,m,(x,y,0),smooth=True)
# Heels, two boxes and a jewelry rail
for j in range(2):box('Shoe box',(2.16,5.899,3.506+j*.166),(.328,.444,.16),[paperblack,paper][j],.011)
for i in range(3):
    box('Shopping box',(1.605+.024*i,5.223,3.36+.211*i),(.498,.445,.21),[paperblack,cerise,matte][i],.017,-.105+.097*i)
    box('Label',(1.6,4.994,3.365+.211*i),(.187,.021,.067),paper,.002)
for x in [2.056,2.25]:
    ball('Heel | toe',(x,5.014,3.302),(.072,.123,.051),shadeblack)
    tube('Heel | back',[(x,5.025,3.297),(x,5.204,3.451),(x,5.198,3.26)],.018,chrome)
    tube('Heel | ankle',[(x+.068*cos(a),5.195+.04*sin(a),3.451) for a in seq(0,T,24)],.011,shadeblack,True)
for i in range(5):
    x=3.725+i*.062
    tube('Brush',[(3.87,5.79,4.263),(x,5.795,4.525+.045*cos(2*i))],.009,chrome)
    ball('Brush tip',(x,5.795,4.545+.045*cos(2*i)),(.034,.033,.045),claret)
disc('Holder',(3.87,5.79,4.247),.077,.176,steel)
tube('Vanity | trim',[(3.39,5.682,4.042),(5.13,5.682,4.042)],.01,cove)
lamp('Bed textile light',(6.525,3.128,5.305),(6.75,4.295,3.89),41,'f2daff',1.95,.12).visible_glossy=False
lamp('Wardrobe spot',(2.32,4.31,5.388),(2.05,5.72,4.2),36,'ffbac6',.47,.46).visible_glossy=False

# Sculpt sewn velvet cushions, compressed at seams with slight puckering 
setgroup(5)
fleece=mat('Oxblood velvet','62051b',.54,0,0,0,.36)
bump(fleece,371,.26,.001)
sable=mat('Aubergine','270d20',.55,.04,0,0,.24)
ivory=getm('Throw cover')
welt=mat('Wine mohair piping','a23740',.5,.18)
for idx,a in enumerate([44,61,126,157,313]):
    ob=O['Cushion'+('.%03d'%idx if idx else '')]
    hide(ob)
    fr=ob.matrix_basis.copy()
    fr.translation.z-=.027 if idx!=3 else .049
    matp=[fleece,ivory,sable,fleece,claret][idx]
    frame=fr
    k=39
    def puff(u,v,f):
        U=1-u*u; V=1-v*v
        cr=.031*(1+sin(10*u+idx)+.31*cos(23*u))*(1-V)**3+.015*(1+cos(18*v))*(1-U)**3
        x=u*(.286-.044*V+.01*sin(7*v+idx))
        z=v*(.274-.026*U+.011*sin(6*u+idx))+.01*sin(u*4+v*4)
        return (x,.014*sin(3*u+2*v)+.014*v*v+f*(.005+max(.022,.146-cr)*max(0,U*V)**.493),z)
    for f in [-1,1]:
        cols=seq(-1,1,k-1)+[1]
        skin('Silhouette | velvet cushion',[[puff(u,v,f) for u in cols] for v in cols],matp)
    edge=[]
    for j in range(4):
        for b in seq(-1,1,56):
            u,v=[(b,-1),(1,b),(-b,1),(-1,-b)][j]
            edge.append(puff(u,v,0))
    tube('Stitched welt',edge,.0068,welt if idx!=1 else silk,True)
setgroup(7)
# textured plum bedside rug with inset loop
rug=mat('Brushed plum pile','29091c',.714,0,0,0,.48)
shade(rug,[(.17,'260b1e'),(.69,'60162e'),(.87,'420c26')],78,4)
bump(rug,225,.34,.006)
runner=disc('Wake | rug',(6.55,3.98,3.266),1.42,.025,rug,.009,120)
runner.scale=(1.328,1.036,1)
for r in [1.316,1.35]:
    tube('Inlaid thread',[(6.55+1.328*r*cos(t),3.98+1.036*r*sin(t),3.279) for t in seq(0,2*pi,120)],.004,welt,True)
tube('Dressing light',[(3.39,5.764,3.997),(5.11,5.764,3.997)],.011,red)
for i in range(7):
    tube('Console | light',[(3.47+.021*i,5.668,4.045),(3.47+.021*i,5.668,4.086)],.005,turq if i<4 else red)
lamp('Rim | dressing',(4.48,3.012,4.45),(3.59,5.44,4.2),19,'19c9c0',.175,.817).visible_glossy=False
lamp('Rim | upper',(8.404,4.265,4.779),(6.92,4.794,4.061),28,'ff0a2e',.098,1.764).visible_glossy=False
lamp('Rim | negative',(7.119,1.447,2.133),(5.377,-.633,.061),31,'1dd9d3',.279,1.492).visible_glossy=False

# A mirror that doubles as a dimmable lighting control.
setgroup(7)
frost=mat('Edge etched glass','99e1e3',.31,.27,0,1.31)
moon=mat('Cosmetic red','cb1744',.27,.32,.52)
lettering('02:17',(3.815,6.419,5.024),.118,white)
lettering('N I G H T',(3.819,6.419,4.958),.035,frost)
for r,k in [(.121,1),(.089,.61)]:
    tube('Mirror | dimmer',[(4.605+r*cos(t),6.419,4.89+r*sin(t)) for t in seq(.18,2*pi*k,72)],.004,white if r<.10 else frost)
for j in range(17):
    a=j*.325
    tube('Mirror | ticks',[(4.605+r*cos(a),6.418,4.89+r*sin(a)) for r in (.144,.157)],.0035,red if j<8 else frost)
for j in range(6):
    x=3.903+.171*j
    tube('Preset',[(x-.052,6.419,4.692),(x+.052,6.419,4.692)],.006,[red,red,white,white,frost,frost][j])
box('Vanity | cherry tray',(4.402,5.913,4.16),(.549,.297,.027),moon,.013)
disc('Compact case',(4.51,5.896,4.191),.086,.039,sill)
disc('Compact lid',(4.51,5.896,4.214),.084,.01,chrome)
for x,y,ht,r,m in [(4.215,5.971,.149,.041,moon),(4.331,5.993,.108,.047,sable),(4.315,5.85,.058,.062,silk)]:
    disc('Cosmetics',(x,y,4.173+ht/2),r,ht,m,.007)
    disc('Vanity | cap',(x,y,4.178+ht),r,.018,chrome,.004)
    ring('Fine foil',(x,y,4.173+.32*ht),r,.0025,steel)
# Round the upper cushions and shade the piping independently from the undercloth.
for ob in list(S.objects):
    if ob.name.startswith(('Sleep | back pillow','Sleep | pillow')):
        ob.modifiers[0].segments=10
        for face in ob.data.polygons:face.use_smooth=True
        bevel=ob.modifiers[0]
        bevel.harden_normals=False
        for q in ob.modifiers:
            if q.type=='WEIGHTED_NORMAL':q.show_render=False;q.show_viewport=False
        mod=ob.modifiers.new('Soft touch','SUBSURF')
        mod.levels=1;mod.render_levels=2
# Resettle the chrome cushion in the centre seat.
setgroup(5)
oldstar=O['Star']
fresh=oldstar.copy()
fresh.name='Star | seated'
G.objects.link(fresh)
fresh.location.z-=.028
fresh.location.y+=.089
hide(oldstar)

def photo_cam(name,eye,target,lens):
    c=O.new('B03 | '+name,bpy.data.cameras.new(name))
    C['10 | Lighting and cameras'].objects.link(c)
    c.location=eye
    c.rotation_euler=(Vector(target)-c.location).to_track_quat('-Z','Y').to_euler()
    c.data.lens=lens
    c.data.display_size=.25
    return c
studio=photo_cam('ORBIT Studio',(1.76,-5.98,1.44),(4.57,2.09,.219),29)
bed_cam=photo_cam('Upstairs',(3.77,1.09,5.24),(4.76,5.2,4.25),17.7)
shift_cam=photo_cam('Night shift',(2.84,-5.12,1.035),(4.27,1.5,.35),23)
front=detailview()
front.data.display_size=.23

bpy.context.view_layer.update()
for sc in bpy.data.scenes:
    sc.use_fake_user=True
    sc.render.filepath='//B03-'+sc.name[:2]+'.png'
    sc.render.resolution_percentage=100
    sc.cycles.samples=56
    sc.cycles.adaptive_threshold=.020
print('Source',bpy.data.filepath,'Entry',S.camera.name,flush=True)
assert S.camera.name=='CAM 01 | Entrance'
