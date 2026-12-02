# テスト用シーン: 既定の立方体を消し、ローポリ人型(アーマチュア付き)とカメラを置いて1枚レンダリングする。
# Blender 3.6 で確認。MCPの execute_blender_code / scripts/bl_send.py から実行する。
import bpy, math, os
from mathutils import Vector

OUT = "/Users/yasunamiura/dev/3d-manga-pipeline/renders/test_pose.png"

# 1) 既定の立方体と、前回の実行で作ったものを消す
for name in ["Cube", "Mannequin_Rig", "Ground", "TestCam"]:
    ob = bpy.data.objects.get(name)
    if ob:
        bpy.data.objects.remove(ob, do_unlink=True)
for ob in list(bpy.data.objects):
    if ob.name.startswith("MQ_"):
        bpy.data.objects.remove(ob, do_unlink=True)

col = bpy.context.scene.collection

# 2) アーマチュア (身長 約1.7m)
arm_data = bpy.data.armatures.new("Mannequin_Rig")
rig = bpy.data.objects.new("Mannequin_Rig", arm_data)
col.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")
B = {}
def bone(name, head, tail, parent=None):
    b = arm_data.edit_bones.new(name)
    b.head, b.tail = Vector(head), Vector(tail)
    if parent:
        b.parent = B[parent]
        b.use_connect = False
    B[name] = b
bone("hips", (0, 0, 0.95), (0, 0, 1.05))
bone("spine", (0, 0, 1.05), (0, 0, 1.45), "hips")
bone("head", (0, 0, 1.47), (0, 0, 1.72), "spine")
for s, x in (("L", 1), ("R", -1)):
    bone(f"upper_arm.{s}", (0.20*x, 0, 1.42), (0.47*x, 0, 1.42), "spine")
    bone(f"forearm.{s}", (0.47*x, 0, 1.42), (0.72*x, 0, 1.42), f"upper_arm.{s}")
    bone(f"thigh.{s}", (0.10*x, 0, 0.95), (0.10*x, 0, 0.50), "hips")
    bone(f"shin.{s}", (0.10*x, 0, 0.50), (0.10*x, 0, 0.02), f"thigh.{s}")
bpy.ops.object.mode_set(mode="OBJECT")

# 3) ボーンごとにローポリのパーツを作り、ボーンにペアレント
mat = bpy.data.materials.get("MQ_Mat") or bpy.data.materials.new("MQ_Mat")
mat.diffuse_color = (0.85, 0.82, 0.78, 1)
mat.use_nodes = True
# 日本語UIだとノード名が「プリンシプルBSDF」に訳されるので、名前でなく型で探す
bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
bsdf.inputs[0].default_value = (0.85, 0.82, 0.78, 1)

def part(bone_name, radius, kind="cyl"):
    bd = arm_data.bones[bone_name]
    head, tail = rig.matrix_world @ bd.head_local, rig.matrix_world @ bd.tail_local
    mid, length = (head + tail) / 2, (tail - head).length
    if kind == "sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=radius, location=mid)
    else:
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=radius, depth=length, location=mid)
        ob = bpy.context.object
        ob.rotation_mode = "QUATERNION"
        ob.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(tail - head)
    ob = bpy.context.object
    ob.name = f"MQ_{bone_name}"
    ob.data.materials.append(mat)
    bpy.context.view_layer.update()
    mw = ob.matrix_world.copy()
    ob.parent, ob.parent_type, ob.parent_bone = rig, "BONE", bone_name
    bpy.context.view_layer.update()
    ob.matrix_world = mw
    return ob

part("hips", 0.16)
part("spine", 0.17)
part("head", 0.12, "sphere")
for s in ("L", "R"):
    part(f"upper_arm.{s}", 0.05); part(f"forearm.{s}", 0.045)
    part(f"thigh.{s}", 0.07); part(f"shin.{s}", 0.055)

# 4) ポーズ: 右手を上げて手を振る、左手は下ろす、左足を一歩前へ、顔を少しカメラへ
#    ボーンのローカル軸はロール次第で分かりにくいので、アーマチュア空間の軸で回す（親→子の順）。
#    キャラは -Y 方向（カメラ側）を向いている。
from mathutils import Matrix
pb = rig.pose.bones
def rot(name, axis, deg):
    p = pb[name]
    bpy.context.view_layer.update()
    head = p.head.copy()
    R = Matrix.Translation(head) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-head)
    p.matrix = R @ p.matrix
rot("spine", "Y", -4)
rot("head", "Z", 15)
rot("upper_arm.R", "Y", 60)   # 右腕を上げる
rot("forearm.R", "Y", 60)     # 肘を曲げて手を振る
rot("upper_arm.L", "Y", 70)   # 左腕を下ろす
rot("forearm.L", "X", -20)    # 左肘を少し前へ
rot("thigh.L", "X", -20)      # 左足を前へ
rot("shin.L", "X", 15)
bpy.context.view_layer.update()

# 5) 床・カメラ・ライト
bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0, 0))
bpy.context.object.name = "Ground"
cam_data = bpy.data.cameras.new("TestCam"); cam_data.lens = 50
cam = bpy.data.objects.new("TestCam", cam_data); col.objects.link(cam)
cam.location = (1.0, -4.0, 1.3)
direction = Vector((0, 0, 0.95)) - cam.location
cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
scene = bpy.context.scene
scene.camera = cam
light = next((o for o in bpy.data.objects if o.type == "LIGHT"), None)
if light:
    light.data.energy = 1000

# 6) レンダリング (Eevee, 1024x1024)
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = scene.render.resolution_y = 1024
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
os.makedirs(os.path.dirname(OUT), exist_ok=True)
scene.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("rendered", OUT, os.path.getsize(OUT))
