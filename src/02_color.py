from pathlib import Path
import bpy, math as M, sys, json
from mathutils import Vector,Matrix
root=Path(__file__).resolve().parent
S=bpy.context.scene
assert S.name=='01 | Entry'
O=bpy.data.objects;C=bpy.data.collections
source={o.name:o.matrix_world.copy() for o in S.objects}
assert 'GT | move car' in O and len(bpy.data.scenes)==4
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
    m=bpy.data.materials.new('B02 / '+n)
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
velvet=mat('Merlot velvet','540825',.58,0,0,0,.18)
shade(velvet,[(.25,'2e0316'),(.51,'590519'),(.77,'790a26')],12)
bump(velvet,310,.245,.0015)
leather=mat('Oxblood hide','6b1720',.32,.03,.4)
bump(leather,180,.12,.0019)
lacquer=mat('Black cherry lacquer','4c0715',.31,.25,.42)
shade(lacquer,[(.18,'1a050b'),(.58,'470916'),(.98,'671325')],.68)
garnet=mat('Glossy cherry satin','a30921',.26,.23,.25,0,.26)
pill=mat('Bordeaux silk','510c1a',.34,.23,.17,0,.23)
cash=mat('Cashmere','ecd9c5',.68,0,0,0,.32)
bump(cash,174,.36,.005)
satin=mat('Silver silk','b2a9a9',.27,.47,.22,0,.21)
shade(satin,[(.25,'706e79'),(.52,'b8afaa'),(.78,'e1d6cd')],3)
bump(satin,90,.125,.001)
coal=mat('Carbon','101219',.31,.3)
leatherB=mat('Onyx jacket','211d25',.355,.09,.38)
chrome=mat('Liquid silver','e0e3eb',.152,.95,.315)
brushed=mat('Brushed platinum','aba8a8',.29,.78,.22)
socket(brushed)['Anisotropic'].default_value=.38
graphite=mat('Polished anthracite','2c2a31',.259,.48,.37)
titanium=mat('Titanium','65616a',.245,.75,.27)
mirror=mat('Vanity mirror','b7adb4',.085,.88)
car=mat('Iridium clearcoat','c1c6cc',.213,.812,.455)
socket(car)['Coat Roughness'].default_value=.062
carGlass=mat('Smoke glass','10151e',.084,.48,.64)
tyre=mat('Rubber','16151a',.58)
pale=mat('Pearl composite','ada1a1',.334,.5,.27)
base=mat('Ceiling graphite','30252b',.59,.13)
pewter=mat('Luminous stair','baa99f',.343,.36,.22)
floor=mat('Night stone','343443',.221,.25,.165)
grain=noise(floor,1.29,7);grain.inputs['Distortion'].default_value=.69
stone=rng(floor,grain.outputs['Fac'],[(.21,'211e25'),(.44,'383644'),(.59,'454751'),(.705,'636069'),(.74,'8d8280'),(.86,'514e53')])
def op(m,fn,x,y,a,b):
    md=node(m,'Math',x,y);md.operation=fn
    for k,z in enumerate((a,b)):
        if isinstance(z,(int,float)):md.inputs[k].default_value=z
        else:bind(m,z,md.inputs[k])
    return md.outputs[0]
split=node(floor,'SeparateXYZ',-964,480);bind(floor,node(floor,'NewGeometry',-1210,471).outputs['Position'],split.inputs[0])
seam=[]
for j in range(2):
    y=710-180*j
    u=op(floor,'MULTIPLY',-775,y,split.outputs[j],.69)
    v=op(floor,'FRACT',-592,y,u,0)
    seam.append(op(floor,'LESS_THAN',-407,y,v,.0047))
