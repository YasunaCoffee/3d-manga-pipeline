"""ユーザーのオリジナルキャラ「ポトケ」を、手描きの絵をもとに立体にして描画する。
下ぶくれの丸い体、頭のもこもこ、点の目、三角のくちばし、体をななめに横切る線、肩の小さなこぶ、足。
使い方: python3 scripts/bl_send.py scripts/potoke.py
"""
import bpy, bmesh, math, os
from mathutils import Vector

OUT = "/Users/yasunamiura/dev/3d-manga-pipeline/renders/potoke.png"

for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
for m in list(bpy.data.meshes):
    bpy.data.meshes.remove(m)
for c in list(bpy.data.curves):
    bpy.data.curves.remove(c)

scene = bpy.context.scene
INK = bpy.data.collections.get("Ink") or bpy.data.collections.new("Ink")
if INK.name not in scene.collection.children:
    scene.collection.children.link(INK)


def mat(name, rgb, rough=0.7, emit=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")  # 日本語UI対策
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Emission"].default_value = (*rgb, 1)
    bsdf.inputs["Emission Strength"].default_value = emit
    if "Specular" in bsdf.inputs:
        bsdf.inputs["Specular"].default_value = 0.0 if rgb[0] < 0.1 else 0.3
    return m


def cel_mat(name, lit, shade, edge=0.45, hi=None, hi_size=0.97):
    """セルルック: Diffuse → Shader to RGB → ColorRamp(CONSTANT) の2階調。Eevee専用。
    hi を渡すと、くっきりしたハイライトを重ねる。
    ハイライトは 法線・ハーフベクトル(光の向き+視線)の内積が hi_size を超えたところ。
    光の向きは "LightDir" ノードに入れる（太陽を置いたあと set_light_dir で設定）。"""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    to_rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    emit = nt.nodes.new("ShaderNodeEmission")      # 色をそのまま出す（ライトで二重に暗くしない）
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*shade, 1)
    ramp.color_ramp.elements[1].position = edge
    ramp.color_ramp.elements[1].color = (*lit, 1)
    nt.links.new(diff.outputs[0], to_rgb.inputs[0])
    nt.links.new(to_rgb.outputs["Color"], ramp.inputs["Fac"])
    for i, n in enumerate((diff, to_rgb, ramp, emit, out)):
        n.location = (i * 250, 0)
    if hi is None:
        nt.links.new(ramp.outputs["Color"], emit.inputs["Color"])
    else:
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        ldir = nt.nodes.new("ShaderNodeCombineXYZ")
        ldir.name = ldir.label = "LightDir"
        half = nt.nodes.new("ShaderNodeVectorMath")
        half.operation = "ADD"
        hnorm = nt.nodes.new("ShaderNodeVectorMath")
        hnorm.operation = "NORMALIZE"
        dot = nt.nodes.new("ShaderNodeVectorMath")
        dot.operation = "DOT_PRODUCT"
        hramp = nt.nodes.new("ShaderNodeValToRGB")
        hramp.color_ramp.interpolation = "CONSTANT"
        hramp.color_ramp.elements[0].color = (0, 0, 0, 1)
        hramp.color_ramp.elements[1].position = hi_size
        hramp.color_ramp.elements[1].color = (1, 1, 1, 1)
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        a_in = next(i for i in mix.inputs if i.name == "A" and i.type == "RGBA")
        b_in = next(i for i in mix.inputs if i.name == "B" and i.type == "RGBA")
        res = next(o for o in mix.outputs if o.type == "RGBA")
        b_in.default_value = (*hi, 1)
        nt.links.new(ldir.outputs[0], half.inputs[0])
        nt.links.new(geo.outputs["Incoming"], half.inputs[1])
        nt.links.new(half.outputs["Vector"], hnorm.inputs[0])
        nt.links.new(geo.outputs["Normal"], dot.inputs[0])
        nt.links.new(hnorm.outputs["Vector"], dot.inputs[1])
        nt.links.new(dot.outputs["Value"], hramp.inputs["Fac"])
        nt.links.new(hramp.outputs["Color"], mix.inputs["Factor"])
        nt.links.new(ramp.outputs["Color"], a_in)
        nt.links.new(res, emit.inputs["Color"])
        for n, (x, y) in {geo: (0, -300), ldir: (0, -500), half: (250, -400), hnorm: (450, -400),
                          dot: (650, -350), hramp: (850, -350), mix: (1100, -150)}.items():
            n.location = (x, y)
        emit.location, out.location = (1300, 0), (1500, 0)
    nt.links.new(emit.outputs[0], out.inputs["Surface"])
    return m


