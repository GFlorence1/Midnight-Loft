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
    c=D.collections.new('Loft | '+n)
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
    m=M.new('Loft | '+name);m.use_nodes=True;m.diffuse_color=(*col,1)
    return cfg(m,Base_Color=(*col,1),Roughness=r,Metallic=metal,**args)
def dupe(name,m):
    x=m.copy();x.name='Loft | '+name;return x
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
    me=D.meshes.new('Loft | '+n);me.from_pydata(vs,[],fs);me.update()
    ob=put(O.new('Loft | '+n,me),group);me.materials.append(m);return ob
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
    d=D.curves.new('Loft | '+n,'CURVE');d.dimensions='3D';d.resolution_u=10;d.bevel_depth=r;d.bevel_resolution=3;d.use_fill_caps=True
    p=d.splines.new('BEZIER' if smooth else 'POLY')
    if smooth:
        p.bezier_points.add(len(pts)-1)
        for a,v in zip(p.bezier_points,pts):a.co=v;a.handle_left_type=a.handle_right_type='AUTO'
    else:
        p.points.add(len(pts)-1)
        for a,v in zip(p.points,pts):a.co=(*v,1)
    p.use_cyclic_u=loop;d.materials.append(m);return put(O.new('Loft | '+n,d),group)
def ring(n,loc,r,b,m,group=None,N=64):
    x,y,z=loc;return line(n,[(x+r*cos(k*2*pi/N),y+r*sin(k*2*pi/N),z) for k in range(N)],b,m,True,group)
