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
    c=D.collections.new('B12 | '+n)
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
    m=M.new('B12 | '+name);m.use_nodes=True;m.diffuse_color=(*col,1)
    return cfg(m,Base_Color=(*col,1),Roughness=r,Metallic=metal,**args)
def dupe(name,m):
    x=m.copy();x.name='B12 | '+name;return x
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
    me=D.meshes.new('B12 | '+n);me.from_pydata(vs,[],fs);me.update()
    ob=put(O.new('B12 | '+n,me),group);me.materials.append(m);return ob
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
    d=D.curves.new('B12 | '+n,'CURVE');d.dimensions='3D';d.resolution_u=10;d.bevel_depth=r;d.bevel_resolution=3;d.use_fill_caps=True
    p=d.splines.new('BEZIER' if smooth else 'POLY')
    if smooth:
        p.bezier_points.add(len(pts)-1)
        for a,v in zip(p.bezier_points,pts):a.co=v;a.handle_left_type=a.handle_right_type='AUTO'
    else:
        p.points.add(len(pts)-1)
        for a,v in zip(p.points,pts):a.co=(*v,1)
    p.use_cyclic_u=loop;d.materials.append(m);return put(O.new('B12 | '+n,d),group)
def ring(n,loc,r,b,m,group=None,N=64):
    x,y,z=loc;return line(n,[(x+r*cos(k*2*pi/N),y+r*sin(k*2*pi/N),z) for k in range(N)],b,m,True,group)
