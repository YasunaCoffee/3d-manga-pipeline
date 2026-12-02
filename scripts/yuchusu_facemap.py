"""Blender を裏で動かし、ゆうちゅすの顔の「正面の絵の座標 ↔ テクスチャの座標」の対応を書き出す。
目や口はテクスチャに描かれていて形（頂点）がないので、表情は顔のテクスチャを描き替えて作る。
その下ごしらえとして、顔の三角形ごとに、正面から見た位置・奥行き・UV を保存する。
yuchusu_faces.py がこれを使い、正面の絵に描いた目や口をテクスチャへ貼り込む。

使い方:
  Blender -b --factory-startup -P scripts/yuchusu_facemap.py -- assets/yuchusu
出力: <dir>/facemap.npz（tv は元のメッシュの頂点番号。目と口のまわりの輪郭線を消すのに使う） と <dir>/face_front.png（正面の顔。表情の部品の位置合わせ用）
"""
import bpy, math, os, sys
import numpy as np
from mathutils import Vector

OUT = sys.argv[sys.argv.index("--") + 1]
SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
YUCHUSU_BLEND = os.path.join(OUT, "yuchusu.blend")
HUMAN_SCALE = 10.0
SCALE = 3.2        # 正面の絵に写す幅（単位）。顔全体と前髪が入る
S = 2048           # 正面の絵の大きさ（px）

scene = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
exec(open(os.path.join(SCRIPTS_DIR, "yuchusu_blender.py"), encoding="utf-8").read())

cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
scene.collection.objects.link(cam)
scene.camera = cam
arm = spawn_yuchusu("tpose", (0, 0, 0), 0)
face = anchor(arm, "face")
body = next(o for o in _Y["spawned"] if o.type == "MESH")
body.modifiers["Outline"].show_render = False

cam.data.type = "ORTHO"
cam.data.ortho_scale = SCALE
cam.location = face + Vector((0, -20, 0))       # 顔は -Y を向いている
cam.rotation_euler = (math.pi / 2, 0, 0)
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = scene.render.resolution_y = S
scene.world = bpy.data.worlds.new("W")
scene.world.color = (1, 1, 1)
scene.view_settings.view_transform = "Standard"
scene.render.filepath = os.path.join(OUT, "face_front.png")
bpy.ops.render.render(write_still=True)

dg = bpy.context.evaluated_depsgraph_get()
me = body.evaluated_get(dg).to_mesh()
me.calc_loop_triangles()
nv = len(me.vertices)
co = np.zeros(nv * 3)
me.vertices.foreach_get("co", co)
co = np.c_[co.reshape(-1, 3), np.ones(nv)] @ np.array(body.matrix_world).T
co = co[:, :3]
nt = len(me.loop_triangles)
tv = np.zeros(nt * 3, int)
me.loop_triangles.foreach_get("vertices", tv)
tl = np.zeros(nt * 3, int)
me.loop_triangles.foreach_get("loops", tl)
uv = np.zeros(len(me.loops) * 2)
me.uv_layers.active.data.foreach_get("uv", uv)
P = co[tv.reshape(-1, 3)]
nrm = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
c = P.mean(1)
f = np.array(face[:])
# 顔の前半分の三角形（目のくぼみの内壁のように横を向いた面も入れる）
keep = (np.abs(c[:, 0] - f[0]) < SCALE / 2) & (np.abs(c[:, 2] - f[2]) < SCALE / 2) & (nrm[:, 1] < 0.9) & (c[:, 1] < f[1] + 0.5)
px = ((P[..., 0] - f[0]) / SCALE + 0.5) * S
py = ((f[2] - P[..., 2]) / SCALE + 0.5) * S
# 顔の前半分の頂点（向きに関係なく。まつ毛の裏側なども輪郭線を消す対象にする）
vx = ((co[:, 0] - f[0]) / SCALE + 0.5) * S
vy = ((f[2] - co[:, 2]) / SCALE + 0.5) * S
vsel = np.nonzero((np.abs(vx - S / 2) < S / 2) & (np.abs(vy - S / 2) < S / 2) & (co[:, 1] < f[1] + 0.5))[0]
vsel = vsel[vsel < len(body.data.vertices)]           # 線の殻（Solidify が足した頂点）は除く
np.savez(os.path.join(OUT, "facemap.npz"), xy=np.stack([px, py], -1)[keep], depth=P[keep][..., 1],
         uv=uv.reshape(-1, 2)[tl.reshape(-1, 3)][keep], tv=tv.reshape(-1, 3)[keep], S=S,
         vid=vsel, vxy=np.stack([vx, vy], -1)[vsel], vdepth=co[vsel, 1],
         face=f, SCALE=SCALE, arm_inv=np.array(arm.matrix_world.inverted()))
print("facemap", int(keep.sum()), "triangles")