grout=op(floor,'MAXIMUM',-219,510,*seam)
mm=node(floor,'MixRGB',-175,217)
bind(floor,grout,mm.inputs[0]);bind(floor,stone,mm.inputs[1]);mm.inputs[2].default_value=color('12151b')
bind(floor,mm.outputs[0],socket(floor)['Base Color'])
brange=node(floor,'MapRange',-475,-222)
for name,value in [('From Min',.26),('From Max',.80),('To Min',.141),('To Max',.239)]:brange.inputs[name].default_value=value
bind(floor,grain.outputs[0],brange.inputs[0]);bind(floor,brange.outputs[0],socket(floor)['Roughness'])
bump(floor,14,.157,.0057)
socket(floor)['Coat Roughness'].default_value=.26
onyx=mat('Honeyed onyx','dfbd8e',.24,.1,.1)
ns=noise(onyx,1.32,7);ns.inputs['Distortion'].default_value=1.6
oc=rng(onyx,ns.outputs['Fac'],[(.18,'b46e47'),(.417,'e1bd99'),(.472,'ffe4c6'),(.51,'fff4e9'),(.614,'e5c7a6'),(.64,'a75835'),(.66,'dfb282'),(.77,'ffece3')])
bind(onyx,oc,socket(onyx)['Base Color']);luminous(onyx,.47,oc)
off=mat('Champagne light','ffbf86',.30,.04,0,5.7)
warm=mat('Step light','ffc486',.3,0,0,11.0)
ice=mat('GT ice','a3e4ff',.18,0,0,16.)
red=mat('Lamps','ff1936',.22,0,0,5.2)
pure=mat('Car lift','fed29b',.28,.20,0,1.65)
cafe=mat('Coffee','b1683c',.2,.1,.44)
page=mat('Magazine','b7a096',.4)
def assign(m,*names):
    for o in S.objects:
        if o.name.split('.')[0] in names:
            o.active_material=m
assign(base,'Ceiling')
assign(graphite,'Window sill','Corner sill','Sill','Fin','Foot channel','Fluting','Frame','Keyboard','Bedside','Flush turntable')
assign(coal,'Pendant wire','Wall seam','Monitor body','Monitor arm','Caster','GT | front duct','GT | inner','GT | intake','GT | rocker','GT | splitter','GT | vent lip','VESA bracket')
assign(mirror,'Vanity silver')
assign(chrome,'Star','Handbag','Handle','Chair arms','Chair post','Mercury table','Pin','Post','Handrail','Lapel','Hanger','Clothes rail','Vanity','Console foot','Shade','Lid','GT | wheel arch','GT | hub','GT | rim','GT | spoke','Wheel leg','Rail','Vanity plinth','Reveal','Disc')
assign(velvet,'Seat','Back rest','Padded headboard','Vanity ottoman')
assign(lacquer,'East partition','Studio backing','Edit pedestal','Bed plinth')
assign(brushed,'Column','Track','Over lounge | canopy','Mezzanine | 300 mm','Desktop','Closet shelf','Closet panel','Wardrobe back')
assign(titanium,'GT | stalk')
assign(car,'GT | sculpted shell','GT | hood ridge','GT | window trim','GT | A pillar','GT | mirror','GT | blade','GT | shoulder line')
assign(carGlass,'GT | panoramic canopy')
assign(tyre,'GT | tyre')
assign(pale,'Helical flank')
assign(pewter,'Access 1','Access 2','Access 3')
assign(satin,'Duvet','Fold','Pillow')
assign(cash,'Mattress')
assign(onyx,'Recessed floor','Rug')
assign(floor,'Floor | open well')
assign(garnet,'Draped dress','Strap')
assign(leatherB,'Jacket','Sleeve')
assign(leather,'Seat back','Padded headboard')
assign(cafe,'Iced coffee','Perfume')
assign(page,'Magazine','Straw')
assign(off,'Vanity outline','Over lounge | light','Glow','Alcove lamp')
assign(warm,'Tread inlay','Sill wash')
assign(ice,'GT | lamp','GT | lamp blade')
assign(red,'GT | tail')
assign(pure,'Apron light')
for o in S.objects:
    if o.name.startswith(('Seat pad','Back rest')):o.active_material=velvet
    if o.name.startswith('Riser'):o.active_material=pewter
    if o.name.startswith('Cushion'):o.active_material=[pill,satin,pill,pill,chrome][int(o.name.partition('.')[2] or '0')%5]
# Project an emissive plate at a fixed position outside the actual curved glazing.
ext=C['09 | Skyline study']
for obj in list(ext.objects):
    obj.hide_render=True;obj.hide_viewport=True
