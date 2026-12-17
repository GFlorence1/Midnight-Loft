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
    m=bpy.data.materials.new('B04 / '+n)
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
    c=O.new('B04 | '+name,bpy.data.cameras.new(name))
    C['10 | Lighting and cameras'].objects.link(c)
    c.location=eye
    c.rotation_euler=(Vector(target)-c.location).to_track_quat('-Z','Y').to_euler()
    c.data.lens=lens
    c.data.display_size=.25
    return c

def group4(name,idx):
    global G,frame,parent
    setgroup(idx)
    k=C.new('B04 | '+name);G.children.link(k);G=k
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

# Aerial metro, all distances in scene units. Four rigid cars on one graded bend.
import bisect
# 沿线路程放置车厢，让每节车厢分别朝向弯道切线。
g=group4('Skyline / tracks',9)
def railpoint(x):
    return Vector((x,12.42-.20*(x+5)+.006*(x+9)**2,.752-.032*(x+13)))
nodes=[railpoint(-66+.04*i) for i in range(2510)]
metres=[0.]
for a,b in zip(nodes,nodes[1:]):metres.append(metres[-1]+(b-a).length)
def pt(u):
    i=max(1,min(len(nodes)-1,bisect.bisect(metres,u)))
    return nodes[i-1].lerp(nodes[i],(u-metres[i-1])/(metres[i]-metres[i-1]))
def trframe(u,length=.04):
    a=pt(u-length/2);b=pt(u+length/2);X=(b-a).normalized()
    Y=Vector((-X.y,X.x,0)).normalized();Z=X.cross(Y)
    matx=Matrix((X,Y,Z)).transposed().to_4x4();matx.translation=(a+b)*.5
    return matx
def mx(x):return metres[round((x+66)/.04)]
track=mat('Oxide / girder','162633',.34,.56,0,.32)
railPaint=mat('Rail / titanium','697783',.26,.67,0,.29)
electric=mat('Plasma filament','5cfff9',.24,.19,.1,3.9)
guide=mat('Verge','228481',.34,.25,0,1.3)
ember=mat('Brake / garnet','ff1536',.24,.1,.3,6.)
coach=mat('Express / ceramic','506878',.22,.66,.41,.22)
trainGlass=mat('Express / glass','082126',.19,.54,.54,.32)
blood=mat('Express / belt',TRAIN_STRIPE,.24,.36,.48,.41)
low=mat('Bogie enamel','070e15',.38,.24,0,.3)
fluo=[mat('Saloon '+str(i),h,.26,.17,.14,e) for i,(h,e) in enumerate([('94e5da',1.84),('f9cc87',2.03),('60989c',1.58),('eee3c0',2.95),('2a5760',1.25)])]
trackU=seq(mx(-59),mx(31),360)+[mx(31)]
frames=[trframe(u) for u in trackU]
def trackBeam(name,cross,ma,be=.01):
    return loft(name,[[f@Vector((0,y,z)) for y,z in cross] for f in frames],ma,be=be)
def trackline(n,y,z,r,ma):
    return tube(n,[f@Vector((0,y,z)) for f in frames],r,ma)
trackBeam('Skyway | box girder',[(-.73,.035),(.73,.035),(.73,-.105),(.41,-.202),(.35,-.323),(-.36,-.323),(-.49,-.214),(-.73,-.146)],track)
for d in [-1,1]:
    trackline('Rail',d*.442,.071,.033,railPaint)
    trackline('Spine',d*.741,.011,.026,railPaint)
    trackline('Downlight',d*.49,-.21,.011,guide)
    trackline('Conduit',d*.40,-.299,.023,sill)
    trackline('Bus',d*.721,-.112,.016,steel)
for j in range(19):
    u=mx(-42)+j*3.23
    frame=trframe(u)
    box('Span marker',(0,-.742,-.057),(.52,.031,.052),ember,.007)
    for i in range(4):box('Stud',(.375+.099*i,-.742,-.054),(.031,.047,.09),railPaint,.004)
    if j%3==2:
        box('Crosshead',(0,0,-.31),(1.1,1.16,.26),track,.06)
        box('Bearing',(0,-.59,-.311),(.61,.064,.037),guide,.011)
        frame.translation-=Vector((0,0,.33))
        frame=Matrix.Translation(frame.translation)@Matrix.Rotation(atan2(frame[1][0],frame[0][0]),4,'Z')
        box('Skyway | pier',(0,0,-4.11),(.455,.77,8.24),track,.056)
        for d in [-1,1]:
            tube('Cantilever',[(0,0,-1.17),(.6*d,0,-.06)],.13,railPaint)
            box('Service core',(d*.17,-.399,-3.57),(.036,.036,6.72),guide,.005)
frame=Matrix.Identity(4)
# Partial middle-distance rooftops with parallax, behind the viaduct
rr=random.Random(3341)
def wallwrap(name,verts,uvs):
    a=mesh(name,verts,[(0,1,2,3)],M['B03 / Photo | premiere'])
    layer=a.data.uv_layers.new()
    for poly in a.data.polygons:
        for lp in poly.loop_indices:
            layer.data[lp].uv=uvs[a.data.loops[lp].vertex_index]
    return a
