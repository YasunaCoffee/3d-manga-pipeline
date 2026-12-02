"""ゆうちゅすの3Dモデル（TripoのUSDZ）を、ポーズを付けられる軽い .blend にする。Blender を裏で動かす。

1. USDZ を読み込む（メッシュとテクスチャ。骨は Blender 3.6 では読めない）
2. yuchusu_extract.py が書いた .npz から、骨（78本）を組み直し、重みを頂点グループに入れる
3. 460万面を Decimate で約26万面に減らす（重みとUVは引き継がれる）。手と指は細かさを残す
4. 身長を YUCHUSU_HEIGHT にそろえ、テクスチャを同梱して保存する

使い方:
  Blender -b --factory-startup -P scripts/yuchusu_build.py -- <model.usdz> <skin.npz> <out.blend>
"""
import bpy, math, sys
import numpy as np
from mathutils import Matrix, Vector

usdz, npz, out = sys.argv[sys.argv.index("--") + 1:][:3]
YUCHUSU_HEIGHT = 1.62        # 身長（公式設定 162cm。読み込み側でもこの値にそろえる）
FACES = 260_000              # 減らしたあとの面数の目安
KEEP = ("Hand", "Thumb", "Index", "Mid", "Ring", "Pinky")   # この骨に付く頂点は減らしにくくする（指が溶けないように）

for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
bpy.ops.wm.usd_import(filepath=usdz)
mesh = next(o for o in bpy.data.objects if o.type == "MESH")
for ob in [o for o in bpy.data.objects if o.type == "EMPTY"]:
    bpy.data.objects.remove(ob, do_unlink=True)
mesh.name = mesh.data.name = "Yuchusu"
mesh.matrix_world = Matrix.Identity(4)

d = np.load(npz)
joints = [str(j) for j in d["joints"]]
names = [j.split("/")[-1] for j in joints]
bind = d["bind"]
assert int(d["n_points"]) == len(mesh.data.vertices), "頂点の数がUSDと合わない"
co = np.empty(len(mesh.data.vertices) * 3, dtype=np.float32)
mesh.data.vertices.foreach_get("co", co)
assert np.allclose(co.reshape(-1, 3)[:16], d["pts_head"], atol=1e-5), "頂点の順番がUSDと合わない"

# --- 骨: 頭（根元）は関節の位置。先は主な子の関節へ向ける（ねじれ用・共有用の補助骨は避ける） ---
arm_data = bpy.data.armatures.new("YuchusuRig")
arm = bpy.data.objects.new("YuchusuRig", arm_data)
bpy.context.scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
heads = [Vector(bind[i][3][:3]) for i in range(len(joints))]
parent_of = {i: (joints.index(joints[i].rsplit("/", 1)[0]) if "/" in joints[i] else None) for i in range(len(joints))}
children = {i: [c for c in range(len(joints)) if parent_of[c] == i] for i in range(len(joints))}
AUX = ("Twist", "ShareBone", "FacialBone", "Eye")
ebs = {}
for i, nm in enumerate(names):
    eb = arm_data.edit_bones.new(nm)
    main = [c for c in children[i] if not any(a in names[c] for a in AUX)
            and (heads[c] - heads[i]).length > 1e-3]
    if nm == "Hip" or nm == "BoneRoot":
        tail = heads[i] + Vector((0, 0, 0.05))
    elif main:
        tail = sum((heads[c] for c in main), Vector()) / len(main)
    else:
        p = parent_of[i]
        dirv = (heads[i] - heads[p]) if p is not None and (heads[i] - heads[p]).length > 1e-4 else Vector((0, 0, 1))
        tail = heads[i] + dirv.normalized() * (0.04 if "Head" in nm else 0.015)
    eb.head, eb.tail = heads[i], tail
    if (eb.tail - eb.head).length < 1e-3:
        eb.tail = eb.head + Vector((0, 0, 0.01))
    ebs[i] = eb
for i, eb in ebs.items():
    if parent_of[i] is not None:
        eb.parent = ebs[parent_of[i]]
bpy.ops.object.mode_set(mode="OBJECT")

# --- 重み: 0.005 刻みにまとめて、頂点グループへまとめて入れる（230万頂点を1つずつ入れると遅い） ---
ji, jw = d["ji"].astype(np.int32), d["jw"]
jw = jw / np.maximum(jw.sum(1, keepdims=True), 1e-8)
q = np.round(jw * 200).astype(np.int32)
for j, nm in enumerate(names):
    rows, cols = np.nonzero((ji == j) & (q > 0))
    if not len(rows):
        continue
    vg = mesh.vertex_groups.new(name=nm)
    w = q[rows, cols]
    order = np.argsort(w, kind="stable")
    rows, w = rows[order], w[order]
    cuts = np.flatnonzero(np.diff(w)) + 1
    for r, ws in zip(np.split(rows, cuts), np.split(w, cuts)):
        vg.add(r.tolist(), float(ws[0]) / 200, "REPLACE")
print("vertex groups:", len(mesh.vertex_groups))

# --- 面を減らす ---
bpy.context.view_layer.objects.active = mesh
mesh.select_set(True)
keep_w = np.zeros(len(ji), dtype=np.float32)
for j, nm in enumerate(names):
    if any(k in nm for k in KEEP):
        keep_w += np.where(ji == j, jw, 0).sum(1)
keep = mesh.vertex_groups.new(name="KeepDetail")
qk = np.round(np.clip(keep_w, 0, 1) * 20).astype(np.int32)
for v in range(1, 21):
    idx = np.flatnonzero(qk == v)
    if len(idx):
        keep.add(idx.tolist(), v / 20, "REPLACE")
dec = mesh.modifiers.new("Decimate", "DECIMATE")
dec.ratio = min(1.0, FACES / len(mesh.data.polygons))
dec.vertex_group = keep.name
dec.invert_vertex_group = True          # 重みが大きい頂点ほど残す
dec.vertex_group_factor = 50.0
bpy.ops.object.modifier_apply(modifier=dec.name)
print("faces after decimate:", len(mesh.data.polygons))
mesh.vertex_groups.remove(mesh.vertex_groups["KeepDetail"])
bpy.ops.object.shade_smooth()

# --- 骨につなぐ・身長をそろえる（足元が原点、正面は -Y） ---
mesh.parent = arm
mod = mesh.modifiers.new("Armature", "ARMATURE")
mod.object = arm
s = YUCHUSU_HEIGHT / max(v.co.z for v in mesh.data.vertices)
arm.scale = (s, s, s)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print("saved", out, "scale", round(s, 3))