def add_obj(n,v,faces,m,coll):
    me=bpy.data.meshes.new(n)
    me.from_pydata(v,[],faces);me.update()
    me.materials.append(m);o=O.new(n,me);coll.objects.link(o)
    return o
def photo(n,strength,clip=False):
    m=mat(n,'000000',1)
    tex=node(m,'TexImage',-452,150)
    tex.image=plate
    tex.extension='EXTEND'
    luminous(m,strength,tex.outputs[0])
    if not clip:
        outm=m.node_tree.nodes.get('Material Output')
        em=node(m,'Emission',10,370);em.inputs['Strength'].default_value=strength
        bind(m,tex.outputs[0],em.inputs[0]);bind(m,em.outputs[0],outm.inputs[0])
    return m
def uvquad(o,coords):
    uv=o.data.uv_layers.new(name='plateUV')
    for loop in o.data.loops:uv.data[loop.index].uv=coords[loop.vertex_index]
# 先设相对路径，再把原图字节嵌入文件，移动工程后不依赖本地的原路径。
plate=bpy.data.images.load(str(root/'Crimson-Orbit.png'))
raw=(root/'Crimson-Orbit.png').read_bytes()
plate.filepath_raw='//'+' '*360
plate.filepath_raw='//Crimson-Orbit.png'
plate.pack(data=raw,data_len=len(raw))
backdrop=photo('Orbit | source',.94)
cam=S.camera;depth=40;w=36/cam.data.lens*depth;h=w*9/16
uv=[(0,0),(1,0),(1,1),(0,1)]
corners=[(w*(-.613+.676*x),h*(-.221+.612*y),-depth) for x,y in uv]
window=add_obj('Exterior | projected city',[cam.matrix_world@Vector(p) for p in corners],[(0,1,2,3)],backdrop,ext)
uvquad(window,uv)
window.visible_shadow=False;window.visible_diffuse=False
window.display_type='TEXTURED'
# Monitor photos and a colored linear-edit timeline
screen=photo('OLED',1.03,True)
cyan=mat('Cyan track','2baceb',.4,0,0,1.35)
pink=mat('Cut track','d04177',.4,0,0,.98)
teal=mat('Audio track','41bfd0',.4,0,0,.91)
lilac=mat('Thumbnail','9094d1',.4,0,0,.64)
for o in list(S.objects):
    if o.name.startswith('Monitor glass'):
        o.active_material=coal
        mid=o.name.endswith('.001')
        a=.461;b=.183
        frame=add_obj('Display | city',[o.matrix_world@Vector((x,-.006,z+.072)) for x,z in [(-a,-b),(a,-b),(a,b),(-a,b)]],[(0,1,2,3)],screen,C['06 | Edit suite'])
        k=int(o.name.partition('.')[2] or '0')
        uvquad(frame,[(.02+.32*k+.32*x,.025+.258*y) for x,y in uv])
    if o.name.startswith('Timeline'):o.active_material=[teal,pink,cyan,lilac][int(o.name.partition('.')[2] or '0')%4]
    if o.name.startswith('Preview tile'):
        o.hide_render=True;o.hide_viewport=True
