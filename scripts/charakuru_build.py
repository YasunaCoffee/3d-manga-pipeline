"""Charakuru の VRM から、name3d 用のセルルックのゆうちゅす（assets/charakuru/charakuru_cel.blend）を作る。
開いている Blender は使わない（name3d が描く前にオブジェクトを片付けるので、そこで作ると消える）。

使い方:
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python scripts/charakuru_build.py -- \
      <review.vrm> assets/charakuru/charakuru_cel.blend assets/charakuru/pastel
  第3引数は charakuru_celtex.py で作ったベタ塗りのフォルダ（Material_*.png）。
  VRM は拡張子を .glb にしたコピーを glTF として読み込む（Blender 3.6 に VRM アドオンが無いため）。
"""
import bpy, math, os, shutil, sys, tempfile

args = sys.argv[sys.argv.index("--") + 1:]
vrm, out, tex_dir = (os.path.abspath(a) for a in args[:3])
here = os.path.dirname(os.path.abspath(__file__))

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = "Charakuru"
tmp = os.path.join(tempfile.mkdtemp(), "charakuru.glb")
shutil.copy(vrm, tmp)
bpy.ops.import_scene.gltf(filepath=tmp)

ns = {"CEL_TEX_DIR": tex_dir, "CHARAKURU_STYLE": "line"}   # 線の殻も作っておく（name3d が STYLE に合わせて出し入れする）
exec(open(os.path.join(here, "charakuru_cel.py"), encoding="utf-8").read(), ns)
print("cel:", ns["make_cel"](scene))

sun = bpy.data.objects.new("CelSun", bpy.data.lights.new("CelSun", "SUN"))
sun.data.energy = 3.0
sun.rotation_euler = (math.radians(50), 0, math.radians(-30))
scene.collection.objects.link(sun)
bpy.context.view_layer.update()
ns["set_light_dir"](sun)
ns["anime_world"](scene)
scene.render.engine = "BLENDER_EEVEE"
scene.view_settings.view_transform = "Standard"
# 髪と服の内側の線（顔は縫い目に線が出るので外す）
ns["freestyle_lines"](scene, [o for o in scene.objects if o.type == "MESH" and not o.data.shape_keys])

for img in bpy.data.images:                 # glTF から入った画像（目など）はファイルに入れておく
    if img.source == "FILE" and not img.packed_file and not os.path.exists(bpy.path.abspath(img.filepath)):
        img.pack()
os.makedirs(os.path.dirname(out), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=out, relative_remap=False)
print("saved", out, [o.name for o in scene.objects])