def set_light_dir(light_ob):
    """太陽の向き（光が来る方向）を、ハイライト付きセルマテリアルの LightDir に入れる。"""
    d = (light_ob.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
    for m in bpy.data.materials:
        if m.use_nodes and "LightDir" in m.node_tree.nodes:
            n = m.node_tree.nodes["LightDir"]
            n.inputs[0].default_value, n.inputs[1].default_value, n.inputs[2].default_value = d


M_WHITE = cel_mat("PotokeWhite", lit=(0.94, 0.94, 0.93), shade=(0.78, 0.79, 0.85), edge=0.9,
                  hi=(1.0, 1.0, 1.0), hi_size=0.97)
M_INK = mat("Ink", (0.0, 0.0, 0.0), rough=1.0)
M_FLOOR = mat("Floor", (0.93, 0.93, 0.91), rough=0.9)


def sphere(name, loc, scale, m, rot=(0, 0, 0), segs=48):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=segs // 2, location=loc)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = scale
    ob.rotation_euler = [math.radians(a) for a in rot]
    bpy.ops.object.shade_smooth()
    ob.data.materials.append(m)
    return ob


# --- 体: 下ぶくれの丸 ---
BODY_C = Vector((0, 0, 0.48))
body = sphere("Body", BODY_C, (1, 1, 1), M_WHITE, segs=64)
bm = bmesh.new()
bm.from_mesh(body.data)
for v in bm.verts:
    x, y, z = v.co
    t = 0.24 * (-z)                      # 下ほど広く、上ほどすぼまる
    z2 = max(z, -0.9)                    # 底を少し平たく
    v.co = Vector((x * 0.53 * (1 + t), y * 0.50 * (1 + 0.8 * t), z2 * 0.53 + 0.0))
bm.to_mesh(body.data)
bm.free()

# --- 頭のもこもこ ---
for i, (x, z, r) in enumerate([(-0.11, 0.99, 0.06), (-0.04, 1.03, 0.07), (0.04, 1.035, 0.07),
                               (0.11, 0.995, 0.06), (0.0, 0.98, 0.065)]):
    sphere(f"Tuft_{i}", (x, -0.03, z), (r, r * 0.9, r * 0.8), M_WHITE, segs=24)
for i, (y, z, r) in enumerate([(-0.11, 0.975, 0.055), (0.06, 0.985, 0.06), (0.12, 0.965, 0.05)]):
    sphere(f"TuftFB_{i}", (0, y, z), (r * 0.9, r, r * 0.8), M_WHITE, segs=24)

bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()


def hit(x, z):
    """正面から (x, z) に向けて光線を飛ばし、体の表面の点と法線を返す。"""
    ok, loc, nrm, *_ = scene.ray_cast(dg, Vector((x, -3, z)), Vector((0, 1, 0)))
    if not ok:
        raise RuntimeError(f"no hit at {x}, {z}")
    return loc, nrm


def hit_from(origin, direction):
    ok, loc, nrm, *_ = scene.ray_cast(dg, Vector(origin), Vector(direction).normalized())
    if not ok:
        raise RuntimeError(f"no hit from {origin}")
    return loc, nrm


# --- 輪郭の上の小さなこぶ（肩と足、三面図の4つの丸）としっぽ ---
for s in (-1, 1):
    p, n = hit_from((3 * s, -0.05, 0.74), (-s, 0, 0))
    sphere(f"Bump_{'LR'[s > 0]}", p - n * 0.015, (0.042, 0.042, 0.042), M_WHITE, segs=24)
    p, n = hit_from((3 * s, -0.10, 0.10), (-s, 0, 0))
    sphere(f"Foot_{'LR'[s > 0]}", p - n * 0.01, (0.055, 0.06, 0.05), M_WHITE, segs=24)
p, n = hit_from((0, 3, 0.16), (0, -1, 0))
sphere("Tail", p + n * 0.02, (0.04, 0.05, 0.055), M_WHITE, segs=24)


def face_rot(n):
    """局所 -Y を法線 n に向ける回転(度)。"""
    rz = math.degrees(math.atan2(n.x, -n.y))
    rx = -math.degrees(math.asin(max(-1, min(1, n.z))))
    return (rx, 0, rz)


# --- 目とくちばし ---
for s in (-1, 1):
    p, n = hit(0.19 * s, 0.66)
    eye = sphere(f"Eye_{'LR'[s > 0]}", p - n * 0.01, (0.03, 0.02, 0.032), M_INK, rot=face_rot(n), segs=24)
    for c in list(eye.users_collection):
        c.objects.unlink(eye)
    INK.objects.link(eye)

p, n = hit(0.0, 0.62)
bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=0.055, depth=0.05, location=p + n * 0.012)
beak = bpy.context.active_object
beak.name = "Beak"
beak.rotation_euler = [math.radians(a) for a in face_rot(n)]
beak.rotation_euler.x += math.radians(90)    # 先を前に向ける
beak.rotation_euler.y += math.radians(180)   # 三角の頂点を下に
beak.data.materials.append(M_WHITE)