# Local lights for the color pass.
S.world.node_tree.nodes['Background'].inputs[0].default_value=(.045,.068,.14,1)
S.world.node_tree.nodes['Background'].inputs[1].default_value=.31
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
relight('Window softbox',335,'7fb9ff')
relight('Front fill',109,'ffcfb7')
relight('Well wash',74,'ffd8bd')
relight('Gallery fill',98,'ffd8b6')
relight('Edit lounge',95,'ffbc9b')
relight('Car strip',86,'dbe9ff')
lamp('Facade blue',(-8.37,1.9,2.55),(-3,1.2,1),27,'429fff',.16,2.36)
lamp('Facade red',(-6.8,5.02,2.8),(-4,-2,0),25,'ff184c',.10,2.72)
lamp('City reflection',(-3.98,6.37,2.28),(-4.2,1.1,0),20,'339eff',.15,2.31)
lamp('City edge',(-2.09,6.37,1.97),(-1.7,0,1),15,'fa1644',.098,2.18)
lamp('Paint strip cool',(-7.85,-2.62,3.08),(-4.8,.43,.62),48,'9bceff',3.0,.19)
lamp('Paint strip warm',(-2.53,-1.04,3.54),(-5.5,-1,.55),49,'ffe1b4',.16,4.07)
lamp('Hood',(-5.38,-4.2,2.29),(-5.05,.45,.5),47,'fff4dc',2.71,.14)
lamp('Landing reveal',(.06,-1.0,4.9),(-.2,2,2),83,'ffdbb7',1.8,1.2)
lamp('Console edge',(5.47,4.81,1.58),(5.7,3.32,.1),15,'63bcff',2.6,.42)
lamp('Vanity lens',(4.33,6.15,4.96),(4.2,5.4,4),23,'ffdfc0',.78,.62)
lamp('Dressing lamp',(2.15,5.76,5.825),(2.1,6,4),27,'ffca93',1.45,.26)
lamp('Bed pin',(6.89,5.47,6.28),(6.96,6.06,3.91),32,'ffd6a0',.55,.46)
lamp('Pit key',(3.07,-4.77,3.1),(3.95,-2.0,0),40,'ffdeb8',1.98,.38)
lamp('Pit wash',(3.89,-2.86,.08),(3.89,-2.17,-.13),12,'ffd3ad',1.11,.39)
lamp('Burgundy reveal',(8.08,2.42,2.62),(8.57,2.14,1.05),26,'ff8a64',.8,.33)
lamp('Runner',(1.92,4.55,2.34),(1.8,6.7,1.25),17,'ff9760',.77,.24)
# Contact accents and emissive details. All new objects are in existing groups,
# so the original linked cutaway views keep their masks.
def line(n,pts,thick,m,coll):
    cu=bpy.data.curves.new(n,'CURVE')
    cu.dimensions='3D';cu.resolution_u=2;cu.bevel_depth=thick;cu.bevel_resolution=2;cu.use_fill_caps=True
    sp=cu.splines.new('POLY');sp.points.add(len(pts)-1)
    for a,pt in zip(sp.points,pts):a.co=(*pt,1)
    cu.materials.append(m)
    o=bpy.data.objects.new(n,cu);C[coll].objects.link(o)
    return o
room='01 | Ground and window';bedroom='07 | Dressing + sleep';editing='06 | Edit suite';sofa='05 | Conversation pit'
dim=mat('Reflected light','ffbd86',.31,.03,.05,1.12)
seam=mat('Cabinet seam','1b0c13',.32,.26)
# Mirrored reveals, following existing floor and cabinet edges
for x in [1.0,2.17,3.32,4.25,5.22,6.29,7.35,8.43]:
    line('Loft | lacquer joint',[(x,6.592,3.25),(x,6.592,6.55)],.009,seam,bedroom)
for y in [-4.8,-3.22,-1.64,-.06,1.52,3.1,4.68,6.26]:
    line('Wall | reveal',[(8.591,y,.07),(8.591,y,6.54)],.011,seam,room)
line('East plinth',[(8.575,-7,.08),(8.575,6.48,.08)],.040,brushed,room)
for x in [2.47,8.09]:
    line('Workspace strip',[(x,6.25,.07),(x,6.25,2.85)],.014,dim,editing)
line('Shelf wash',[(2.47,6.25,2.82),(8.09,6.25,2.82)],.019,dim,editing)
line('Desk trim',[(3.04,5.074,.716),(7.91,5.074,.716)],.008,dim,editing)
line('Mezzanine undercut',[(1.42,2.092,2.95),(8.51,2.092,2.95)],.016,dim,'04 | Upper gallery')
line('Cabinet ambient',[(1.16,5.60,3.44),(3.13,5.60,3.44)],.013,dim,bedroom)
line('Loft cove',[(.70,6.47,6.495),(8.54,6.47,6.495)],.036,dim,bedroom)
line('Window base', [(-8.50,-7,.206)]+[(-4.15+4.35*M.cos(M.pi-i*M.pi/104),2.1+4.35*M.sin(M.pi-i*M.pi/104),.206) for i in range(53)]+[(.56,6.45,.206)],.014,titanium,room)
# Seat welts and asymmetric stair nosings
cx,cy=3.82,-3.05
def arc(ra,z,start,end):
    return [(cx+ra*M.cos(M.radians(start+(end-start)*i/96)),cy+ra*M.sin(M.radians(start+(end-start)*i/96)),z) for i in range(97)]