for k,(x,y,w,dep,height) in enumerate([(-26.6,23.4,2.1,2.2,1.4),(-21.15,21.8,3.55,3.1,.15),(-12.8,19.85,2.4,2.36,.04),(-9.8,21.35,1.1,1.86,-.21),(-6.6,19.28,1.82,2.73,-.44)]):
    local((x,y,height),.13-.067*k)
    box('City | tower',(0,0,-5),(w,dep,10),track,.036)
    box('City | crown',(0,0,0),(w+.18,dep+.14,.14),low,.032)
    shadegrid=[guide,fluo[4],fluo[4],blood,railPaint,railPaint]
    u=[.65,.105,.56,.19,.355][k]
    wallwrap('Skyway | glazing',[(a*w,-dep/2-.009,z) for a,z in [(-.5,-5),(.5,-5),(.5,-.07),(-.5,-.07)]],[(u,.051),(u+.083,.051),(u+.083,.225),(u,.225)])
    wallwrap('Skyway | service glazing',[(w/2+.009,a*dep,z) for a,z in [(-.5,-5),(.5,-5),(.5,-.07),(-.5,-.07)]],[(u+.01,.061),(u+.103,.061),(u+.103,.236),(u+.01,.236)])
    for kx in range(6):box('Rain blade',(-.47*w+kx*w*.187,-dep*.5-.028,-2.25),(.019,.039,4.52),railPaint,.002)
    for j in range(12):
        box('City | louvre',(0,-dep/2,-.19-j*.358),(w+.08,.07,.061),sill,.009)
        for i in range(int(w/.24)):
            if rr.random()<.32:box('City | lights',(-w/2+.16+i*.24,-dep/2-.012,-.31-j*.358),(.126,.042,.053),rr.choice(shadegrid),.006)
    for i in [-1,1]:
        box('City | running light',(w*i*.463,-dep*.5-.037,-3),(.031,.031,5.96),red if k%2 else guide,.005)
    box('City | plant',(0,0,.27),(w*.64,dep*.61,.52),sill,.014)
    tube('City | antenna',[(w*.22,0,.5),(w*.22,0,1.47)],.016,steel)
    ball('City | aviation light',(w*.22,0,1.477),(.037,.037,.04),red)
frame=Matrix.Identity(4)
light4('Skyline | ambient',(-16,10,9),(-16,15,1),425,'93dbdf',18,5).visible_glossy=False
light4('Skyline | warm bezels',(-7,9,3),(-7,14,1),250,'ff193d',6,.45)
light4('Skyline | cool bezels',(-22,12,3),(-22,17,1),315,'39edff',9,.43)
trainG=group4('ORBIT 07 / four car express',9)
starts=mx(-30.4);ends=mx(26);carL=6.15
roots=[]
def cross(x,w,z,h):
    return [(x,w*a,z+b*h) for a,b in [(-.74,0),(-.95,.07),(-1,.193),(-1,.71),(-.955,.857),(-.81,.967),(-.609,1),(.609,1),(.81,.967),(.955,.857),(1,.71),(1,.193),(.95,.07),(.74,0)]]
