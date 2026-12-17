"""只读检查。用 Blender 打开生成的工程后，在后台运行本脚本。"""
import bpy
from math import isclose
D=bpy.data
expected=['01 | Bedroom','02 | Loft','03 | East station','04 | Lounge','05 | Last metro']
assert all(name in D.scenes for name in expected), '请打开生成的 Midnight-Loft.blend，灰模工程没有这五个机位。'
assert not D.libraries and not bpy.utils.blend_paths(packed=False), '工程有尚未打包的依赖。'
assert D.images['Crimson-Orbit.png'].packed_file, '一楼远景图没有嵌入。'
assert all(D.objects.get(key) for key in ('B10 | Ember','B10 | Pearl','B10 | Star vault','B10 | East terminal and skyline','B12 | Platform 07','Tide | Pulse'))
assert len(D.lights)==161
for label in expected:
    sc=D.scenes[label]
    assert sc.camera and sc.camera.name in sc.objects and sc.render.engine=='CYCLES'
    print(label,sc.camera.name,'frames',sc.frame_start,sc.frame_end,flush=True)
original=bpy.context.window.scene
train=[D.objects['ORBIT 07 / Coach %02d'%j] for j in range(1,5)]
for label in [expected[1],expected[-1]]:
    sc=D.scenes[label]
    bpy.context.window.scene=sc
    previous=sc.frame_current
    last=None
    try:
        for f in range(sc.frame_start,sc.frame_end+1):
            sc.frame_set(f)
            centers=[o.matrix_world.translation.copy() for o in train]
            if last is not None:
                assert all(b.x>a.x for a,b in zip(last,centers)), ('列车停住或倒退',f)
            assert all(isclose((a-b).length,6.15,abs_tol=.05) for a,b in zip(centers,centers[1:])),('车距异常',f)
            last=centers
    finally:
        sc.frame_set(previous)
        bpy.context.window.scene=original
print('OK | 5 scenes | 4 coaches | 161 lights | all images packed',flush=True)