lip=mat('Rouge piping','500412',.47)
line('Lounge lip',arc(2.663,.001,0,360),.018,lacquer,sofa)
line('Uplight channel',arc(1.768,-.387,250,564),.009,warm,sofa)
for i in range(3):
    line('Stair glow',arc(1.84+.27*i,-.325+.15*i,206,248),.013,warm,sofa)
for j in range(12):
    a=249+j*316/12
    for ra,z in [(1.769,-.036),(2.307,.399)]:
        line('Piping',arc(ra,z,a+.63,a+316/12-.64),.0055,lip,sofa)
# Key light reflections from the city on the windscreen and coupe flanks
lamp('City line blue',(-8.24,.7,1.23),(-4,-2,1),9,'469eff',.13,2.39)
lamp('City line cherry',(-8.17,2.82,1.39),(-4.4,-2,.2),8,'ff123e',.084,2.2)
lamp('Cove left',(1.6,5.47,2.7),(1.72,6.53,1.32),14,'ffb676',.30,.31)
lamp('Studio task',(3.54,5.36,1.165),(3.6,5.35,.73),7,'ffb775',.29,.25)
lamp('Nook',(6.83,5.83,4.78),(6.73,6.54,5.36),21,'ff7051',1.92,.22)
lamp('Reading lamp',(8.126,5.677,4.184),(8.15,5.66,3.7),9,'ffd39b',.24,.20)
lamp('Warm stair',(1.00,1.12,2.845),(-.79,.74,1.32),29,'ffb06d',.12,2.38)
lamp('Cove light',(4.44,5.73,6.42),(4.43,6.6,5.54),38,'ff9660',7.1,.19)
lamp('Screen glow',(5.37,4.87,1.41),(5.38,4.04,.36),12,'739cff',2.61,.41)
lamp('Ground ambient',(4.18,2.4,2.8),(4.28,1.48,0.0),41,'ffb685',4.7,.21)
for obj in S.objects:
    if obj.type=='LIGHT' and obj.name in ['Window softbox','Gallery fill','Well wash','Burgundy reveal','Console edge','Bed pin','Vanity lens','Screen glow','Pit key','Ground ambient','Cove left','Runner','Front fill']:
        obj.visible_glossy=False
# Silver edge cards and local accents. Aims retain existing light direction.
def accent(n,p,t,e,c,w,h,glossy=True):
    src=lamp(n,p,t,e,c,w,h)
    src.visible_glossy=glossy
    return src
accent('Silver edge',(3.79,-5.31,1.65),(3.7,-2.9,0),29,'fffcef',3.9,.27)
accent('Lounge lens',(2.54,-1.1,1.34),(3.98,-3.27,-.08),23,'ffdeb9',.26,1.55)
accent('Star edge',(6.21,-1.85,2.1),(4.08,-1.16,.2),24,'92b8ff',.25,1.8)
accent('Cool stair',(3.4,.68,3.33),(.65,.88,.9),31,'95b6ff',.28,2.31,False)
accent('Satin wash',(5.94,3.97,5.55),(6.8,4.5,4.2),51,'d1dbff',2.05,.39)
accent('Satin edge',(7.8,4.3,5.86),(7.1,5.3,3.66),18,'f7dbbc',.25,1.58)
accent('Vanity bounce',(3.83,3.0,5.39),(4.55,5.5,4.35),17,'dde6ff',1.92,.24,False)
accent('Desk seat edge',(6.88,3.44,2.68),(5.39,4.05,.6),19,'ffdabf',.22,1.8,False)
accent('Under loft softbox',(3.6,3.61,2.79),(5.18,4.17,.28),29,'a0c2ff',2.14,.18,False)
accent('GT crown',(-5.1,-.7,5.4),(-5,.2,.5),70,'ffebdd',3.94,.095)
accent('GT contour',(-2.94,-.6,1.86),(-5.02,-.2,.49),31,'e9ecff',.098,3.12)
accent('GT silhouette',(-4.5,2.95,2.19),(-4.43,.45,.77),25,'95bfff',1.97,.185)
accent('Trim',(5.7,-3.45,1.73),(3.94,-3.01,.0),12,'c1ddff',.16,1.88)
accent('GT intake',(-5.73,-4.11,.77),(-5.86,-1.52,.44),8,'aedbff',1.74,.06,False)
# Indicate an understated silver cove panel and continuous light seam below the mezzanine.
for k in range(5):
    x=1.68+1.407*k
    line('Upper downlight',[(x-.043,3.85,6.543),(x+.043,3.85,6.543)],.031,off,bedroom)
    line('Task downlight',[(x-.044,3.48,2.942),(x+.044,3.48,2.942)],.030,off,editing)
