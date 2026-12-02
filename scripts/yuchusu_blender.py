"""Blender側: ゆうちゅす（assets/yuchusu/yuchusu.blend）を読み込み、コマごとにポーズを付けて置く。
単体では動かない。name3d_blender.py が exec で読み込む。
前提の変数: scene, YUCHUSU_BLEND, SCRIPTS_DIR（yuchusu_pose.py の場所）

  load_yuchusu()                      … 一度だけ。元のモデルを描画対象外のコレクションに入れ、セルルックにする
  spawn_yuchusu(pose, loc, yaw, ...)  … 複製してポーズを付け、足を床（または座面）に合わせて置く
  clear_yuchusu()                     … 置いた複製を全部消す
"""
import bpy, math, os
from mathutils import Vector

exec(open(SCRIPTS_DIR + "/yuchusu_pose.py", encoding="utf-8").read(), globals())

# 身長（公式設定 162cm）。小道具の世界と同じく 1m = HUMAN_SCALE 単位（ポトケ≒10cm）
YUCHUSU_H = 1.62 * globals().get("HUMAN_SCALE", 10.0)
CEL_TEX = os.path.join(os.path.dirname(YUCHUSU_BLEND), "basecolor_cel.png")   # yuchusu_celtex.py の平塗り
WHO_YUCHUSU = {"ゆうちゅす", "yuchusu", "youchusu", "YOUCHUSU"}
# 写す範囲: focus ごとに（中心の高さ、縦に写す長さ）。身長に対する割合
FOCUS = {"face": (0.855, 0.22), "bust": (0.80, 0.36), "waist": (0.70, 0.58), "full": (0.5, 1.0)}
YU_OUTLINE_W = 0.0018             # 線の太さ（骨の座標で。身長に合わせて約1.65倍になる）
_Y = {}


def _cel_from_texture(src_mat):
    """元のマテリアルのベースカラー画像を使ったセルルック（2階調）。potoke の cel_mat と同じ作り。"""
    img = None
    for n in src_mat.node_tree.nodes:
        if n.type == "TEX_IMAGE" and n.image and "basecolor" in n.image.name.lower():
            img = n.image
    img = img or next((n.image for n in src_mat.node_tree.nodes if n.type == "TEX_IMAGE" and n.image), None)
    if os.path.exists(CEL_TEX):
        img = bpy.data.images.load(CEL_TEX, check_existing=True)
        img.reload()                      # 作り直した平塗りを確実に使う（Blender は同じパスの画像を覚えている）
    m = bpy.data.materials.new("YuchusuCel")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    to_rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].color = (0.74, 0.70, 0.78, 1)    # 影は少し紫寄りに暗く
    ramp.color_ramp.elements[1].position = 0.32
    ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 1.0
    emit = nt.nodes.new("ShaderNodeEmission")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(diff.outputs[0], to_rgb.inputs[0])
    nt.links.new(to_rgb.outputs["Color"], ramp.inputs["Fac"])
    nt.links.new(tex.outputs["Color"], mix.inputs[1])
    nt.links.new(ramp.outputs["Color"], mix.inputs[2])
    nt.links.new(mix.outputs[0], emit.inputs["Color"])
    nt.links.new(emit.outputs[0], out.inputs["Surface"])
    return m