def lamp(n,loc,aim,pow,col,size,shape='DISK',sy=None):
    name='B12 | '+n;d=D.lights.new(name,'AREA');o=put(O.new(name,d),pract);o.location=loc
    o.rotation_euler=(Vector(aim)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    d.energy=pow;d.color=col;d.shape=shape;d.size=size
    if sy:d.size_y=sy
    return o
arch=unit('01  East station');motion=unit('04  Express roof')
# Split off the 96 legacy station cuboids, retaining every tower and window.
import bmesh
city=O['B10 | East terminal and skyline']
co=np.empty(3*len(city.data.vertices),dtype='f')
city.data.vertices.foreach_get('co',co)
boxes=co.reshape(-1,8,3);centers=boxes.mean(axis=1)
def locate(pos):
    ids=np.where(np.max(np.abs(centers-pos),axis=1)<.0004)[0]
    assert len(ids)==1,(pos,ids);return int(ids[0])
start=locate((31.38,14.697,-6.827))
tail=locate((29.247,12.672,.259))
end=locate((29.272,15.868,.147))+1
assert end-tail==83 and np.allclose(centers[start+12],[31.36,14.693,1.462],atol=.001)
mask=set(range(start,start+13))|set(range(tail,end))
bm=bmesh.new();bm.from_mesh(city.data)
bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.index//8 in mask],context='VERTS')
bm.to_mesh(city.data);bm.free();city.data.update()
assert len(city.data.vertices)==len(co)//3-96*8
# Shaders keep the platform itself dark, with a warm concourse and a cooler outside.
def skin(n,c,r=.42,metal=.38,ambient=.19):
    m=mat(n,c,r,metal,Emission_Color=(*c,1),Emission_Strength=ambient)
    if hasattr(m.cycles,'emission_sampling'):m.cycles.emission_sampling='NONE'
    return m
def lit(n,c,l):
    m=luminous(n,c,l)
    if hasattr(m.cycles,'emission_sampling'):m.cycles.emission_sampling='NONE'
    return m
ink=skin('Tar steel',(.014,.018,.029),.52,.44,.26)
graphite=skin('Slate',(.052,.08,.11),.34,.54,.21)
shell=skin('Pearl composite',(.27,.336,.364),.32,.61,.18)
alloy=skin('Pewter',(.106,.169,.196),.42,.68,.18)
railing=skin('Rail silver',(.274,.342,.369),.28,.81,.33)
bronze=skin('Aged copper',(.277,.125,.069),.373,.69,.18)
red=skin('Transit red',(.392,.014,.009),.29,.59,.35)
pane=skin('Reflective blue glass',(.021,.068,.101),.18,.38,.29)
scarlet=lit('Garnet rail',(1,.013,.004),2.21)
strip=lit('Warm ceiling',(1,.581,.292),1.8)
mist=lit('Pearl marker',(.529,.775,.818),1.32)
sun=lit('Apricot marker',(1,.371,.093),.989)
lobby=[lit('Vestibule '+str(j),col,l) for j,(col,l) in enumerate([((.49,.299,.176),.6),((.284,.329,.304),.46),((.273,.459,.56),.56),((.473,.423,.328),.165)])]
vx=[];fc=[];mi=[];palette=[]
def bar(a,b,c,x,y,z,m,rot=None):
    p=Vector((a,b,c));ii=len(vx)
    if m not in palette:palette.append(m)
    for dz in (-1,1):
        for dx,dy in [(-1,-1),(1,-1),(1,1),(-1,1)]:
            delta=Vector((dx*x*.5,dy*y*.5,dz*z*.5))
            vx.append(p+(rot@delta if rot is not None else delta))
    for k in range(4):
        j=(k+1)%4;fc.append((ii+k,ii+j,ii+j+4,ii+k+4))
    fc.extend([(ii+4,ii+5,ii+6,ii+7),(ii+3,ii+2,ii+1,ii)])
    mi.extend([palette.index(m)]*6)
def beam(a,b,w,d,m):
    p=Vector(a);q=Vector(b);v=q-p
    bar(*((p+q)*.5),w,d,v.length,m,v.to_track_quat('Z','Y').to_matrix())
def package(name,coll,width=0):
    ob=mesh(name,vx,fc,palette[0],coll)
    for mat0 in palette[1:]:ob.data.materials.append(mat0)
    ob.data.polygons.foreach_set('material_index',np.array(mi,dtype='i'))
    if width:bevel(ob,width,2)
    vx.clear();fc.clear();mi.clear();palette.clear()
    return ob
# Frame orthogonal to the graded guideway at X=31. Point of arrival is at the origin.
X=Vector((1,.28,-.032)).normalized();Y=Vector((-.28,1,0)).normalized();Z=X.cross(Y)
T=Matrix((X,Y,Z)).transposed().to_4x4();T.translation=Vector((31,14.82,-.656))
def placed(o):o.matrix_world=T;return o
def tr(x,y,z):return T@Vector((x,y,z))
for sg in [-1,1]:
    bar(-.402,1.404*sg,-.26,3.936,1.126,.487,graphite)
    bar(-.453,1.426*sg,.052,4.084,1.128,.152,alloy)
    bar(-.456,.922*sg,.135,4.096,.087,.025,bronze)
    bar(-.456,.871*sg,.123,4.093,.015,.017,strip)
    bar(-.43,1.975*sg,-.178,4.042,.043,.095,shell)
    for i in range(19):
        bar(-2.364+i*.213,1.422*sg,.133,.013,.798,.006,ink)
    for i in range(3):
        bar(-2+i*1.35,1.334*sg,-4.1,.498,.531,7.264,graphite)
        beam((-2+i*1.35,1.334*sg,-1.45),(-2.4+i*1.35,1.874*sg,-.413),.147,.226,alloy)
    for i in range(5):
        x=-2.195+.855*i
        bar(x,sg*1.73,.852,.125,.147,1.45,graphite)
        bar(x-.053,sg*1.642,.819,.047,.019,1.327,shell)
        bar(x-.01,sg*1.747,.222,.214,.225,.172,ink)
        beam((x,sg*1.724,1.179),(x-.271,sg*1.102,1.854),.108,.115,shell)
        beam((x,sg*1.723,1.419),(x+.066,sg*1.974,1.83),.114,.109,alloy)
        bar(x-.071,sg*1.716,.99,.021,.099,.45,red)
        bar(x-.076,sg*1.716,1.074,.022,.101,.027,strip)
    for i in range(13):
        x=-2.206+i*.292
        bar(x,sg*1.943,.974,.032,.064,1.683,ink)
        if i<12:
            bar(x+.146,sg*1.955,.81,.277,.029,1.36,lobby[(i*3+i//3)%4] if i not in [1,2,8] else pane)
            bar(x+.148,sg*1.921,.675,.278,.021,.087,bronze)
    bar(-.436,sg*1.971,1.5,3.803,.039,.19,graphite)
    bar(-.436,sg*1.986,1.457,3.808,.023,.026,mist)
    bar(-.436,sg*1.954,.257,3.857,.052,.22,alloy)
    bar(-.436,sg*1.868,1.731,3.861,.168,.133,ink)
    bar(-.41,sg*1.318,1.776,3.809,.06,.022,strip)
for i in range(7):
    bar(-.376,1.998,.54+i*.119,3.876,.081,.032,alloy)
bar(1.472,0,.943,.12,3.875,1.908,ink)
for d in [-1,1]:
    bar(.696,.442*d,.07,1.418,.064,.057,railing)
    bar(.66,.727*d,.009,1.334,.06,.034,alloy)
    bar(1.395,d*1.316,.871,.042,.371,1.178,lobby[2])
bar(.691,0,-.083,1.406,1.492,.217,ink)
bar(1.39,0,1.605,.025,1.533,.041,mist)
st=placed(package('Concourse and continuous rails',arch,.006))
print('PLATFORM',len(st.data.polygons),'normal',tuple(X),flush=True)
# Rounded canopy, stepped fascia and suspended rib lights.
def edgepath(x,y0,z,half,inset=.26,count=12):
    pts=[(1.37,y0+half,z),(x+inset,y0+half,z)]
    for j in range(1,count+1):
        t=pi*.5*j/count;pts.append((x+inset-inset*sin(t),y0+half-inset+inset*cos(t),z))
    pts.append((x,y0-half+inset,z))
    for j in range(1,count+1):
        t=pi*.5*j/count;pts.append((x+inset-inset*cos(t),y0-half+inset-inset*sin(t),z))
    pts.append((1.37,y0-half,z))
    return pts
def deck(name,x,r,lo,hi,m,rnd=.26):
    vs=edgepath(x,0,lo,r,rnd)+edgepath(x,0,hi,r,rnd);l=len(vs)//2
    fs=[tuple(reversed(range(l))),tuple(range(l,2*l))]
    for i in range(l):
        j=(i+1)%l;fs.append((i,j,j+l,i+l))
    ob=placed(mesh(name,vs,fs,m,arch));bevel(ob,.009,3)
deck('Cantilever',-2.54,2.056,1.83,1.939,graphite)
deck('Deep reveal',-2.528,2.043,1.939,1.998,ink)
deck('Lip',-2.55,2.066,1.998,2.052,shell)
deck('Standing seam',-2.429,1.935,2.052,2.086,alloy)
deck('Roof lantern',-1.92,1.62,2.081,2.164,graphite,.18)
for x0,half,z,rad,m in [(-2.544,2.06,1.908,.014,scarlet),(-2.537,2.05,1.984,.01,red),(-2.543,2.063,1.846,.012,bronze),(-2.445,1.96,1.826,.014,strip),(-2.429,1.935,2.085,.011,railing)]:
    line('Fascia',[tr(*p) for p in edgepath(x0,0,z,half)],rad,m)
for k in range(11):
    x=-2.293+k*.345
    bar(x,0,1.801,.084,3.801,.065,alloy)
    for sgn in [-1,1]:
        bar(x,sgn*1.012,1.766,.034,1.305,.022,strip if k%3!=1 else bronze)
for k in range(19):
    y=-1.476+k*.164
    bar(-.309,y,2.178,2.872,.126,.038,pane if k%4 else graphite)
    bar(-.329,y+.077,2.196,2.863,.02,.059,alloy)
for side in [-1,1]:
    for i in range(5):
        x=-2.21+.716*i
        bar(x,side*1.765,2.12,.054,.056,.096,graphite)
        bar(x,side*1.765,2.181,.047,.046,.034,sun if i%2==0 else red)
    for j in range(4):
        x=-1.341+j*.563
        bar(x,side*1.119,2.231,.498,.309,.117,graphite)
        for p in range(8):
            bar(x-.19+.054*p,side*1.119,2.292,.024,.236,.012,alloy)
# Suspended destination board off the track centre, copper pillars and illuminated soffit.
bar(-2.452,-1.316,1.533,.104,1.077,.37,ink)
for side in [-1,1]:bar(-2.458,-1.316+.348*side,1.753,.031,.026,.148,bronze)
bar(-2.512,-1.316,1.379,.012,1.046,.015,scarlet)
for i in range(5):bar(-2.512,-1.559+.06*i,1.614,.012,.031,.033,mist if i!=1 else sun)
bar(-2.511,-1.497,1.527,.008,.317,.013,strip)
bar(-2.511,-1.549,1.468,.008,.212,.011,shell)
for side in [-1,1]:
    # Backlit line map at platform height.
    bar(-1.166,1.76*side,.859,.659,.022,.518,pane)
    for i in range(7):
        bar(-1.404+i*.081,1.741*side,.936,.023,.016,.026,strip if i==3 else mist)
    bar(-1.171,1.741*side,.843,.49,.021,.014,scarlet)
    for k in range(4):
        bar(-1.541+k*.715,side*1.472,.337,.442,.201,.058,bronze)
        for v in [-1,1]:bar(-1.541+.175*v+k*.715,side*1.472,.219,.029,.137,.178,alloy)
placed(package('Ribs and line map',arch,.0035))
cr=D.curves.new('Terminal line','FONT');cr.body='07';cr.align_x='CENTER';cr.align_y='CENTER';cr.size=.299;cr.extrude=.003
cr.materials.append(strip)
sign=put(O.new('B12 | Platform 07',cr),arch)
sign.matrix_world=T@Matrix.Translation((-2.512,-1.064,1.546))@Matrix(((0,0,-1,0),(-1,0,0,0),(0,1,0,0),(0,0,0,1)))
# Louvered roof panels are children of the animated cars, with the original motion retained.
for j in range(4):
    body=O['ORBIT 07 / Coach %02d'%(j+1)]
    pack=O['Roof pack'+('.%03d'%j if j else '')];assert pack.parent==body
    x=pack.location.x;w=pack.dimensions.x
    for d in [-1,1]:
        bar(x,d*.338,1.539,w*.962,.046,.054,graphite)
        bar(x,d*.384,1.509,w*.99,.022,.025,alloy)
        for t in range(15):bar(x+w*d*.245+(t-7)*w*.0256,0,1.543,.027,.606,.031,ink if t%3 else alloy)
        bar(x,d*.51,1.424,w*1.414,.023,.019,shell)
    bar(x,0,1.54,.188,.581,.041,alloy)
    ob=package('Cooling fins %d'%(j+1),motion,.004);ob.parent=body
print('ROOF',sign.name,flush=True)
# Narrow bands of light and a faceted portal give an actual end to the platform.
black=skin('Indigo lining',(.0045,.011,.021),.68,.178,.41)
azure=lit('Cool guide',(.165,.476,.593),.825)
dim=lit('Amber return',(.538,.16,.069),.53)
bar(1.324,0,.933,.04,3.652,1.732,black)
for sg in [-1,1]:
    bar(1.261,1.433*sg,.762,.05,.794,1.274,graphite)
    bar(1.216,1.402*sg,.904,.04,.576,.751,pane)
    for j in range(5):
        bar(1.187,sg*(1.265+(j%3)*.026),1.164-j*.102,.022,.229+(j%3)*.051,.024,strip if j==0 else azure if j==2 else shell)
    bar(1.193,sg*1.572,.929,.035,.053,.564,dim)
    bar(1.186,sg*1.402,.452,.069,.682,.036,bronze)
    # Side panels and the cantilever bracket under the deck.
    bar(-2.474,1.457*sg,-.22,.042,1.032,.486,graphite)
    bar(-2.505,1.458*sg,-.146,.029,.991,.039,railing)
    bar(-2.5,1.42*sg,-.303,.035,.484,.025,red)
    bar(-2.512,1.33*sg,-.304,.022,.086,.021,scarlet)
    for i in range(10):
        bar(-2.509,(1.015+.098*i)*sg,.029,.034,.028,.094,alloy if i%4 else sun)
    beam((-2.12,sg*1.347,-1.318),(-2.439,sg*.969,-.413),.131,.162,alloy)
    for j in range(4):
        x=-2.132+j*.892
        bar(x,1.318*sg,-2.048,.612,.761,.325,alloy if j%2 else graphite)
        bar(x,1.289*sg,-1.817,.475,.687,.13,bronze)
    bar(-1.975,1.33*sg,-3.622,.572,.649,3.026,ink)
    bar(-2.28,1.106*sg,-3.501,.042,.043,2.655,graphite)
    bar(-2.29,1.133*sg,-2.671,.034,.041,.446,dim)
    for k in range(6):
        bar(-2.289,(1.201+k*.073)*sg,-3.594,.019,.032,2.669,alloy)
    for j in range(9):
        x=-2.35+j*.41
        bar(x,sg*.849,.117,.237,.029,.037,strip if j%3 else sun)
        bar(x,sg*1.588,1.689,.131,.068,.084,lobby[2] if j%3 else strip)
        bar(x,sg*1.71,1.155,.045,.037,.032,bronze)
    bar(-.436,1.866*sg,1.274,3.6,.053,.029,dim)
    bar(-.425,sg*1.876,.532,3.37,.04,.038,alloy)
    bar(-.592,sg*1.811,.436,3.164,.051,.021,mist)
# Ribs frame the far wall. Clearance at the real track remains at least 1.7 m.
for j in range(4):
    x=1.129-.319*j
    y=.947+.038*j
    m=azure if j in [1,3] else dim
    p=[(x,-y,.003),(x,-y,1.354),(x,-y+.223,1.696),(x,y-.223,1.696),(x,y,1.354),(x,y,.003)]
    for a,b in zip(p[:-1],p[1:]):
        beam(a,b,.078,.051,alloy)
        beam(Vector(a)-Vector((.046,0,0)),Vector(b)-Vector((.046,0,0)),.019,.019,m)
bar(1.221,0,.988,.036,1.398,.148,ink)
for sg in [-1,1]:
    for j in range(3):
        bar(1.193,sg*(.541+j*.047),.979,.018,.022,.034,scarlet)
    bar(.25,sg*.697,.145,2.018,.031,.019,azure)
    for j in range(4):
        x=-2.244+.818*j
        bar(x,sg*1.573,.903,.094,.012,.35,bronze)
        bar(x-.03,sg*1.566,1.005,.029,.017,.092,sun)
placed(package('Luminous portals',arch,.003))
