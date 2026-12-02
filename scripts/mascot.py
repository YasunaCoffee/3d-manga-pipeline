"""オリジナルのマスコット「たねまる」（ミント色の種の妖精、頭に双葉）を作って描画する。
丸い頭と小さな体、顔パーツを頭の表面に貼る作り方、Freestyle の輪郭線を試すためのもの。
使い方: python3 scripts/bl_send.py scripts/mascot.py
"""
import bpy, math, os
from mathutils import Vector

OUT = "/Users/yasunamiura/dev/3d-manga-pipeline/renders/mascot.png"

# --- シーンを空にする ---
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
for m in list(bpy.data.meshes):
    bpy.data.meshes.remove(m)

scene = bpy.context.scene


def mat(name, rgb, rough=0.6, emit=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")  # 日本語UI対策: 型で探す
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = rough
    if emit:
        bsdf.inputs["Emission"].default_value = (*rgb, 1)
        bsdf.inputs["Emission Strength"].default_value = emit
    return m


M_BODY = mat("Mint", (0.62, 0.90, 0.78))
M_BELLY = mat("Cream", (0.98, 0.95, 0.85))
M_EYE = mat("Eye", (0.02, 0.02, 0.03), rough=0.2)
M_HI = mat("Highlight", (1, 1, 1), emit=2.0)
M_CHEEK = mat("Cheek", (1.0, 0.55, 0.55), emit=0.3)
M_LEAF = mat("Leaf", (0.25, 0.62, 0.25))
M_STEM = mat("Stem", (0.35, 0.50, 0.22))
M_FLOOR = mat("Floor", (0.85, 0.85, 0.82), rough=0.9)


def blob(name, loc, scale, m, rot=(0, 0, 0), segs=48):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=segs // 2, location=loc)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = scale
    ob.rotation_euler = [math.radians(a) for a in rot]
    bpy.ops.object.shade_smooth()
    ob.data.materials.append(m)
    return ob


# --- 頭と体 ---
HEAD_C = Vector((0, 0, 0.82))
HEAD_R = Vector((0.52, 0.47, 0.46))
blob("Head", HEAD_C, HEAD_R, M_BODY)
blob("Body", (0, 0, 0.34), (0.32, 0.29, 0.33), M_BODY)
blob("Belly", (0, -0.2, 0.3), (0.2, 0.1, 0.2), M_BELLY)


def on_head(x, z, inset=0.0):
    """頭(楕円体)の正面側で (x, z) にあたる表面の点と、法線に合わせた Z 回転(度)を返す。"""
    dx, dz = x / HEAD_R.x, (z - HEAD_C.z) / HEAD_R.z
    y = -HEAD_R.y * math.sqrt(max(0.0, 1 - dx * dx - dz * dz))
    n = Vector((x / HEAD_R.x ** 2, y / HEAD_R.y ** 2, (z - HEAD_C.z) / HEAD_R.z ** 2)).normalized()
    p = Vector((x, y, z)) - n * inset
    rz = math.degrees(math.atan2(n.x, -n.y))
    rx = -math.degrees(math.asin(max(-1, min(1, n.z))))
    return p, (rx, 0, rz)


# --- 顔: たて長の目、ハイライト、ほっぺ、口 ---
for s in (-1, 1):
    p, r = on_head(0.16 * s, 0.80, inset=0.012)
    blob(f"Eye_{'LR'[s > 0]}", p, (0.045, 0.025, 0.075), M_EYE, rot=r, segs=32)
    p, r = on_head(0.16 * s + 0.015, 0.835, inset=-0.012)
    blob(f"EyeHi_{'LR'[s > 0]}", p, (0.016, 0.01, 0.022), M_HI, rot=r, segs=16)
    p, r = on_head(0.30 * s, 0.70, inset=0.004)
    blob(f"Cheek_{'LR'[s > 0]}", p, (0.075, 0.012, 0.04), M_CHEEK, rot=r, segs=32)

p, r = on_head(0.0, 0.70, inset=0.004)
blob("Mouth", p, (0.035, 0.01, 0.018), M_EYE, rot=r, segs=24)

# --- 頭の上の双葉 ---
blob("Stem", (0, 0, 1.30), (0.025, 0.025, 0.06), M_STEM)
for s in (-1, 1):
    blob(f"Leaf_{'LR'[s > 0]}", (0.11 * s, 0, 1.37), (0.12, 0.035, 0.05), M_LEAF, rot=(0, -25 * s, 0))

# --- 手足としっぽ ---
for s in (-1, 1):
    blob(f"Arm_{'LR'[s > 0]}", (0.31 * s, -0.06, 0.40), (0.075, 0.075, 0.12), M_BODY, rot=(0, 30 * s, 0))
    blob(f"Foot_{'LR'[s > 0]}", (0.14 * s, -0.06, 0.06), (0.1, 0.12, 0.06), M_BODY)
blob("Tail", (0, 0.29, 0.25), (0.07, 0.07, 0.07), M_BODY)

# --- 床 ---
bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, 0))
bpy.context.active_object.data.materials.append(M_FLOOR)

# --- カメラとライト ---
target = bpy.data.objects.new("CamTarget", None)
target.location = (0, 0, 0.62)
scene.collection.objects.link(target)
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
cam.location = (1.1, -3.3, 1.15)
cam.data.lens = 60
scene.collection.objects.link(cam)
tc = cam.constraints.new("TRACK_TO")
tc.target, tc.track_axis, tc.up_axis = target, "TRACK_NEGATIVE_Z", "UP_Y"
scene.camera = cam

sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 3.0
sun.rotation_euler = (math.radians(40), 0, math.radians(30))
scene.collection.objects.link(sun)
world = scene.world or bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs[0].default_value = (0.9, 0.93, 0.95, 1)
bg.inputs[1].default_value = 0.8

# --- 漫画っぽい輪郭線 (Freestyle) ---
scene.render.use_freestyle = True
scene.render.line_thickness_mode = "ABSOLUTE"
scene.render.line_thickness = 2.0
ls = scene.view_layers[0].freestyle_settings.linesets
if ls:
    ls[0].select_by_visibility = True
    ls[0].linestyle.color = (0.1, 0.1, 0.12)

# --- 描画 ---
scene.render.engine = "BLENDER_EEVEE"
scene.eevee.use_soft_shadows = True
scene.render.resolution_x = scene.render.resolution_y = 1024
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
os.makedirs(os.path.dirname(OUT), exist_ok=True)
scene.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("rendered", OUT, os.path.getsize(OUT))
