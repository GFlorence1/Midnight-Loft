"""用原片的世界坐标重建灯光。灯的位置与光色来自 B13，自带所有参数。"""
from pathlib import Path
import bpy, json
from mathutils import Matrix
D=bpy.data
S=bpy.context.scene
rig=json.loads(Path(__file__).with_name('studio.json').read_text('utf8'))
# 删除各搭建阶段用于检查的临时灯，避免同一处重复照亮。
for o in list(S.objects):
    if o.type=='LIGHT':D.objects.remove(o,do_unlink=True)
def group(label):
    c=D.collections.new(label)
    S.collection.children.link(c)
    return c
zones={k:group('Light | '+k) for k in ('Bedroom','Street','Car','Lounge','Studio')}
for name,desc in rig['lights'].items():
    matrix=Matrix(desc['matrix'])
    x,y,z=matrix.translation
    zone='Street' if y>9 or x>12 else 'Bedroom' if z>3.3 and x>1 and y>1 else 'Car' if x<-1.35 else 'Lounge' if y<0 else 'Studio'
    dat=D.lights.new(name,'AREA')
    for attr,val in desc['data'].items():
        if attr!='type':setattr(dat,attr,val)
    dat.energy*=LIGHT_POWER[zone]
    ob=D.objects.new(name,dat)
    ob.matrix_world=matrix
    ob.visible_glossy=desc['glossy']
    zones[zone].objects.link(ob)
bg=S.world.node_tree.nodes.get('Background')
bg.inputs[0].default_value=rig['world'][0]
bg.inputs[1].default_value=rig['world'][1]
print('Lights by area:',{k:len(v.objects) for k,v in zones.items()})