def _outline_mat():
    m = bpy.data.materials.get("YuchusuOutline") or bpy.data.materials.new("YuchusuOutline")
    m.use_nodes = True
    m.use_backface_culling = True     # 表側を消して、裏返しの殻の縁だけを線として見せる
    nt = m.node_tree
    nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.04, 0.03, 0.05, 1)
    nt.links.new(em.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
    return m


def load_yuchusu():
    if _Y:
        return
    with bpy.data.libraries.load(YUCHUSU_BLEND, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n.startswith("Yuchusu")]
    col = bpy.data.collections.new("YuchusuSrc")
    scene.collection.children.link(col)
    arm = next(o for o in dst.objects if o.type == "ARMATURE")
    body = next(o for o in dst.objects if o.type == "MESH")
    for o in (arm, body):
        col.objects.link(o)
    bpy.context.view_layer.layer_collection.children[col.name].exclude = True
    cel = _cel_from_texture(body.data.materials[0])
    body.data.materials.clear()
    body.data.materials.append(cel)
    body.data.materials.append(_outline_mat())
    sol = body.modifiers.new("Outline", "SOLIDIFY")       # 骨で曲げたあとに殻をかぶせる
    sol.thickness = YU_OUTLINE_W
    sol.offset = 1.0
    sol.use_flip_normals = True
    sol.use_rim = False
    sol.material_offset = 1
    noline = os.path.join(os.path.dirname(CEL_TEX), "face_noline.npy")
    if os.path.exists(noline):
        # 表情を付けたとき、目と口のくぼみの縁に線が出ないようにする（yuchusu_faces.py が選んだ頂点）
        import numpy as np
        idx = set(np.load(noline).tolist())
        vg = body.vertex_groups.new(name="FaceLine")
        vg.add([i for i in range(len(body.data.vertices)) if i not in idx], 1.0, "REPLACE")
        vg.add(list(idx), 0.0, "REPLACE")
    reset_pose(arm)
    bpy.context.view_layer.update()
    zs = [0.0] * (len(body.data.vertices) * 3)
    body.data.vertices.foreach_get("co", zs)
    rest_h = max(zs[2::3])                     # 骨の座標での高さ（足元が 0）
    s = YUCHUSU_H / rest_h
    arm.scale = (s, s, s)
    _Y.update(arm=arm, body=body, col=col, spawned=[])
    # 人の大きさに合わせて、床を広げ、カメラの描画距離を伸ばす
    floor_ob = bpy.data.objects.get("Floor")
    if floor_ob and floor_ob.scale.x < 40:
        floor_ob.scale = (40, 40, 1)
    cam_ob = scene.camera
    cam_ob.data.clip_start, cam_ob.data.clip_end = 0.05, max(cam_ob.data.clip_end, 6000)


def _feet_z(arm):
    pb = arm.pose.bones
    return min((arm.matrix_world @ pb[n].head).z for n in ("L_Foot", "R_Foot", "L_ToeBase", "R_ToeBase"))


_NOT_FACES = {"front", "preview", "decal", "noline"}


def face_names():
    """使える表情（yuchusu_faces.py が作った face_<表情>.png）。"""
    d = os.path.dirname(CEL_TEX)
    return sorted(f[5:-4] for f in os.listdir(d) if f.startswith("face_") and f.endswith(".png") and f[5:-4] not in _NOT_FACES)


def _face_mat(face):
    """表情シールのマテリアル。体と同じ2階調の影を付け、透明なところは抜く。"""
    m = _Y.setdefault("face_mats", {}).get(face)
    if m:
        return m
    path = os.path.join(os.path.dirname(CEL_TEX), f"face_{face}.png")
    if not os.path.exists(path):
        print(f"[yuchusu] 表情 {face!r} がありません（使える表情: {', '.join(face_names())}）")
        return None
    m = _cel_from_texture(_Y["body"].data.materials[0])
    m.name = f"YuchusuFace_{face}"
    nt = m.node_tree
    tex = next(n for n in nt.nodes if n.type == "TEX_IMAGE")
    tex.image = bpy.data.images.load(path, check_existing=True)
    tex.image.reload()
    tex.interpolation = "Cubic"
    emit = next(n for n in nt.nodes if n.type == "EMISSION")
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tex.outputs["Alpha"], mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(emit.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    m.blend_method = "BLEND"
    m.shadow_method = "NONE"
    m.show_transparent_back = False
    _Y["face_mats"][face] = m
    return m


def _face_decal(arm, face):
    """顔の前に表情シールを貼る（頭の骨に付けるので、首を曲げてもついてくる）。"""
    mat = _face_mat(face)
    path = os.path.join(os.path.dirname(CEL_TEX), "face_decal.npz")
    if not mat or not os.path.exists(path):
        return None
    me = _Y.get("decal_mesh")
    if me is None:
        import numpy as np
        d = np.load(path)
        me = bpy.data.meshes.new("YuchusuFaceDecal")
        me.from_pydata([tuple(v) for v in d["verts"]], [], [tuple(q) for q in d["quads"].tolist()])
        uvl = me.uv_layers.new()
        uv = d["uv"]
        for loop in me.loops:
            uvl.data[loop.index].uv = tuple(uv[loop.vertex_index])
        for poly in me.polygons:
            poly.use_smooth = True
        if me.polygons[0].normal.y > 0:            # 表（顔の外側＝-Y）を向かせる
            me.flip_normals()
        me.materials.append(None)                  # 表情ごとのマテリアルはオブジェクト側に付ける
        _Y["decal_mesh"] = me
    ob = bpy.data.objects.new(f"YuchusuFace_{face}", me)
    scene.collection.objects.link(ob)
    ob.material_slots[0].link = "OBJECT"
    ob.material_slots[0].material = mat
    ob.parent = arm
    ob.parent_type = "BONE"
    ob.parent_bone = "Head"
    bpy.context.view_layer.update()
    ob.matrix_world = arm.matrix_world.copy()        # 頂点は骨の座標（姿勢を付ける前に合わせる）
    return ob


def spawn_yuchusu(pose="stand", loc=(0, 0, 0), yaw=0.0, extra=None, seat=None, s=1.0, face=None):
    """ポーズを付けた複製を置く。loc は足元。座りポーズで seat（座面の点）があれば、お尻をそこに合わせる。
    face は表情の名前（smile, shock など。face_names() を参照）。"""
    load_yuchusu()
    arm = _Y["arm"].copy()
    arm.data = _Y["arm"].data.copy()
    body = _Y["body"].copy()
    scene.collection.objects.link(arm)
    scene.collection.objects.link(body)
    body.parent = arm
    body.modifiers["Armature"].object = arm
    arm.scale = _Y["arm"].scale * s
    arm.location = (0, 0, 0)
    arm.rotation_euler = (0, 0, math.radians(yaw))
    bpy.context.view_layer.update()
    decal = _face_decal(arm, face) if face else None
    if decal and "FaceLine" in body.vertex_groups:
        body.modifiers["Outline"].vertex_group = "FaceLine"    # 目と口のくぼみの縁の線を消す
    set_pose(arm, pose, extra)
    rest_feet = _Y.setdefault("rest_feet", None)
    if rest_feet is None:
        reset_pose(_Y["arm"])
        _Y["arm"].location = (0, 0, 0)
        bpy.context.view_layer.update()
        rest_feet = _Y["rest_feet"] = _feet_z(_Y["arm"])
    if seat is not None:
        arm.location = Vector(seat) - anchor(arm, "seat")
    else:
        arm.location = Vector(loc) + Vector((0, 0, rest_feet * s - _feet_z(arm)))
    bpy.context.view_layer.update()
    _Y["spawned"] += [arm, body] + ([decal] if decal else [])
    return arm


def yuchusu_marks(cam_ob):
    """置いたゆうちゅすの顔と両手が、画面のどこに写るか（0〜1、左上が原点）。確認用の切り抜きに使う。"""
    from bpy_extras.object_utils import world_to_camera_view
    out = []
    arms = [o for o in _Y.get("spawned", []) if o.type == "ARMATURE"]
    right = cam_ob.matrix_world.to_3x3() @ Vector((1, 0, 0))
    for i, arm in enumerate(arms):
        for key, size in (("face", 0.30), ("hand_r", 0.20), ("hand_l", 0.20)):   # 切り抜く幅（身長に対する割合）
            w = anchor(arm, key)
            p = world_to_camera_view(scene, cam_ob, w)
            q = world_to_camera_view(scene, cam_ob, w + right * size * YUCHUSU_H * 0.5)
            inside = 0 <= p.x <= 1 and 0 <= p.y <= 1 and p.z > 0
            if inside:
                # r: 切り抜きの半径（画面の高さに対する割合）
                r = math.hypot((q.x - p.x) * scene.render.resolution_x / scene.render.resolution_y, q.y - p.y)
                out.append({"who": f"yu{i}", "key": key, "x": round(p.x, 4), "y": round(1 - p.y, 4), "r": round(r, 4)})
    return out


def clear_yuchusu():
    for ob in _Y.get("spawned", []):
        data = ob.data if ob.type == "ARMATURE" else None
        bpy.data.objects.remove(ob, do_unlink=True)
        if data and data.users == 0:
            bpy.data.armatures.remove(data)
    if _Y:
        _Y["spawned"] = []