def lamp(n,loc,aim,pow,col,size,shape='DISK',sy=None):
    name='Loft | '+n;d=D.lights.new(name,'AREA');o=put(O.new(name,d),pract);o.location=loc
    o.rotation_euler=(Vector(aim)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    d.energy=pow;d.color=col;d.shape=shape;d.size=size
    if sy:d.size_y=sy
    return o
arch=unit('Soft goods')
# A leather finish on only the two lounge shells.
hide=mat('Cordovan hide',(.235,.006,.013),.426,0.,Sheen_Weight=.076,Coat_Weight=.055,Coat_Roughness=.39)
variation(hide,tex(hide,6.2,4,y=390),(.104,.003,.009),(.286,.018,.019),440)
h1=tex(hide,14.6,4,.57,(1.05,1.21,1.28),-75);h2=tex(hide,312,3,.7,y=-540)
cfg(hide,Roughness=rangev(hide,h1,.28,.76,.35,.54,10))
bump(hide,h2,.00112,.32)
# 练习版从几何体重新做软装。床头、发光线稿、织物和水母全部由下面的代码生成。
from math import tau
def textile(n,c,r=.67,s=.19):
    m=mat(n,c,r,0,Sheen_Weight=s,Sheen_Roughness=.51)
    bump(m,tex(m,239,3,.62,(1.17,1,.81),-400),.00068,.3)
    return m
def soften(o,b):
    for p in o.data.polygons:p.use_smooth=True
    if o.modifiers:o.modifiers[0].segments=b
    return o
def remove(ob):
    D.objects.remove(ob,do_unlink=True)
steel=mat('Silver',(.53,.492,.468),.206,.94)
chrome=mat('Hematite',(.071,.067,.081),.189,.92)
wine=textile('Oxblood boucle',(.072,.004,.018),.629,.144)
linen=textile('Cotton',(.54,.42,.364))
rouge=textile('Cherry shawl',(.292,.003,.012),.495,.134)
redbulb=luminous('Crimson strip',(1,.025,.068),2.55)
ice=luminous('Aqua',(.174,.699,.866),1.8)
blush=luminous('Peach',(1,.406,.317),1.93)
dark=mat('Piano lacquer',(.009,.003,.008),.3,.49,Coat_Weight=.25)
plate=mat('Glass backing',(.018,.004,.008),.42,.55,Coat_Weight=.19)
rug=textile('Low pile stone',(.19,.127,.084),.77,.18)
variation(rug,tex(rug,47,y=367),(.09,.061,.034),(.337,.24,.17))
use('Rug',rug)
for o in list(S.objects):
    if o.name.startswith(('Seat pad','Back rest')):
        use(o,hide)
        for mod in o.modifiers:
            if mod.type=='BEVEL':
                mod.segments=7
                mod.width=.105 if o.name.startswith('Back') else .086
    if o.name.startswith(('Dye-transfer','Campaign | print','Sleep | back pillow','Sleep | pillow','Padded headboard','Bed plinth','Silk duvet | gathered','Wine runner','Studio headphones','Headphones |','Lipstick case','Red lipstick','Jacket')) or o.name=='Compact':remove(o)
    elif o.name.startswith(('Closet shelf','Closet panel')):use(o,chrome)
    elif o.name.startswith('Wardrobe back'):use(o,dark)
    elif o.name in ('Vanity ottoman','Seat'):use(o,wine)
# 床架的圆角和床尾面板。所有尺寸以米为单位。
cx=6.78
mattress=O['Mattress'];mattress.location=(cx,5.182,3.766);mattress.scale=(.893,.868,1.137)
use(mattress,textile('Storm cotton',(.13,.107,.147)))
def roll(n,p,sz,mat,rad):
    a=box(n,p,sz,mat,rad)
    a.modifiers[0].segments=9
    return a
roll('Contour base',(cx,5.185,3.513),(2.01,2.31,.174),wine,.079)
for j in range(10):
    t=(j-4.5)/4.5
    roll('Footer rib',(cx+.191*(j-4.5),3.968+.022*t*t,3.611),(.201,.172,.386),wine,.082)
    roll('Upholstered back',(cx+.198*(j-4.5),6.126,4.005-.039*t*t),(.209,.229,1.142-.083*t*t),wine,.1)
for s in [-1,1]:
    for j in range(12):
        roll('Velvet side',(cx+s*(.998-.011*cos(.53*j)),4.045+j*.184,3.61),(.169,.192,.377),wine,.08)

# Four pinched cushions. A separate piped edge follows the same parametric surface.
def cushion(x,y,z,w,h,d,mat0,tilt,lean):
    def pos(u,v,sg):
        t=max(0,(1-u*u)*(1-v*v))
        k=.008*(sin(21*u+4*v)+.51*sin(43*u-2*v))*abs(v)**5
        a=w*.5*u*(1-.075*(1-v*v))
        b=h*.5*v*(1-.062*(1-u*u)) + k
        return (a,sg*(d*.5*t**.49+.0023)+.014*cos(3*u)*v+k,b)
    vs=[];fs=[];m=40
    for sg in [-1,1]:
        for j in range(m+1):
            for i in range(m+1):
                k=len(vs)
                vs.append(pos(i*2/m-1,j*2/m-1,sg))
                if i*j:
                    face=(k-m-2,k-m-1,k,k-1)
                    fs.append(face if sg<0 else face[::-1])
    perimeter=list(range(m))+[m+j*(m+1) for j in range(m)]+[(m+1)**2-1-i for i in range(m)]+[(m-j)*(m+1) for j in range(m)]
    b=(m+1)**2
    for a,c in zip(perimeter,perimeter[1:]+perimeter[:1]):fs.append((a,a+b,c+b,c))
    ob=soften(mesh('Cushion',vs,fs,mat0),3)
    ob.location=(x,y,z);ob.rotation_euler=(-tilt,lean,0)
    welt=line('Piping',[vs[t] for t in perimeter],.0041,mat0,True)
    welt.parent=ob
for sg in [-1,1]:
    cushion(cx+.475*sg,5.759,4.166,.888,.49,.235,linen,.418,-.074*sg)
    cushion(cx+.469*sg,5.536,4.121,.503,.346,.237,rouge,.413,.111*sg)

# 创建白色卷边和红色垂褶，围绕实际床沿下垂。
def fabric(name,material,scarf=False):
    knots=[(4.039,3.825),(4.066,3.93),(4.164,3.992),(4.46,4.025),(5.029,4.011),(5.178,4.043),(5.321,4.044),(5.39,4.018),(5.355,3.97)]
    w=138;h=61;vs=[];fs=[]
    for j in range(h):
        v=j/(h-1)
        for i in range(w):
            u=i/(w-1);a=2*u-1
            s=exp(-((a+.245)/.37)**2)
            # 两层布共享一个截面。沿被子表面向外抬高红毯，越过卷边后才让它下垂。
            u0=2.622+.228*sin(4.85*a+.51)-2.545*s+.11*sin(19*a)
            t=u0+(3.876+.095*sin(9*a)-u0)*v if scarf else 8*v
            lo=min(len(knots)-2,max(0,int(t)));frac=t-lo
            y,z=[knots[lo][k]*(1-frac)+knots[lo+1][k]*frac for k in [0,1]]
            x=a*1.086
            vt=t/8
            wave=.039*sin(19*a+1.7*vt)+.014*sin(37*a+5*vt)+.009*sin(58*a-5.3*vt)
            yi=y+.027*sin(5*a+.55)+.024*sin(17*a)*vt**3
            zi=z+.013*cos(4*a)+wave*.18+.008*sin(12*vt+3*a)+.013*sin(17*a+vt)*vt**3
            if scarf:
                folds=sin(24*a+5*v+sin(11*v+2*a))+.32*sin(63*a-6*v)+.23*cos(87*a+5*v)
                rise=.022+.021*(folds+1.56)*sin(pi*v)**.55+.044*exp(-((v-.665-.19*sin(6*a))/.154)**2)
                angle=1.381*min(1,max(0,1.23-.476*t))
                zi+=rise*cos(angle)
                yi-=rise*sin(angle)
            spill=max(0,abs(x)-.917)
            zi-=1.27*spill
            xi=cx+x-.43*spill*(1 if x>0 else -1)
            k=len(vs);vs.append((xi,yi,zi))
            if i*j:fs.append((k-w-1,k-w,k,k-1))
    ob=soften(mesh(name,vs,fs,material),4)
    s=ob.modifiers.new('Silk','SUBSURF');s.levels=1;s.render_levels=1
    m=ob.modifiers.new('Hem','SOLIDIFY');m.thickness=.008 if scarf else .029
    line(name+' seam',vs[:w],.003,material)
    if scarf:
        for p in vs[::w*2]:
            x,y,z=p
            line('Fringe',[p,(x-.014,y+.006,z-.039),(x-.024,y,z-.075)],.0016,material,False,smooth=True)
fabric('Quilt',linen)
fabric('Cherry throw',rouge,True)

# 原创霓虹线稿。先画面部轮廓，再用两条弧线把月牙连到眼尾。
panel=roll('Neon black glass',(cx,6.548,5.187),(1.384,.073,1.746),plate,.036)
pink=luminous('Rouge neon',(1,.087,.177),5.12)
core=luminous('Neon hot core',(1,.452,.373),4.49)
def stroke(seq,mat0=pink,r=.011):
    return line('La Lune',[(cx+x,6.466,z+5.218) for x,z in seq],r,mat0,smooth=True)
stroke([(-.05,-.693),(.167,-.592),(.173,-.425),(.31,-.402),(.34,-.321),(.27,-.296),(.37,-.268),(.394,-.189),(.462,-.167),(.49,-.125),(.352,.068),(.334,.28),(.179,.495),(-.039,.588),(-.245,.53),(-.396,.308),(-.33,.11),(-.162,.067),(-.059,.185),(-.124,.311),(-.114,.485),(.014,.616)])
stroke([(.394,-.205),(.311,-.22),(.216,-.278),(.267,-.302),(.351,-.287)],core,.0063)
stroke([(.309,.074),(.179,.037),(.013,.079),(-.065,.142),(.067,.018),(.174,-.007),(.256,.053)],core,.008)
stroke([(.324,.147),(.243,.196),(.098,.167),(-.031,.111)],pink,.01)
stroke([(-.068,.057),(-.269,-.085),(-.267,-.324),(-.43,-.375),(-.48,-.29),(-.409,-.237),(-.305,-.379),(-.136,-.54),(.044,-.441),(-.034,-.328),(-.14,-.409),(-.019,-.562),(.041,-.68)])
stroke([(-.319,.605),(-.486,.405),(-.531,.173),(-.475,-.033),(-.39,-.136)],core,.006)
for s in [-1,1]:
    for i in range(6):box('Signal',(cx+.778*s,6.541,4.916+i*.102),(.056,.013,.008),pink)
# 蝶翼由两枚折面小扇组成。
foil=mat('Anodised rose',(.476,.038,.141),.205,.68,Emission_Color=(.821,.076,.227,1),Emission_Strength=.509)
for x,z,r,rot in [(3.623,5.602,.153,.23),(4.008,5.801,.11,-.289),(4.443,5.732,.067,-.45),(4.832,5.639,.181,.392),(5.064,5.369,.084,-.511)]:
    def xy(a,b,t):
        return (x+r*(a*cos(rot)-b*sin(rot)),6.427-r*t,z+r*(b*cos(rot)+a*sin(rot)))
    for s in (-1,1):
        points=[xy(s*a,b,a*.57) for a,b in [(0,-.2),(.206,.47),(.885,.91),(1,.65),(.891,.253),(.373,.001),(.705,-.232),(.48,-.649),(.147,-.379)]]
        mesh('Wing',points,[(0,j,j+1) for j in range(1,len(points)-1)],foil)
        line('Iridescent edge',points,.0026,blush,True)
        for k in (2,3,4,7):line('Wing vein',[points[0],points[k]],.00155,pink)
    line('Thorax',[xy(0,-.397,0),xy(0,.389,0)],.006,steel)
# 侧镜、梳妆台和橱柜
def letters(txt,pos,sz,mat0):
    d=D.curves.new('Letters','FONT');d.body=txt;d.size=sz;d.align_x='CENTER';d.align_y='CENTER'
    o=put(O.new(txt,d),arch);o.location=pos;o.rotation_euler.x=pi/2;d.materials.append(mat0)
letters('F L O R E N C E',(4.389,6.402,5.257),.048,blush)
letters('T I N T',(3.919,6.402,4.805),.032,ice)
letters('86%',(4.605,6.406,4.888),.043,blush)
line('Vanity arm',[(4.97,6.552,4.533),(5.115,6.22,4.533),(5.223,6.141,4.533),(5.223,6.141,4.795)],.02,steel)
for radius,y,ma in [(.183,6.139,steel),(.17,6.122,blush),(.158,6.111,chrome)]:
    o=disk('Pivot mirror',(5.223,y,4.816),radius,.015,ma,.005)
    o.rotation_euler.x=pi/2
for i in range(4):
    x=1.108+i*.701
    roll('Closet edge',(x,5.567,4.64),(.034,.036,2.68),steel,.009)
    if i<3:
        box('Wardrobe strip',(x+.35,5.566,5.808),(.638,.02,.008),blush)
        box('Lower strip',(x+.35,5.567,3.44),(.638,.022,.008),blush)
for h in [4.051,4.512,4.994,5.455]:
    box('Column shelf',(2.867,5.906,h),(.59,.524,.02),chrome)
    box('Shelf guide',(2.867,5.64,h),(.56,.014,.01),ice)
use('Draped dress',rouge)
for o in list(S.objects):
    if o.name.startswith('Off-duty layers') and o.location.x>2.6:remove(o)
# 银色缝线手袋，弧形手柄立在台面上。
pearl=mat('Pearl leather',(.527,.461,.389),.358,.246,Coat_Weight=.071)
roll('Bag',(4.891,5.904,4.283),(.354,.128,.265),pearl,.028)
for k in range(-4,5):
    for slope in [-1,1]:
        pts=[]
        for u in np.linspace(-.152,.152,58):
            z=slope*u+.069*k
            if abs(z)<.112:pts.append((4.891+u,5.838,4.282+z))
        if len(pts)>1:line('Stitch',pts,.00179,steel)
for y in (5.853,5.94):
    line('Handle',[(4.891+.101*cos(v),y,4.403+.098*sin(v)) for v in np.linspace(0,pi,36)],.009,pearl)
box('Clasp',(4.89,5.831,4.347),(.046,.017,.028),steel,.004)
for j,x in enumerate((5.102,5.348)):
    y=3.662+.136*j
    roll('Shoe sole',(x,y,3.295),(.133,.283,.039),dark,.018)
    roll('Heel',(x,y+.153,3.362),(.102,.112,.023),dark,.01)
    disk('Heel pin',(x,y+.177,3.317),.008,.092,steel,.001)
    for dy in (-.058,.047):
        line('Heel strap',[(x+.066*cos(t),y+dy,3.314+.054*sin(t)) for t in np.linspace(0,pi,26)],.01,chrome)
    line('Sandal top',[(x+.056*cos(t),y+.133+.056*sin(t),3.441) for t in np.linspace(0,tau,30)],.009,dark,True)
    for sg in (-1,1):line('Ankle support',[(x+.045*sg,y+.142,3.367),(x+.055*sg,y+.139,3.441)],.009,steel)


# 全息水母。用薄膜、经线、裙边和触须生成，可以在场景 04 中预览。
arch=unit('Tide projection')
x0,y0=3.773,-3.06
for ob in list(S.objects):
    if ob.name.startswith(('Tear sheet','Selected frame','Inscription | ORBIT')) and ob.location.z<.15 and ob.location.y<-2.2 and ob.location.x>3.8:
        ob.location.x+=.126
for z,r,h,m in [(.036,.183,.042,dark),(.057,.168,.008,ice),(.067,.159,.013,chrome),(.075,.132,.006,dark)]:
    disk('Emitter',(x0,y0,z),r,h,m,.002)
ring('Signal',(x0,y0,.079),.139,.003,ice)
plume=luminous('Bioluminescence',(.16,.702,.841),2.47)
rim=luminous('Prism',(.417,.211,.68),2.23)
def wispy(name,c,alpha):
    ma=mat(name,c,.236,.4,Emission_Color=(*c,1),Emission_Strength=.918)
    t=ma.node_tree
    trans=node(ma,'BsdfTransparent',-15,-357); mix=node(ma,'MixShader',345,54)
    mix.inputs[0].default_value=alpha
    t.links.new(trans.outputs[0],mix.inputs[1]);t.links.new(bs(ma).outputs[0],mix.inputs[2])
    t.links.new(mix.outputs[0],next(n for n in t.nodes if n.type=='OUTPUT_MATERIAL').inputs[0])
    ma.diffuse_color=(*c,alpha)
    return ma
film=wispy('Aurelia',(.078,.483,.694),.189)
pendant=put(O.new('Tide | Pulse',None))
pendant.empty_display_size=.043
for frame,offset in [(1,-.027),(24,.017),(47,0),(83,.033),(121,.01),(144,-.027)]:
    pendant.location=(x0,y0,.925+offset)
    pendant.keyframe_insert(data_path='location',frame=frame)
def pulse(o):
    o.parent=pendant;o.visible_shadow=False
    return o
def bell(u,v):
    a=(.178+.007*cos(12*u)*v**6)*sin(v*1.742)
    return (a*cos(u),a*sin(u),.137*cos(v*1.637)+.006*cos(12*u)*v**5)
def loop(f,n=96):
    return [f(tau*j/n) for j in range(n)]
vs=[(0,0,.137)];fs=[];n=96
for j in range(1,20):
    a=len(vs);vs.extend(loop(lambda t:bell(t,j/19)))
    for i in range(n):
        u=a+i;v=a+(i+1)%n
        fs.append((0,u,v) if j==1 else (u-n,u,v,v-n))
pulse(soften(mesh('Bell',vs,fs,film),4))
for k in range(24):
    pulse(line('Meridian',[bell(k*pi/12,j/22) for j in range(23)],.00129 if k%3 else .0022,plume if k%3 else ice))
for f in [1,.947,.919,.883]:
    pulse(line('Skirt',loop(lambda u:bell(u,f)),.00144,plume,True))
for k in range(4):
    u=k*pi/2
    pulse(line('Crown',loop(lambda v:(.042*cos(u)+.031*cos(v),.042*sin(u)+.031*sin(v),.083+.014*sin(2*v))),.002,rim,True))
for i in range(24):
    u=i*tau/24
    zlen=.276+rng.random()*.27
    a=.119 if i%4 else .068
    vv=[]
    for j in range(46):
        t=j/45
        r=a*(.912+.177*sin(t*5+u))+.007*sin(11*t+1.23*i)+t*.009*sin(23*t+i)
        vv.append((r*cos(u)+.022*sin(t*5+u)*t,r*sin(u)+.021*t*t*cos(2*u),.021-t*zlen))
    pulse(line('Tentacle',vv,.00194 if i%4 else .00332,ice if i%4 else film))
    if i%4==1:pulse(line('Signal trail',[vv[-1],(.056*cos(u),.056*sin(u),-.79)],.00054,ice))
vs=[];fs=[]
for i in range(256):
    u=rng.random()*tau;r=.146*sqrt(rng.random())
    z=.079+.145*rng.random()**2
    x=x0+r*cos(u);y=y0+r*sin(u);a=.0011+.0023*rng.random()
    k=len(vs);vs.extend([(x-a,y,z),(x,y+a,z),(x+a,y,z),(x,y,z+a*1.7)])
    fs.extend([(k,k+1,k+3),(k+1,k+2,k+3),(k+2,k,k+3)])
mesh('Spray',vs,fs,ice)
arch=unit('Evening light')
x,y=7.186,-.784
disk('Foot',(x,y,.032),.236,.056,chrome,.012)
disk('Stem',(x,y,.751),.023,1.448,steel)
amber=mat('Rice paper',(.676,.368,.191),.76,0,Emission_Color=(.776,.386,.212,1),Emission_Strength=1.13)
vs=[];fs=[]
for j in range(25):
    a=pi*.5*(j+.041)/24.041
    for i in range(192):
        v=i*tau/192;r=(.402+.006*cos(48*v))*sin(a);k=len(vs)
        vs.append((x+r*cos(v),y+r*sin(v),1.356+.243*cos(a)))
        if j:
            u=j*192+(i+1)%192;fs.append((k-192,k,u,u-192))
shade=mesh('Pleated lantern',vs,fs,amber)
ring('Gilt edge',(x,y,1.355),.403,.005,steel)
ring('Cap',(x,y,1.598),.027,.005,chrome)
# 工作椅光边，靠背的形状跟随下方坐垫。
use('Seat back',dark)
for sg in [-1,1]:
    line('Seat trim',[(5.38+sg*.294,4.232,.454),(5.38+sg*.317,4.092,.511),(5.38+sg*.303,3.981,1.177),(5.38+sg*.237,3.974,1.247),(5.38,3.974,1.247)],.0032,redbulb,False,smooth=True)
# 将电脑椅整体向左挪，留出投影轮廓。
for o in list(S.objects):
    if o.name.startswith(('Chair post','Caster','Wheel leg','Chair arms','Loft | Seat trim')) or o.name in ('Seat','Seat back'):
        o.matrix_world=Matrix.Translation((-1.073,0,0))@o.matrix_world