for j in range(19):
    a=j*2*M.pi/19
    line('Rotor stud',[(3.82+2.385*M.cos(a),-3.05+2.385*M.sin(a),4.824),(3.82+2.385*M.cos(a),-3.05+2.385*M.sin(a),4.814)],.006,dim,'02 | Ceiling + halo')
# Velvet pick-up in the folds and satin bump.
luminous(satin,.034,'b3bbd7')
luminous(velvet,.105,'560315')
luminous(pill,.049,'8f0416')
luminous(car,.033,'b2bede')
dust=mat('Throw cover','ebd5c6',.74,0,0,0,.44)
shade(dust,[(.22,'9b8173'),(.49,'e6cdbc'),(.73,'ffe6ce')],31,5)
bump(dust,167,.47,.0095)
# A swatch of the cream textile in the B reference, following the existing right-hand cushion.
nr,nc=68,90
V=[];F=[]
path=[(2.751,.07),(2.674,.285),(2.626,.443),(2.541,.487),(2.362,.485),(2.268,.389),(2.244,.173),(2.189,.106),(1.837,.09),(1.759,.024),(1.714,-.246),(1.67,-.359)]
for i in range(nr):
    u=i/(nr-1); z=u*(len(path)-1);k=min(int(z),len(path)-2)
    z-=k
    r=(1-z)*path[k][0]+z*path[k+1][0]
    h=(1-z)*path[k][1]+z*path[k+1][1]
    for j in range(nc):
        v=j/(nc-1)
        t=.19+.40*v-.106*u+.012*M.sin(7*u+2*v)
        f=M.sin(34*v+1.4*M.cos(5*u)+4*v)+.4*M.sin(76*v+1.2*M.sin(12*u))+.29*M.sin(149*v+M.cos(7*u))
        w=.025*f+.015*M.sin(12*v)
        ra=r-w*(1 if k in (4,5,6,9,10) else .45)
        zz=h+.017+.024*f+.016*M.sin(18*v+2*u)+.035*M.sin(9*v)*u**6
        V.append((cx+ra*M.cos(t),cy+ra*M.sin(t),zz))
        q=i*nc+j
        if j*i:F.append([q-nc-1,q-1,q,q-nc])
cloth=add_obj('B02 | cream textile swatch',V,F,dust,C[sofa])
for poly in cloth.data.polygons:poly.use_smooth=True
sub=cloth.modifiers.new('Soft folds','SUBSURF');sub.levels=1;sub.render_levels=2
so=cloth.modifiers.new('Piping','SOLIDIFY');so.thickness=.017
# The schematic viewport remains legible even before ray tracing.
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        sh=area.spaces.active.shading;sh.color_type='MATERIAL'
        sh.show_cavity=True
for s in bpy.data.scenes:
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    s.view_settings.exposure=-.04
    s.cycles.samples=56
    s.cycles.use_denoising=True
    s.cycles.max_bounces=6
    s.cycles.sample_clamp_indirect=5
    s.cycles.adaptive_threshold=.022
    s.render.image_settings.color_mode='RGB'
    s.render.image_settings.color_depth='8'
    s.render.filepath='//Render-'+s.name[:2]+'.png'
    s.render.use_file_extension=True
    s.use_fake_user=True
for o in S.objects:
    if o.name in source and o.type!='LIGHT':
        assert all(abs(x-y)<.00005 for a,b in zip(o.matrix_world,source[o.name]) for x,y in zip(a,b)),o.name
