"""Florence呀 · 午夜场。仅在 Blender 独立后台进程中运行。"""
import bpy, sys, runpy, time, random, json, re
from pathlib import Path

HOME=Path(__file__).resolve().parent
def tidy_paths():
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type=='FILE_BROWSER' and space.params:
                    space.params.directory=b'//'+b' '*122
                    space.params.directory=b'//'
if not bpy.app.background or bpy.data.filepath or '--factory-startup' not in sys.argv:
    raise RuntimeError('请使用独立后台进程，详见 README.md')
if bpy.app.version<(5,3,0):
    raise RuntimeError('本版使用 Blender 5.3 的合成器节点，请使用 Blender 5.3.1。')
out=HOME/'Loft-output'
if out.exists():raise FileExistsError('Loft-output 已存在。请先给该文件夹改名，以保留你之前的工程。')
cfg=json.loads((HOME/'settings.json').read_text('utf-8-sig'))
def validate(options):
    limits={'CITY_SEED':(0,9999999),'STAR_COUNT':(100,50000),'PLANET_ELEVATION':(-43,-31),
            'SAMPLES':(1,1024),'PERCENTAGE':(10,100),'LOFT_SECONDS':(4,24)}
    if set(options)!=set(limits)|{'TRAIN_STRIPE','LIGHT_POWER'}:
        raise ValueError('请保留 settings.json 原有的参数名。')
    for key,(lo,hi) in limits.items():
        n=options[key]
        if not (type(n) is int or key=='PLANET_ELEVATION' and type(n) is float) or not lo<=n<=hi:
            raise ValueError(f'{key} 应在 {lo} 到 {hi} 之间。除星球仰角外请填整数。')
    if not re.fullmatch(r'[a-fA-F0-9]{6}',options['TRAIN_STRIPE']):
        raise ValueError('TRAIN_STRIPE 应为六位十六进制颜色，例如 dd1034')
    lights=options['LIGHT_POWER']
    if set(lights)!={'Bedroom','Street','Car','Lounge','Studio'} or not all(type(n) in (int,float) and 0<=n<=4 for n in lights.values()):
        raise ValueError('LIGHT_POWER 需要保留五个分区，每项在 0 到 4 之间。')
validate(cfg)
cfg.update(BUILD_DIR=out,tidy_paths=tidy_paths)
stages=['01_layout','02_color','03_studio','04_metro','05_coupe_bar_chair','06_bedroom',
        '07_orbit_city','08_architecture','09_station','10_dusk','11_details','12_lighting','13_cameras']
for f in [s+'.py' for s in stages]+['studio.json','optics.py','Crimson-Orbit.png']:
    if not (HOME/'src'/f).is_file():raise FileNotFoundError(f'请完整解压项目，缺少 src/{f}')
start=time.monotonic()
for name in stages:
    print('Building',name,flush=True)
    random.seed(217)
    runpy.run_path(str(HOME/'src'/(name+'.py')),init_globals=cfg)
    bpy.context.view_layer.update()
    print('Progress',len(bpy.data.objects),round(time.monotonic()-start,1),flush=True)
D=bpy.data
assert len(D.scenes)==5 and not D.libraries and not D.texts
assert all(img.packed_file for img in D.images if img.source=='FILE' and img.users)
assert all(D.objects['ORBIT 07 / Coach %02d'%k].animation_data.action for k in range(1,5))
assert all(sc.camera and sc.compositing_node_group for sc in D.scenes)
tidy_paths()
filename=out/'Midnight-Loft.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(filename),compress=True,relative_remap=False)
print('Ready:',filename,round(time.monotonic()-start,1),'s',flush=True)