# --- 線: 体をななめに横切る線と、わきの短い線 ---
def ink_line(name, pts2d, width=0.009, pts=None):
    if pts is None:
        pts = []
        for x, z in pts2d:
            p, n = hit(x, z)
            pts.append(p + n * 0.004)
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = width
    cu.bevel_resolution = 2
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for pt, co in zip(sp.points, pts):
        pt.co = (*co, 1)
    ob = bpy.data.objects.new(name, cu)
    ob.data.materials.append(M_INK)
    INK.objects.link(ob)
    return ob


N = 24
diag = []
for i in range(N + 1):
    u = i / N
    x = -0.32 + 0.66 * u
    z = 0.18 + 0.32 * u - 0.06 * math.sin(math.pi * u)   # 少したわんだ線
    diag.append((x, z))
ink_line("Sash", diag)
for s in (-1, 1):
    pts = []
    for i in range(9):
        u = i / 8
        y = -0.10 + 0.24 * u ** 1.6          # 前から後ろへ
        z = 0.46 - 0.20 * math.sin(u * math.pi / 2)   # 下がってから横に流れる
        p, n = hit_from((3 * s, y, z), (-s, 0, 0))
        pts.append(p + n * 0.004)
    ink_line(f"Side_{'LR'[s > 0]}", None, width=0.008, pts=pts)

# --- アウトライン: PotokeWhite のパーツに裏返しの殻（Solidify + 裏面カリング）をかぶせる ---
OUTLINE_W = 0.022          # 線の太さ（メートル）
M_OUTLINE = bpy.data.materials.get("PotokeOutline") or bpy.data.materials.new("PotokeOutline")
M_OUTLINE.use_nodes = True
M_OUTLINE.use_backface_culling = True     # 表側（体の内側を向く面）を消し、裏側だけ見せる
_nt = M_OUTLINE.node_tree
_nt.nodes.clear()
_em = _nt.nodes.new("ShaderNodeEmission")
_em.inputs["Color"].default_value = (0.02, 0.02, 0.02, 1)
_nt.links.new(_em.outputs[0], _nt.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])

for ob in [o for o in scene.objects if o.type == "MESH" and M_WHITE.name in [m.name for m in o.data.materials if m]]:
    # 拡大縮小を適用しておく（しないと線の太さがパーツごとに変わる）
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.data.materials.append(M_OUTLINE)
    mod = ob.modifiers.new("Outline", "SOLIDIFY")
    mod.thickness = OUTLINE_W if ob.name == "Body" else OUTLINE_W * (0.5 if ob.name == "Beak" else 0.8)
    mod.offset = 1.0
    mod.use_flip_normals = True
    mod.use_even_offset = True
    mod.use_rim = False
    mod.material_offset = len(ob.data.materials) - 1

# --- 床 ---
bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, 0))
floor = bpy.context.active_object
floor.name = "Floor"
floor.data.materials.append(M_FLOOR)

# --- カメラとライト ---
target = bpy.data.objects.new("CamTarget", None)
target.location = (0, 0, 0.55)
scene.collection.objects.link(target)
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
cam.location = (0.35, -3.4, 0.8)
cam.data.lens = 55
scene.collection.objects.link(cam)
tc = cam.constraints.new("TRACK_TO")
tc.target, tc.track_axis, tc.up_axis = target, "TRACK_NEGATIVE_Z", "UP_Y"
scene.camera = cam

sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 2.5
sun.rotation_euler = (math.radians(40), 0, math.radians(25))
scene.collection.objects.link(sun)
bpy.context.view_layer.update()
set_light_dir(sun)
world = scene.world or bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs[0].default_value = (1, 1, 1, 1)
bg.inputs[1].default_value = 0.9

# --- 手描きっぽい太めの輪郭線 ---
scene.render.use_freestyle = False   # 線はアウトライン（殻）で描くので切る
scene.render.line_thickness_mode = "ABSOLUTE"
scene.render.line_thickness = 3.0
ls = scene.view_layers[0].freestyle_settings.linesets
if ls:
    ls[0].select_by_visibility = True
    ls[0].select_by_collection = True
    ls[0].collection = INK
    ls[0].collection_negation = "EXCLUSIVE"
    ls[0].linestyle.color = (0.03, 0.03, 0.03)

scene.render.engine = "BLENDER_EEVEE"
scene.view_settings.view_transform = "Standard"   # セルの色をそのまま出す（Filmicだと灰色っぽくなる）
scene.eevee.use_soft_shadows = True
scene.render.resolution_x = scene.render.resolution_y = 1024
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
# POTOKE_ONLY_BUILD=True を先に定義して流すと、組み立てだけして描画しない（name3d から部品として使う）
if not globals().get("POTOKE_ONLY_BUILD"):
  os.makedirs(os.path.dirname(OUT), exist_ok=True)
  VIEWS = {"": (0.35, -3.4, 0.9), "_side": (3.4, 0.0, 0.9), "_back": (0.0, 3.4, 0.9)}
  for suffix, loc in VIEWS.items():
    cam.location = loc
    path = OUT.replace(".png", f"{suffix}.png")
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("rendered", path, os.path.getsize(path))