for idx in range(4):
    parent=None;frame=Matrix.Identity(4)
    null=link(O.new('ORBIT 07 / Coach %02d'%(idx+1),None));null.empty_display_size=.19
    roots.append(null);parent=null
    if idx==3:frame=Matrix.Rotation(pi,4,'Z')
    cab=idx in [0,3]
    x0=-2.964;x1=1.438 if cab else 2.964
    crosssections=[(x0,.64,.146,1.31),(x0+.088,.678,.125,1.36),(x1-.125,.678,.125,1.36),(x1,.678,.125,1.36)]
    if cab:crosssections.extend([(1.713,.669,.127,1.343),(2.012,.654,.136,1.273),(2.32,.618,.151,1.117),(2.76,.53,.191,.784),(3.063,.399,.224,.506),(3.161,.204,.281,.331)])
    loft('Express | hull',[cross(*r) for r in crosssections],coach,be=.036)
    box('Underframe',(-.06,0,.184),(5.536,1.27,.219),low,.074)
    mid=(x0+x1)/2
    box('Roof pack',(mid,0,1.496),((x1-x0)*.58,.672,.074),railPaint,.034)
    for d in [-1,1]:
        box('Continuous glass',(mid,d*.68,.921),(x1-x0-.093,.027,.679),trainGlass,.013)
        box('Red belt',(mid,d*.681,.451),(x1-x0-.059,.029,.164),blood,.012)
        box('Filament',(mid,d*.699,.344),(x1-x0-.052,.022,.021),electric,.009)
        box('Express eave',(mid,d*.653,1.29),(x1-x0-.112,.036,.038),low,.008)
        for j in range(6 if cab else 8):
            x=x0+.382+j*.716
            if j in (1,5):
                box('Door',(x,d*.697,.775),(.656,.036,1.129),railPaint,.016)
                box('Door lower',(x,d*.718,.451),(.622,.015,.125),blood,.005)
                for k in [-1,1]:
                    box('Door light',(x+.144*k,d*.72,.971),(.19,.022,.398),fluo[0],.009)
                    box('Door indicator',(x+.272*k,d*.719,.842),(.014,.014,.922),electric,.004)
                box('Door shut',(x,d*.725,.76),(.019,.011,1.09),low,.003)
            else:
                val=rr.choice([0,1,2,3,0,0])
                box('Cabin',(x,d*.699,.942),(.637,.029,.411),fluo[val],.012)
                box('Cabin upper',(x,d*.718,1.124),(.601,.016,.032),white,.005)
                box('Lower tint',(x,d*.72,.755),(.626,.013,.076),fluo[4],.004)
                box('Pillar',(x+.123,d*.716,.941),(.025,.019,.397),low,.004)
                if rr.random()<.77:
                    px=x+rr.uniform(-.21,.17)
                    ball('Commuter | shadow',(px,d*.726,.932),(.058,.021,.075),track)
                    ball('Commuter | shadow',(px-.01,d*.727,.835),(.106,.021,.086),track)
    for d in [-1,1]:
        box('Glass trim',(mid,d*.697,1.253),(x1-x0-.063,.017,.032),railPaint,.004)
        box('Signal stripe',(mid,d*.704,1.327),(x1-x0-.158,.031,.012),red,.003)
        box('Wake',(mid,d*.695,.249),(x1-x0-.18,.022,.043),trainGlass,.004)
        for px in [x0+.342,x1-.655]:
            box('Runner gear',(px,d*.54,.133),(.647,.139,.16),low,.043)
    if cab:
        def canopy(x,w,z,h):
            return [(a*1,b*1.008,c+.008) for a,b,c in cross(x,w,z,h)[3:11]]
        skin('Cab | curved glazing',[canopy(*q) for q in [(1.431,.684,.125,1.36)]+crosssections[4:-1]],trainGlass)
        for d in [-1,1]:
            tube('Cab styling',[(x,d*(w+.008),z+h*.325) for x,w,z,h in crosssections[3:]],.059,blood)
            tube('Running light',[(x,d*(w+.016),z+h*.235) for x,w,z,h in crosssections[3:]],.012,electric)
            tube('Cab LED',[(2.702,d*.546,.638),(3.02,d*.42,.534),(3.145,d*.235,.5),(3.165,0,.495)],.035,white if idx==0 else ember)
            box('Number panel',(1.682,d*.678,.922),(.463,.034,.493),trainGlass,.013)
        lettering('07',(1.697,-.7,.852),.245,white,align='CENTER')
        box('Cab visor',(2.768,0,.927),(.075,.868,.076),low,.027)
        box('Cab lamp',(2.804,0,.945),(.036,.484,.037),electric if idx==0 else red,.015)

        for d in [-1,1]:
            tube('Express | beltline',[(1.44,d*.683,1.326),(1.714,d*.659,1.316),(2.05,d*.628,1.235),(2.354,d*.601,1.089),(2.771,d*.516,.808),(3.083,d*.403,.544)],.013,red)
            tube('Express | brightwork',[(1.43,d*.687,.586),(1.731,d*.688,.569),(2.039,d*.664,.558),(2.443,d*.626,.5),(2.781,d*.54,.453),(3.08,d*.415,.425),(3.151,d*.279,.409),(3.17,0,.402)],.022,white if idx==0 else red)
            tube('Express | jaw',[(1.456,d*.622,.256),(2.264,d*.615,.263),(2.735,d*.516,.284),(3.04,d*.363,.324),(3.136,0,.328)],.028,trainGlass)
    if idx!=3:
        for j in range(6):
            box('Flexible joint',(-2.962-.043*j,0,.799),(.053,1.254,.0+1.15),low if j%2 else sill,.025)
    # 时间拉长后第一帧会映射到原动画的第 1 帧之前。往前多给一个关键帧，避免发车前停顿。
    for key in range(-2 if LOFT_SECONDS>6 else 1,146,3):
        u=starts+(ends-starts)*((key-1)/144)-carL*(idx+.5)
        null.matrix_world=trframe(u,carL-.39)
        null.keyframe_insert(data_path='location',frame=key)
        null.keyframe_insert(data_path='rotation_euler',frame=key)
    for layer in null.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for kp in fc.keyframe_points:kp.interpolation='LINEAR'
parent=None;frame=Matrix.Identity(4)
S.frame_start=1;S.frame_end=144;S.render.fps=24;S.render.fps_base=1
S.frame_set(46)
S.render.use_persistent_data=True
S.render.use_motion_blur=False

S.cycles.samples=48
S.render.filepath='//Express_'
S.render.use_motion_blur=True;S.render.motion_blur_shutter=.235
