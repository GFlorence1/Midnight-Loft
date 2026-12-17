# 午夜场 · Midnight Loft

[Florence呀](https://github.com/GFlorence1) 的 Codex × Blender 练习项目。给一间双层 Loft 做一趟能从两扇窗看见的夜班车。

先看楼下第 47 帧，车头在大窗里。再到楼上第 144 帧，车已经快到东站。两个窗口看到的是同一列车，同一条轨道。把镜头转向屋内，还能看到会浮动的水母投影。

## 先选一个入口

**想直接看房间**　如果解压后有 `ready` 文件夹，用 Blender 打开其中的 `Midnight-Loft.blend`。主画面停在卧室第 144 帧。按 F12 渲染这一帧。默认的实体视图用于流畅观察模型，窗外星云、半透明玻璃和霓虹要在渲染后看。切换场景后若看不到相机画面，用“视图 → 摄像机 → 活动摄像机”或小键盘 0。修改前另存为一份自己的工程。

**想让 Codex 搭一遍**　用 Codex 打开含 `build.py` 的整个文件夹。可直接发送下面这段话。

> 先阅读 README.md、settings.json 和 build.py，找到本机的 Blender。请在一个全新的后台进程中按文档运行 build.py，不改已经打开的工程。先用默认设置，不安装插件、不下载素材。生成后用 check_scene.py 检查夜景工程，并告诉我灰模和夜景工程分别在哪里。如果 Loft-output 已存在，请保留它，在新副本里重建。先别渲染整段动画。

**想自己动手**　下面有手动运行命令。纯源码包不含 ready 和预览片，默认参数与练习包一致。完整解压再运行，不要把单个 src 脚本粘进正在使用的工程。

## 从哪里看列车

在 Blender 顶栏的场景选择器切换。时间轴上按 Shift + 左方向键回到当前场景起点，空格播放。实体模式更适合检查运动，实时流畅度和电脑有关。

| 场景 | 默认帧 | 可以看什么 |
| --- | --- | --- |
| 01 · Bedroom | 144 | 卧室、红色行星、站前车头。把时间轴拖到 121 再对照 |
| 02 · Loft | 47 | 一楼看完整布局，1–144 帧是列车的整个行程，默认 6 秒 |
| 03 · East station | 144 | 靠近舷窗，检查轨道、站台和城市的远近关系 |
| 04 · Lounge | 47 | 环形沙发、投影水母、银色吊椅和工作区 |
| 05 · Last metro | 505 | 505–576 帧慢推，24 fps，共 3 秒。列车从下沿逐渐出现 |

场景 05 把原时间线的 126.25 到 144 帧放慢四倍，镜头向前移动约 72 厘米。想只改这一段，在 `src/13_cameras.py` 里找 Last metro。卧室、东站和慢推的前景护栏在对应视图层隐藏，全景仍保留。

## 运行环境与命令

Windows 版 Blender 5.3.1 已实测。用 Blender 自带的 Python 和 NumPy，工程生成过程可离线运行。未在 macOS 和其他 Blender 版本实测。合成器节点随版本变化，建议先在 5.3.1 复现。请在普通可写目录解压。

在当前目录打开 PowerShell。第一行改成本机实际的 Blender 可执行文件位置。

```powershell
$blender = "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe"
& $blender --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 --python ./build.py
& $blender --background --factory-startup --disable-autoexec --offline-mode ./Loft-output/Midnight-Loft.blend --python-exit-code 1 --python ./check_scene.py
```

macOS 终端示例

```sh
BLENDER="/Applications/Blender.app/Contents/MacOS/Blender"
"$BLENDER" --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 --python ./build.py
"$BLENDER" --background --factory-startup --disable-autoexec --offline-mode ./Loft-output/Midnight-Loft.blend --python-exit-code 1 --python ./check_scene.py
```

生成成功后会看到 `Ready`，复核通过后会看到 `OK | 5 scenes | 4 coaches | 161 lights | all images packed`。两个脚本都不会替你上传或发布文件。

| 新文件 | 用途 |
| --- | --- |
| `Loft-output/B01-Silver-Loft.blend` | 四视角灰模，可检查 19 级弧梯、车位、圆厅开口 |
| `Loft-output/layout.json` | 布局数据，长度单位为米。pit_depth 为 0.45 |
| `Loft-output/Midnight-Loft.blend` | 五个场景、灯光、相机和关键帧，贴图已经嵌入 |

如果中途停止，目录中可能只有灰模。下次运行前给旧的 `Loft-output` 改名，脚本会拒绝覆盖。保留 `src` 的全部文件，尤其是 `studio.json` 和 `Crimson-Orbit.png`。

## 先试三个小改动

改动 `settings.json` 后要重新运行 `build.py`。已经保存的 .blend 不会自动变化。一次只改一个参数，对比时用相同机位和帧号。

| 想试的效果 | 设置 | 验收方法 |
| --- | --- | --- |
| 让红色地平线低一些 | PLANET_ELEVATION 从 -35.79 改到 -38 | 在卧室第 144 帧比较星球边缘和车站之间的距离 |
| 让列车慢一点 | LOFT_SECONDS 从 6 改为 9 | 场景 02 的时间轴延长到 216 帧，第 70 或 71 帧回到原第 47 帧附近。场景 05 保持 3 秒 |
| 让灯光更克制 | LIGHT_POWER 中的 Bedroom 从 1 改到 0.8 | 比较床品和镜框的高光。此项只影响这组面光源，霓虹材质另调 |

其他可改项包括星点数量 STAR_COUNT、城市随机种子 CITY_SEED、车身色带 TRAIN_STRIPE（六位十六进制，不写井号），以及 Street、Car、Lounge、Studio 四组灯光倍率。灯光分类按位置划分，多个区域之间会有反射和溢光。

可以继续发给 Codex 这段要求。

> 在新的副本里只改场景 02 的列车行驶时长，让全程用 9 秒。别改轨道坐标、车厢间距和场景 05 的慢推。重建后从相同位置比较原版第 47 帧和新版第 70 帧，检查四节车厢是否还跟着弯轨走。

## 渲染

默认 Cycles、64 次固定采样、去噪和合成器。工程默认用 CPU，避免依赖特定显卡。也可以在自己已有可用 GPU 的 Blender 配置中切换渲染设备。先渲染一张再决定是否输出动画。

想快速看构图，重建前把 SAMPLES 改为 8、PERCENTAGE 改为 50。直接使用现成工程时，在渲染属性里调采样，在输出属性里调分辨率比例。低采样下的细线和高光可能会闪。满意后再恢复 64 和 100。

按 F12 只渲染当前帧。要保存静帧，在渲染结果里用“图像 → 另存为”。要做慢推，切场景 05，核对帧区间 505–576 和输出目录，选择“渲染 → 渲染动画”。默认写入工程旁的 `frames/05`，得到 72 张连续 PNG，可在剪辑软件中按 24 fps 导入图像序列。不同试验请使用新目录，默认不覆盖已有帧。

## 代码从哪里读

| 文件 | 画面对应的位置 |
| --- | --- |
| 01_layout.py | 灰模、弧梯、圆厅、占位车和空间尺寸 |
| 02_color.py、03_studio.py | 地面、酒红材质、弧窗、工作区、桌面小物 |
| 04_metro.py | railpoint 定义轨道曲线，trframe 求方向，四节车厢分别插位置和旋转关键帧 |
| 05_coupe_bar_chair.py、06_bedroom.py | 原创银车、迷你吧、吊椅、床头光环 |
| 07_orbit_city.py | 开舷窗、planet 球体和大气层、星云与星点、highrise 楼群 |
| 08_architecture.py、09_station.py | 楼窗、金属和地面、站台、雨棚、车顶散热片 |
| 10_dusk.py、optics.py | 城市空气透视、玻璃、辉光和暗角 |
| 11_details.py | 床架、枕头、红毯、霓虹线稿、蝶翼和水母 |
| 12_lighting.py、studio.json | 原片灯位、能量、色温倾向、四个固定机位的参数 |
| 13_cameras.py | 构图、焦距、焦点、前景可见性和末班车慢推 |

## 画面来源与区别

这是《午夜场》独立练习版。轨道、四节车厢和卧室窗外的行星、卫星、楼群、车站都是三维物体。楼下大窗使用三维列车、轨道和近楼，远处的城市和星球使用本期用 ImageGen 生成的 `Crimson-Orbit.png`，部分屏幕与海报也取自这张图。大幅改动楼下机位时要检查远景的边缘和视差。

保留原片灯位和摄影参数，用脚本重做银色概念车、床、线稿、衣饰、水母和其他摆件。原片下载的第三方品牌车模、床品、衣饰等原始资产，以及真人、声音、音乐、剪辑文件均未包含。模型尺寸用于画面创作练习。

