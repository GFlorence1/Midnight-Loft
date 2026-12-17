"""Florence呀 · 午夜场 · Loft 灰模
Blender 5.3.1 / Python / coordinates in metres
从入口、俯视、轴测和一层四个视角观察同一组模型。
只在全新的 Blender 后台进程中运行。启动方式见 README.md。
"""
import bpy, bmesh, math, random, sys, json
from math import sin, cos, pi, sqrt, radians as rad, atan2
from mathutils import Vector, Matrix
from pathlib import Path
# Start in an empty background process. Existing Blender documents are excluded.
if not bpy.app.background or bpy.data.filepath or '--factory-startup' not in sys.argv:
    raise RuntimeError('Use Blender in background with --factory-startup. Please see README.md.')
out = BUILD_DIR
if out.exists():
    raise FileExistsError('Keep or rename the existing Loft-output folder before another run.')
out.mkdir(exist_ok=False,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
S.name='02.17 | B - Orbit loft'
S.unit_settings.system='METRIC'
T=2*pi
black=(.02,.02,.02)
def mat(name,v,metal=0,rough=.55,lum=0):
    rgb=(v,)*3 if isinstance(v,(float,int)) else v
    m=bpy.data.materials.new(name)
    if not m.node_tree: m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    m.diffuse_color=(*rgb,1)
    p.inputs['Base Color'].default_value=(*rgb,1)
    p.inputs['Roughness'].default_value=rough
    p.inputs['Metallic'].default_value=metal
    if lum:
        p.inputs['Emission Color'].default_value=(*rgb,1)
        p.inputs['Emission Strength'].default_value=lum
    return m
iv=mat('01 | Chalk',.60)
putty=mat('02 | Putty',.43)
slate=mat('03 | Slate',.14)
dark=mat('04 | Graphite',.049)
metal=mat('05 | Satin pewter',.38,.72,.22)
silver=mat('06 | Silver coupe',.59,.58,.235)
felt=mat('07 | Velvet placeholder',.113,0,.84)
rubber=mat('08 | Tyre',.025)
glow=mat('09 | Cove',(1,.86,.69),0,.3,3.5)
cool=mat('10 | Display',(.68,.84,1),0,.25,2.2)
floor=mat('11 | Ground',.202,.12,.42)
sky=mat('12 | Horizon',(.19,.23,.29),0,.75,.37)
glass=mat('13 | Clear balustrade',.5)
nt=glass.node_tree
trans=nt.nodes.new('ShaderNodeBsdfTransparent')
trans.inputs[0].default_value=(.958,.975,.994,1)
mix=nt.nodes.new('ShaderNodeMixShader')
mix.inputs[0].default_value=.053
nt.links.new(trans.outputs[0],mix.inputs[1])
nt.links.new(nt.nodes.get('Principled BSDF').outputs[0],mix.inputs[2])
nt.links.new(mix.outputs[0],nt.nodes.get('Material Output').inputs[0])
def group(name):
    global G,frame
    frame=Matrix.Identity(4)
    G=bpy.data.collections.new(name)
    S.collection.children.link(G)
def link(o,p=(0,0,0)):
    G.objects.link(o)
    o.matrix_world=frame @ Matrix.Translation(p)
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
def light(n,p,to,power,size,color=(1,.94,.88),height=None):
    L=bpy.data.lights.new(n,'AREA');L.energy=power;L.color=color
    L.shape='DISK' if height is None else 'RECTANGLE'
    L.size=size
    if height:L.size_y=height
    o=link(bpy.data.objects.new(n,L),p)
    o.rotation_euler=(Vector(to)-Vector(p)).to_track_quat('-Z','Y').to_euler()
    return o
# 沿圆形客厅外缘挖空地板，让台阶和沙发真正低于地面。
group('01 | Ground and window')
pit=(3.82,-3.05);R=2.65;car=(-5.20,.44);pad=2.68
angles=sorted([atan2(y-pit[1],x-pit[0])%T for x in (-8.65,8.6) for y in (-7.3,6.6)]+[T*i/440 for i in range(440)])
rows=[]
for a in angles:
    dx=cos(a);dy=sin(a)
    l=min(((8.6 if dx>0 else -8.65)-pit[0])/dx if abs(dx)>1e-6 else 100,((6.6 if dy>0 else -7.3)-pit[1])/dy if abs(dy)>1e-6 else 100)
    # intersect the ray with the round portion of the west glass wall
    px,py=cir(pit,l,a)
    if px<-4.15 and py>2.10:
        vx=pit[0]+4.15;vy=pit[1]-2.1;dot=vx*dx+vy*dy
        l=-dot+sqrt(max(0,dot*dot-vx*vx-vy*vy+4.5**2))
    rows.append([(*cir(pit,r,a),z) for r,z in ((R,-.57),(l,-.57),(l,0),(R,0))])
loft('Floor | open well',rows,floor,loop=True)
H=6.55;Z=3.25
box('East partition',(8.71,-.35,H/2),(.22,14,H),putty)
box('Studio backing',(4.56,6.71,H/2),(8.09,.22,H),putty)
for x in [1.05,2.75,4.45,6.15,7.85]:
    box('Wall seam',(x,6.574,1.51),(.012,.027,2.99),slate,.003)
# Swept glazing, open to the view. The left quarter-round corner joins straight sections.
def win(x,y):
    box('Fin',(x,y,H/2),(.082,.082,H),metal,.014)
for y in [-7.2,-4.1,-1.0,2.1]:win(-8.65,y)
for x in [-4.15,-1.75,.56]:win(x,6.6)
for i in range(1,4):win(*cir((-4.15,2.1),4.5,pi-i*pi/8))
for z,h in [(.1,.2),(6.32,.46)]:
    box('Window sill',(-8.64,-2.55,z),(.22,9.3,h),metal)
    box('Window sill',(-1.795,6.59,z),(4.71,.22,h),metal)
    band('Corner sill',(-4.15,2.1),4.39,4.61,pi/2,pi,z-h/2,z+h/2,metal)
# A controlled view cut hides only ceiling and light ring in plan renders.
group('02 | Ceiling + halo')
box('Ceiling',(0,-.35,H+.11),(17.4,14.1,.22),iv,.03)
ring('Over lounge | canopy',(*pit,4.90),2.39,.078,metal)
ring('Over lounge | light',(*pit,4.837),2.39,.034,glow)
for i in range(4):
    x,y=cir(pit,2.39,i*pi/2+.35)
    tube('Pendant wire',[(x,y,4.92),(x,y,H)],.01,dark)
# 弧梯转过 50 度后，沿切向接入二层。
group('03 | Spiral stair')
run=.30;a0=rad(50);r0=1.86;r1=1.65;sw=.64
e=(.25-r0+r0*cos(a0),-.65+r0*sin(a0))
c=(e[0]+r1*cos(a0),e[1]+r1*sin(a0))
length=run+r0*a0+r1*(pi/2+a0)
N=19
def stair(s,off):
    if s<=run:return (.25+off,-.95+s)
    s-=run
    if s<r0*a0:return cir((.25-r0,-.65),r0+off,s/r0)
    return cir(c,r1-off,pi+a0-(s-r0*a0)/r1)
sx,sy=stair(length,0)
for j in range(N):
    z=(j+1)*Z/N
    pts=[stair(length*(j+k/5)/N,o) for o,steps in ((-sw,range(6)),(sw,range(5,-1,-1))) for k in steps]
    poly('Riser %02d'%(j+1),pts,z-.24,z,iv,.012)
    tube('Tread inlay',[(*stair(length*j/N,t),z-.03) for t in [-.60,.60]],.007,glow)
for sign in (-1,1):
    rows=[];edge=[]
    for i in range(121):
        u=i/120
        z=u*Z
        rows.append([(*stair(u*length,sign*o),max(-.05,z+dz)) for o,dz in ((sw,-.27),(sw+.08,-.27),(sw+.08,.95),(sw,.95))])
        edge.append((*stair(u*length,sign*(sw+.04)),z+.95))
    loft('Helical flank',rows,iv,be=.024)
    tube('Rail',edge,.028,metal)
group('04 | Upper gallery')
y0=2.05
edge=[cir((sx+.67,y0+.67),.67,pi+pi/2*i/28) for i in range(29)]
poly('Mezzanine | 300 mm',edge+[(8.60,y0),(8.60,6.6),(sx,6.6)],Z-.3,Z,iv,.038)
for path in [[(sx,sy-sw)]+edge+[(8.59,y0)],[(sx,sy+sw),(sx,6.6)]]:
    tube('Handrail',[(x,y,Z+.96) for x,y in path],.023,metal)
    tube('Foot channel',[(x,y,Z+.035) for x,y in path],.034,metal)
    mesh('Guard',[(x,y,z) for x,y in path for z in (Z+.04,Z+.96)],[(i,i+1,i+3,i+2) for i in range(0,len(path)*2-2,2)],glass)
for x in [2.18,3.85,5.52,7.19,8.52]:
    disc('Pin',(x,y0,Z+.48),.012,.96,metal,.002,12)
disc('Column',(sx+.68,5.87,1.475),.28,2.95,metal)
group('05 | Conversation pit')
disc('Recessed floor',(*pit,-.50),R+.005,.10,putty,.007,144)
disc('Rug',(*pit,-.442),1.82,.02,iv,.007,128)
ring('Sill',(*pit,-.005),R,.021,metal)
ring('Sill wash',(*pit,-.368),R-.02,.014,glow)
A=rad(249);B=rad(205)+T
for i in range(3):
    band('Access %d'%(i+1),pit,1.84+i*.27,R,A+rad(-43),A-rad(1),-.448,-.302+i*.15,iv,.012,18)
for i in range(12):
    a=A+(B-A)*i/12+.005;b=A+(B-A)*(i+1)/12-.005
    band('Seat pad %02d'%i,pit,1.77,2.52,a,b,-.435,.022,felt,.067,16)
    band('Back rest %02d'%i,pit,2.29,2.624,a,b,-.28,.45,felt,.09,16)
for a in [44,61,126,157,313]:
    q=box('Cushion',(*cir(pit,2.093,rad(a)),.285),(.51,.21,.54),iv if a!=126 else slate,.102,rad(a)-pi/2)
    q.rotation_euler.x=-.27 if a!=61 else -.34
    q.rotation_euler.y=sin(a)*.24
def star(p,a):
    rows=[]
    for y,r in ((.124,.035),(.076,.70),(0,1),(-.076,.70),(-.124,.035)):
        rows.append([(r*(.344 if i%2==0 else .165)*cos(i*pi/5+.15),y,r*(.344 if i%2==0 else .165)*sin(i*pi/5+.15)) for i in range(10)])
    o=loft('Star',rows,silver,p,smooth=True);o.rotation_euler.z=a-pi/2
    o.rotation_euler.x=-.25
star((*cir(pit,2,rad(90)),.32),rad(90))
# Asymmetric pebble table
rows=[]
for r,z in [(.40,-.429),(.41,-.40),(.30,-.34),(.29,-.21),(.40,-.15),(.96,-.088),(1,-.04),(.96,0),(.88,.012)]:
    rows.append([(.91*r*(1+.125*cos(3*t+.1))*cos(t),.66*r*(1+.125*cos(3*t+.1))*sin(t),z) for t in [T*i/72 for i in range(72)]])
loft('Mercury table',rows,metal,(*pit,0),smooth=True)
box('Magazine',(4.03,-2.98,.027),(.42,.28,.024),iv,.007,-.27)
disc('Iced coffee',(3.47,-3.09,.107),.062,.19,slate)
tube('Straw',[(3.49,-3.09,.2),(3.45,-3.10,.29)],.005,iv)
group('06 | Edit suite')
box('Frame',(5.28,6.43,1.48),(5.85,.19,2.93),slate,.09)
for i in range(14):box('Fluting',(2.68+i*.4,6.315,1.51),(.018,.032,2.74),putty,.005)
box('Desktop',(5.48,5.58,.756),(4.94,1.03,.095),putty,.042)
for x in (3.43,7.52):
    box('Edit pedestal',(x,5.64,.356),(.79,.91,.71),slate,.061)
    for z in [.25,.48]:box('Reveal',(x,5.177,z),(.66,.012,.011),metal,.001)
for i in (-1,0,1):
    x=5.48+i*1.02;y=5.73-.132*abs(i);a=-.25*i
    box('Monitor body',(x,y,1.31),(1.019,.065,.64),dark,.031,a)
    box('Monitor glass',(x+.036*sin(a),y-.036*cos(a),1.31),(.976,.01,.59),dark,.004,a)
    for k in range(5):
        box('Preview tile',(x+.044*sin(a)+(k-2)*.167*cos(a),y-.044*cos(a)+(k-2)*.167*sin(a),1.415),(.15,.01,.165),slate if (k+i)%2 else putty,.003,a)
    for j in range(4):
        w=.65-abs(i-.53*j)*.09
        box('Timeline',(x+.046*sin(a),y-.046*cos(a),1.12+j*.033),(w,.009,.011),cool if j==2 else putty,.002,a)
    box('VESA bracket',(x,y+.068,1.23),(.128,.119,.117),metal,.009)
    box('Monitor arm',(x,y+.10,1.05),(.082,.09,.51),metal)
box('Keyboard',(5.46,5.234,.826),(.58,.20,.036),slate)
disc('Chair post',(5.38,4.41,.24),.045,.41,metal)
for i in range(5):
    a=T*i/5
    tube('Wheel leg',[(5.38,4.41,.19),(*cir((5.38,4.41),.33,a),.066)],.021,metal)
    ball('Caster',(*cir((5.38,4.41),.33,a),.044),(.05,.05,.05),dark)
box('Seat',(5.38,4.42,.47),(.70,.63,.14),felt,.067)
back=box('Seat back',(5.38,4.103,.85),(.655,.146,.86),slate,.068);back.rotation_euler.x=.16
for x in (5.025,5.735):
    tube('Chair arms',[(x,4.17,.49),(x,4.21,.71),(x,4.55,.71),(x,4.55,.46)],.021,metal)
def lamp(x,y,z):
    disc('Disc',(x,y,z+.017),.117,.034,metal)
    disc('Post',(x,y,z+.21),.017,.42,metal)
    ball('Glow',(x,y,z+.397),(.17,.17,.05),glow)
    ball('Shade',(x,y,z+.456),(.194,.194,.09),metal)
lamp(3.49,5.38,.80)
group('07 | Dressing + sleep')
box('Wardrobe back',(2.15,6.46,Z+1.38),(2.16,.21,2.76),slate,.044)
for x in (1.11,3.19):box('Closet panel',(x,6.067,Z+1.38),(.08,.916,2.76),iv,.018)
for h in (.11,2.69):box('Closet shelf',(2.15,6.06,Z+h),(2.10,.93,.11),iv)
tube('Clothes rail',[(1.12,6.00,Z+2.35),(3.18,6.00,Z+2.35)],.021,metal)
tube('Alcove lamp',[(1.25,5.665,Z+2.61),(3.04,5.665,Z+2.61)],.014,glow)
for x in [1.73,2.61]:
    tube('Hanger',[(x,6,Z+2.36),(x,6,Z+2.23),(x-.318,6,Z+2.09),(x+.318,6,Z+2.09),(x,6,Z+2.23)],.012,metal)
for u in [-.15,.15]:tube('Strap',[(1.73+u,6.0,Z+2.167),(1.73+u,5.91,Z+1.884)],.016,slate)
loft('Draped dress',[[(w*cos(a)*(1+.06*sin(8*a)),.133*sin(a)+.026*cos(8*a),h) for a in [i*T/48 for i in range(48)]] for h,w in ((.2,.39),(.83,.28),(1.34,.24),(1.59,.188),(1.87,.246),(1.90,.22))],slate,(1.73,6.0,Z),smooth=True)
box('Jacket',(2.61,6.0,Z+1.761),(.53,.25,.67),dark,.108)
for s in [-1,1]:
    j=box('Sleeve',(2.61+s*.30,6,Z+1.768),(.16,.2,.67),dark,.07);j.rotation_euler.y=-s*.196
    tube('Lapel',[(2.61+s*.12,5.853,Z+2.06),(2.61,5.85,Z+1.80),(2.61,5.85,Z+1.48)],.012,metal)
box('Handbag',(2.64,6,Z+.345),(.39,.23,.36),metal,.052)
tube('Handle',[(2.64+.145*cos(t*pi/20),6,Z+.485+.18*sin(t*pi/20)) for t in range(21)],.019,metal)
box('Vanity',(4.26,6.05,Z+.828),(1.83,.75,.136),metal,.064)
for x in [3.55,4.97]:disc('Console foot',(x,6.08,Z+.38),.043,.76,metal)
disc('Vanity ottoman',(4.19,5.157,Z+.24),.34,.48,felt,.065)
disc('Vanity plinth',(4.19,5.157,Z+.038),.32,.07,metal)
outline=[]
for i in range(112):
    t=i*T/112
    outline.append((4.26+.752*cos(t)*(1+.11*sin(3*t)),6.431,Z+1.674+.604*sin(t)*(1+.135*cos(3*t+.3))))
mesh('Vanity silver',outline,[list(range(112))],metal)
tube('Vanity outline',outline,.031,glow,True)
for i in range(7):
    h=.092+.032*(i%4)
    x=3.62+.098*i+(i//4)*.7
    disc('Perfume',(x,5.93,Z+.899+h/2),.039,h,iv if i%2 else slate,.009,16)
    disc('Lid',(x,5.93,Z+.91+h),.021,.024,metal,.004,12)
box('Bed plinth',(6.78,4.985,Z+.193),(2.28,2.49,.37),slate,.145)
box('Mattress',(6.78,4.947,Z+.491),(2.177,2.401,.316),iv,.148)
for j in range(4):box('Padded headboard',(6.78,6.29,Z+.38+j*.314),(2.52,.45,.37),felt,.171)
for x in [6.14,7.39]:
    pillow=box('Pillow',(x,5.776,Z+.835),(.983,.66,.32),iv,.157)
    pillow.rotation_euler.x=.26
box('Duvet',(6.78,4.587,Z+.717),(2.266,1.70,.211),putty,.104)
box('Fold',(6.78,5.31,Z+.808),(2.25,.32,.155),iv,.075)
disc('Bedside',(8.18,5.74,Z+.29),.296,.58,slate,.04)
lamp(8.18,5.74,Z+.58)
group('08 | Silver GT and lift')
disc('Flush turntable',(*car,.008),pad,.016,slate,.004,128)
ring('Track',(*car,.019),pad-.03,.017,metal)
ring('Apron light',(*car,.018),pad-.10,.009,glow)
frame=Matrix.Translation((*car,.017))@Matrix.Rotation(rad(-117),4,'Z')
origin=link(bpy.data.objects.new('GT | move car',None))
origin.empty_display_type='CIRCLE';origin.empty_display_size=.7
# 按车身截面生成占位跑车。X 轴正向从车尾指向车头。
sections=[(-2.27,.78,.73),(-2.15,.94,.78),(-1.86,.99,.792),(-1.47,1.005,.79),(-1.19,.99,.746),(-.74,.938,.683),(-.34,.934,.644),(.22,.937,.627),(.68,.96,.63),(1.04,.984,.641),(1.40,1.003,.636),(1.70,.99,.578),(2.0,.94,.485),(2.2,.899,.43),(2.315,.77,.371),(2.327,.704,.353)]
rows=[]
for x,w,z in sections:
    a=min(abs(x+1.43),abs(x-1.423))
    arch=sqrt(max(0,.406**2-a*a))+.361 if a<.406 else .137
    f=max(arch+.052,z+.015)
    # shoulders above the wheel openings
    half=[(0,z),(.55*w,z+.02),(.78*w,(z+f)/2+.04),(.94*w,f+.018),(w,f-.039),(.986*w,max(arch,.13)),(.804*w,max(arch-.06,.131)),(.735*w,.122)]
    rows.append([(x,y,h) for y,h in half]+[(x,-y,h) for y,h in reversed(half[1:])])
body=loft('GT | sculpted shell',rows,silver,smooth=True)
sub=body.modifiers.new('Smooth shell','SUBSURF');sub.levels=2;sub.render_levels=2
can=[(-1.75,.54,.81),(-1.45,.658,.89),(-1.095,.692,1.052),(-.87,.689,1.166),(-.50,.683,1.205),(-.14,.693,1.20),(.16,.727,1.147),(.72,.801,.825),(1.08,.80,.666)]
rows=[]
for x,w,h in can:
    z0=max(.58,.67-.044*x)
    half=[(0,h),(.53*w,h-.009),(.76*w,h-.048),(.896*w,.55*h+.45*z0),(.99*w,z0+.02),(w,z0-.055)]
    rows.append([(x,y,z) for y,z in half]+[(x,-y,z) for y,z in reversed(half[1:])])
tint=mat('14 | Window proxy',.027,.43,.16)
roof=loft('GT | panoramic canopy',rows,tint,smooth=True)
sub=roof.modifiers.new('Canopy','SUBSURF');sub.levels=2;sub.render_levels=2
for s in [-1,1]:
    tube('GT | window trim',[(x,s*w*.78,h-.045) for x,w,h in can],.026,silver)
    tube('GT | A pillar',[(x,s*w*.76,h-.033) for x,w,h in can[4:]],.029,silver)
    tube('GT | shoulder line',[(-.93,s*.925,.672),(-.48,s*.95,.666),(.40,s*.942,.612),(.91,s*.916,.543)],.013,metal)
    tube('GT | rocker',[(-1,s*.954,.154),(.26,s*.98,.134),(.99,s*.966,.18)],.043,dark)
    tube('GT | blade',[(-.96,s*.982,.49),(-.67,s*.977,.28),(.64,s*.978,.145)],.027,silver)
    tube('GT | stalk',[(.56,s*.779,.751),(.42,s*1.015,.8)],.026,metal)
    ball('GT | mirror',(.395,s*1.04,.819),(.126,.101,.058),silver)
    tube('GT | lamp',[(1.79,s*.913,.602),(2.05,s*.831,.496),(2.24,s*.424,.402)],.029,cool)
    tube('GT | tail',[(-2.182,s*.79,.68),(-2.271,s*.39,.647),(-2.272,0,.644)],.018,glow)
    loft('GT | intake',[[(xx,s*y,z) for y,z in [( .35,.163),(.78,.163),(.81,.327),(.49,.292)]] for xx in [2.17,2.303]],dark,be=.013)
    tube('GT | vent lip',[(2.337,s*.39,.174),(2.329,s*.645,.168),(2.309,s*.778,.314),(2.329,s*.575,.267),(2.337,s*.39,.174)],.028,dark)
    tube('GT | lamp blade',[(2.20,s*.858,.427),(2.31,s*.60,.386),(2.332,s*.378,.373)],.018,cool)
    tube('GT | hood ridge',[(2.221,s*.411,.43),(1.763,s*.495,.60),(1.109,s*.572,.671)],.009,metal)
    for x in [-1.43,1.423]:
        def wheel(n,yy,r,width,m,b=.009):
            w=disc(n,(x,s*yy,.36),r,width,m,b)
            w.rotation_euler.x=pi/2
        wheel('GT | tyre',.898,.36,.285,rubber,.045)
        wheel('GT | rim',1.04,.288,.024,metal)
        wheel('GT | inner',1.054,.259,.015,dark,.004)
        wheel('GT | hub',1.077,.065,.063,silver)
        for i in range(12):
            u=T*i/12
            tube('GT | spoke',[(x+.057*cos(u),s*1.095,.36+.057*sin(u)),(x+.253*cos(u+.136),s*1.065,.36+.253*sin(u+.136))],.013,silver)
        tube('GT | wheel arch',[(x+.389*cos(a),s*1.001,.36+.389*sin(a)) for a in [i*pi/42 for i in range(43)]],.025,silver)
box('GT | splitter',(2.209,0,.133),(.267,1.763,.051),dark,.024)
box('GT | front duct',(2.296,0,.224),(.11,.705,.145),dark,.033)
for child in list(G.objects):
    if child==origin or child.name in {'Track','Flush turntable','Apron light'}:continue
    child.parent=origin
    child.matrix_parent_inverse=frame.inverted()
group('09 | Skyline study')
rng=random.Random(217)
moon=mat('15 | Lunar clay',(.72,.81,.9),0,.72,.57)
ball('Planet | layout',(-19,29,2.95),(8.9,8.9,8.9),moon)
ringpts=[(-19+8.97*cos(a),29,2.95+8.97*sin(a)) for a in [i*T/128 for i in range(128)]]
tube('Atmosphere',ringpts,.065,cool,True)
for row in range(2):
    for i in range(33):
        a=1.41+1.97*i/32
        x,y=cir((-3,-.8),11+5*row+rng.random(),a)
        h=rng.uniform(.38,3.35)+row*.56
        w=.48+rng.random()*.6
        box('City mass',(x,y,h/2-2.5),(w,w,h+5),sky,.014)
        if i%3!=1:
            box('Crown',(x,y,h+.143),(w*.68,w*.68,.29),slate,.02)
            tube('Mast',[(x,y,h),(x,y,h+.625)],.019,metal)
        if i%2:
            box('Light line',(x,y-w/2-.014,h-1.1),(.027,.018,1.98),cool,0)
        else:
            for q in range(3):
                box('Ribbon',(x,y-w/2-.01,h-.13-q*.124),(w*.96,.012,.02),iv,0)
group('10 | Lighting and cameras')
# Handrails stay visible through drawn glass in a solid modelling viewport.
for part in S.objects:
    if part.name.startswith('Guard'):part.display_type='WIRE'
    if part.type=='MESH' and part.name.startswith(('Seat pad','Back rest','Riser','Mezzanine','Guard','Floor |','Helical flank','Wardrobe','City mass','Glass')):
        # Localize generated contour geometry to its own bounding box.
        midpoint=sum((Vector(co) for co in part.bound_box), Vector((0,0,0)))/8
        part.data.transform(Matrix.Translation(-midpoint))
        part.location+=midpoint

W=bpy.data.worlds.new('Dawn studio')
S.world=W
if not W.node_tree: W.use_nodes=True
u=W.node_tree.nodes.get('Background')
u.inputs[0].default_value=(.41,.52,.69,1);u.inputs[1].default_value=.55
light('Window softbox',(-7,3,5.8),(1,-2,0),1800,6,(.82,.9,1),3.8)
light('Front fill',(-1,-6.4,5.9),(0,1,1.1),820,6,(1,.94,.90),3.0)
light('Well wash',(3.6,-2.2,5.6),(*pit,0),580,3.3)
light('Gallery fill',(4.7,3.5,6.32),(4.7,5.1,Z),490,5.5,(1,.94,.87),1.5)
light('Edit lounge',(5.1,3.1,2.84),(5.2,5.5,.5),260,3.8,(1,.94,.87),1.15)
light('Car strip',(-4.5,-1.8,6.29),(*car,0),550,4.4,(.93,.965,1),1.5)
def cam(n,p,t,l=21,ortho=None):
    data=bpy.data.cameras.new(n);ob=link(bpy.data.objects.new(n,data),p)
    data.lens=l;data.clip_end=360
    ob.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler()
    if ortho:data.type='ORTHO';data.ortho_scale=ortho
    return ob
entry=cam('CAM 01 | Entrance',(1.14,-11.55,2.66),(.10,1.2,1.99),24.8)
plan=cam('CAM 02 | Plan',(0,-.35,28),(0,-.35,0),ortho=18.8)
axo=cam('CAM 03 | Cutaway',(-6,-24,18),(0,-.20,2.6),ortho=24.8)
S.camera=entry
S.render.engine='CYCLES'
S.cycles.samples=20
S.cycles.use_denoising=True
S.cycles.max_bounces=5
S.cycles.transparent_max_bounces=12
S.render.resolution_percentage=100
S.render.image_settings.file_format='PNG'
S.render.filepath='//B01-preview.png'
S.render.resolution_x=1600;S.render.resolution_y=900
S.view_settings.view_transform='AgX'
S.view_settings.look='AgX - Medium High Contrast'
S.view_settings.exposure=-.48
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        a=area.spaces.active
        a.region_3d.view_perspective='CAMERA'
        a.region_3d.view_camera_zoom=10
        a.overlay.show_overlays=False
        a.shading.color_type='MATERIAL'
        a.shading.show_cavity=True
        a.shading.cavity_type='BOTH'
        a.shading.show_object_outline=False
# 四个场景共用几何体。调整一处结构，其他视角也会更新。
def make_view(title,cam,x,y,skip):
    view=S.copy()
    view.use_fake_user=True
    view.name=title
    view.camera=cam
    view.render.resolution_x=x;view.render.resolution_y=y
    view.render.filepath='//'+title[:2]+'-layout.png'
    for lc in view.view_layers[0].layer_collection.children:
        if lc.name[:2] in skip:lc.exclude=True
    return view
S.name='01 | Entry'
S.use_fake_user=True
topview=make_view('02 | Plan',plan,1344,1080,{'02','09'})
cutview=make_view('03 | Axon',axo,1472,1176,{'02','09'})
ground=make_view('04 | Lower',plan,1344,1080,{'02','04','07','09'})
def dist_to_stair(point,radius):
    return min(math.dist(stair(length*i/4000,off),point)-radius for i in range(4001) for off in (-sw-.08,sw+.08))
data={'top_land_xyz':(sx,sy,Z),'stairs':N,'rise':Z/N,'center_run':length/N,'clear_stair_width':2*sw,
      'pad_to_stair':dist_to_stair(car,pad),'pit_to_stair':dist_to_stair(pit,R),'pad_to_pit':math.dist(car,pit)-pad-R,
      'bed_foot_clear':4.985-2.49/2-y0-.034,'pit_depth':.45,'pit_diameter':2*R}
assert data['pad_to_stair']>.75 and data['pit_to_stair']>.75
(out/'layout.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
print('LAYOUT',data,flush=True)
tidy_paths()
bpy.ops.wm.save_as_mainfile(filepath=str(out/'B01-Silver-Loft.blend'))

print('Saved', out/'B01-Silver-Loft.blend', 'objects', len(S.objects), flush=True)
