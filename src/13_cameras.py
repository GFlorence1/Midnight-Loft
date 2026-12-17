"""主镜头、列车经过的关键帧和每个场景独立的合成器。"""
from pathlib import Path
import bpy,json,runpy
from mathutils import Matrix
D=bpy.data
S=bpy.context.scene
rig=json.loads(Path(__file__).with_name('studio.json').read_text('utf8'))
optics=runpy.run_path(str(Path(__file__).with_name('optics.py')))['optics']
# 工程以卧室为默认场景，其余视角共享同一套几何体。
for s in list(D.scenes):
    if s!=S:D.scenes.remove(s)
for ob in list(S.objects):
    if ob.type=='CAMERA':
        D.objects.remove(ob,do_unlink=True)
deck=D.collections.new('Cameras | Midnight')
S.collection.children.link(deck)
guide=D.collections.new('Ledge | Glass rail')
S.collection.children.link(guide)
for ob in list(D.collections['04 | Upper gallery'].objects):
    if ob.name.startswith(('Guard','Pin','Foot channel','Handrail')):
        for c in list(ob.users_collection):c.objects.unlink(ob)
        guide.objects.link(ob)
print('Gallery rail',list(o.name for o in guide.objects))
assert len(guide.objects)==11
# 01 和 03 只播放列车抵达舷窗的最后几秒。02 包含整条轨道的动画。
shots=[('01 | Bedroom','11',121),('02 | Loft','09',1),('03 | East station','15',108),('04 | Lounge','13',1)]
for i,(name,k,lo) in enumerate(shots):
    a=rig['cameras'][k]
    obj=D.objects.new('Camera | '+name,D.cameras.new(name))
    deck.objects.link(obj)
    obj.matrix_world=Matrix(a['matrix'])
    cam=obj.data
    for key in ('lens','shift_x','shift_y'):setattr(cam,key,a[key])
    cam.clip_start=a['near'];cam.clip_end=a['far']
    cam.dof.use_dof=True
    cam.dof.focus_distance=a['focus'];cam.dof.aperture_fstop=a['stop'];cam.dof.aperture_blades=9
    cam.display_size=.18
for i,(name,k,lo) in enumerate(shots):
    sc=S if i==0 else S.copy()
    sc.name=name
    sc.use_fake_user=True
    sc.camera=D.objects['Camera | '+name]
    sc.timeline_markers.clear()
    sc.view_layers[0].layer_collection.children[guide.name].exclude=(k in ('11','15'))
    a=rig['cameras'][k]
    r=sc.render
    r.engine='CYCLES'
    sc.cycles.samples=SAMPLES
    sc.cycles.device='CPU'
    sc.cycles.use_denoising=True
    sc.cycles.denoiser='OPENIMAGEDENOISE'
    sc.cycles.use_adaptive_sampling=False
    sc.cycles.use_animated_seed=False
    sc.cycles.max_bounces=7;sc.cycles.transparent_max_bounces=12
    sc.cycles.sample_clamp_indirect=4.6
    r.use_persistent_data=False
    r.resolution_x=a['width'];r.resolution_y=a['height'];r.resolution_percentage=PERCENTAGE
    r.image_settings.file_format='PNG';r.image_settings.color_mode='RGB'
    r.use_motion_blur=True;r.motion_blur_shutter=.32
    r.fps=24;r.fps_base=1;r.frame_map_old=1;r.frame_map_new=1
    r.filepath='//frames/'+name[:2]+'/Midnight_';r.use_overwrite=False
    sc.view_settings.view_transform='AgX';sc.view_settings.look=a['look'];sc.view_settings.exposure=a['exposure']
    sc.frame_start=lo;sc.frame_end=144
    for frame,title in [(1,'Departure'),(47,'Loft'),(117,'Eastbound'),(142,'Window')]:
        if frame>=lo:sc.timeline_markers.new(title,frame=frame)
    if k=='09' and LOFT_SECONDS!=6:
        # 改变整屋镜头的播放时长，保留曲轨上同一段行程。
        r.frame_map_old=6;r.frame_map_new=LOFT_SECONDS
        sc.frame_end=24*LOFT_SECONDS
        sc.timeline_markers.clear()
        for frame,title in [(1,'Departure'),(47,'Loft'),(117,'Eastbound'),(144,'Window')]:
            sc.timeline_markers.new(title,frame=max(1,round(frame*LOFT_SECONDS/6)))
        sc.frame_set(round(a['at']*LOFT_SECONDS/6))
    else:sc.frame_set(a['at'])
    optics(sc)
# 保留电影版最后三秒的连续推镜。把原来的关键帧 126.25~144 映射到 505~576。
from math import sin,pi
from mathutils import Vector
cam=D.objects.new('Camera | Last metro',D.cameras.new('Last metro'))
deck.objects.link(cam)
cam.data.clip_start=3.467;cam.data.clip_end=1000
cam.data.dof.use_dof=True;cam.data.dof.aperture_fstop=2.71;cam.data.dof.aperture_blades=9
last=D.scenes['03 | East station'].copy()
last.name='05 | Last metro'
last.use_fake_user=True;last.camera=cam
last.frame_end=576;last.frame_start=505;last.timeline_markers.clear()
last.render.frame_map_old=1;last.render.frame_map_new=4
last.render.filepath='//frames/05/Midnight_'
last.render.motion_blur_shutter=.43
optics(last)
for fr in range(504,578):
    v=(fr-505)/71
    u=.22*v+.78*v*v*(3-2*v)
    cam.location=(3.052+.531*u,-.049+.475*u,5.252+.052*u-.051*sin(pi*u))
    target=Vector((7.417+.248*u,4.998-.136*u,4.484+.054*u))
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=27.48+.684*u
    cam.data.dof.focus_distance=6.89+1.14*u
    cam.keyframe_insert(data_path='location',frame=fr/4)
    cam.keyframe_insert(data_path='rotation_euler',frame=fr/4)
    cam.data.keyframe_insert(data_path='lens',frame=fr/4)
    cam.data.dof.keyframe_insert(data_path='focus_distance',frame=fr/4)
last.frame_set(505)
bpy.context.window.scene=S
S.frame_set(144)
for screen in D.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            v=area.spaces.active
            v.region_3d.view_perspective='CAMERA'
            v.region_3d.view_camera_zoom=8
            v.overlay.show_overlays=False
            v.shading.type='SOLID';v.shading.color_type='MATERIAL'
            v.clip_end=1400
for o in S.objects:
    if o.select_get():o.select_set(False)
bpy.context.view_layer.objects.active=None
D.orphans_purge(do_recursive=True)
print('Shots:',[s.name for s in D.scenes])

