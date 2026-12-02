"""Blender側: Charakuru で作り直したゆうちゅす（assets/charakuru/charakuru_cel.blend）を置く。
yuchusu_blender.py と同じ呼び方（load_yuchusu / spawn_yuchusu / yuchusu_marks / clear_yuchusu）で使える。
単体では動かない。name3d_blender.py が、YUCHUSU_MODEL == "charakuru" のときに exec で読み込む。
前提の変数: scene, CHARAKURU_BLEND, SCRIPTS_DIR

- charakuru_cel.blend は charakuru_cel.py でセルルックにしたもの（作り方は scripts/charakuru_build.py）。
- 骨は VRM の名前（upper_arm.L など）なので、読み込んだあと yuchusu_pose.py の名前（L_Upperarm など）に付け替える。
  頂点グループも一緒に名前が変わるので、ポーズ集（POSES・HANDS・anchor）をそのまま使える。
- 表情は頭のシェイプキー（EA_blink など）。face に FACES の名前か、シェイプキー名を "+" でつないで渡す
  （例 "smile"、"blink_R+happy_mouth"、"brow_sad:0.6"）。
"""
import bpy, math, os
from mathutils import Matrix, Vector

exec(open(SCRIPTS_DIR + "/yuchusu_pose.py", encoding="utf-8").read(), globals())

HUMAN = globals().get("HUMAN_SCALE", 10.0)   # 小道具の世界では 1m = HUMAN_SCALE 単位
_Y = {}

# VRM の骨名 → yuchusu_pose.py の骨名
BONE_MAP = {"hips": "Pelvis", "spine": "Waist", "chest": "Spine01", "upperChest": "Spine02", "neck": "Neck", "head": "Head"}
for _s in ("L", "R"):
    BONE_MAP.update({f"shoulder.{_s}": f"{_s}_Clavicle", f"upper_arm.{_s}": f"{_s}_Upperarm",
                     f"lower_arm.{_s}": f"{_s}_Forearm", f"hand.{_s}": f"{_s}_Hand",
                     f"upper_leg.{_s}": f"{_s}_Thigh", f"lower_leg.{_s}": f"{_s}_Calf",
                     f"foot.{_s}": f"{_s}_Foot", f"toes.{_s}": f"{_s}_ToeBase"})
    for _v, _y in (("index", "Index"), ("middle", "Mid"), ("ring", "Ring"), ("little", "Pinky"), ("thumb", "Thumb")):
        for _k, _p in enumerate(("proximal", "intermediate", "distal"), 1):
            BONE_MAP[f"{_v}_{_p}.{_s}"] = f"{_s}_{_y}{_k}"

# 表情: 名前 → {シェイプキー（EA_ を除いた名前）: 強さ}
FACES = {
    "smile": {"happy_eye": 1.0, "brow_happy": 1.0, "happy_mouth": 1.0},
    "happy": {"blink_smile": 1.0, "brow_happy": 1.0, "happy_mouth": 1.0},
    "wink": {"blink_R": 1.0, "brow_happy": 0.6, "happy_mouth": 1.0},
    "blink": {"blink": 1.0},
    "angry": {"brow_angry": 1.0},
    "sad": {"brow_sad": 1.0},
    "cry": {"blink": 1.0, "brow_sad": 1.0},
    "shock": {"brow_surprised": 1.0},
    "jito": {"blink": 0.45, "brow_angry": 0.35},
    "deadpan": {"blink": 0.4},
    "shy": {"happy_eye": 0.5, "brow_sad": 0.6, "happy_mouth": 0.6},
    "relaxed": {"brow_relaxed": 1.0, "happy_mouth": 0.6},
}

# 座る・しゃがむと太ももがスカートの前を突き抜けるので、前と横のすそを太ももに沿わせて持ち上げる
_SKIRT_LIFT = {"Skirt_F_1": 1.0, "Skirt_LF_1": 0.9, "Skirt_RF_1": 0.9, "Skirt_L_1": 0.5, "Skirt_R_1": 0.5}


def face_names():
    return sorted(FACES)


def _face_values(face):
    if face in FACES:
        return FACES[face]
    vals = {}
    for part in face.split("+"):
        k, _, v = part.partition(":")
        vals[k.strip()] = float(v) if v else 1.0
    return vals


def load_yuchusu():
    if _Y:
        return
    with bpy.data.libraries.load(CHARAKURU_BLEND, link=False) as (src, dst):
        dst.objects = list(src.objects)
    col = bpy.data.collections.new("CharakuruSrc")
    scene.collection.children.link(col)
    arm = next(o for o in dst.objects if o and o.type == "ARMATURE")
    meshes = [o for o in dst.objects if o and o.type == "MESH" and o.parent == arm]
    for o in [arm] + meshes:
        col.objects.link(o)
    for o in dst.objects:                       # 一緒に入ってくるライトなどは使わない
        if o and o not in meshes and o != arm:
            bpy.data.objects.remove(o, do_unlink=True)
    bpy.context.view_layer.layer_collection.children[col.name].exclude = True
    for b in arm.data.bones:                   # 頂点グループも一緒に付け替わる
        if b.name in BONE_MAP:
            b.name = BONE_MAP[b.name]
    reset_pose(arm)
    bpy.context.view_layer.update()
    pb = arm.pose.bones
    head = pb["Head"].head
    crown = head.z + 0.17                      # 頭のてっぺん（うさ耳は入れない）
    global YUCHUSU_H, FOCUS
    YUCHUSU_H = crown * HUMAN
    eye_z = (head.z + 0.05) / crown
    FOCUS = {"face": (eye_z, 0.22), "bust": (eye_z - 0.08, 0.36), "waist": (0.68, 0.58), "full": (0.52, 1.08)}
    feet = min(pb[n].head.z for n in ("L_Foot", "R_Foot", "L_ToeBase", "R_ToeBase"))
    # モデルの中心が原点から少しずれているので、置くときに戻す（腰の真下を足元の点にする）
    center = Vector((pb["Pelvis"].head.x, pb["Pelvis"].head.y, 0))
    arm.scale = (HUMAN, HUMAN, HUMAN)
    # 見た目は charakuru_cel.py の STYLES から選ぶ（CHARAKURU_STYLE: "anime"=線なし／"line"=細い紺の線）。
    # blend を作り直さなくても、ここで線の有無と影を合わせる
    cel = {"CHARAKURU_STYLE": globals().get("CHARAKURU_STYLE")}   # potoke.py の set_light_dir などとぶつからないよう別の名前空間で読む
    exec(open(SCRIPTS_DIR + "/charakuru_cel.py", encoding="utf-8").read(), cel)
    sun_ob = scene.objects.get("Sun") or next((o for o in scene.objects if o.type == "LIGHT"), None)
    if sun_ob:
        cel["set_light_dir"](sun_ob)           # 影の向きをこのシーンの太陽に合わせる
    for ob in meshes:
        if "Outline" in ob.modifiers:
            sol = ob.modifiers["Outline"]
            sol.thickness = cel["OUTLINE_W"]
            sol.show_render = sol.show_viewport = cel["OUTLINE_W"] > 0
        for slot in ob.material_slots:
            m = slot.material
            if m and m.name.split(".")[0].endswith("_Cel") and m.name.split("_Cel")[0] not in cel["NO_SHADOW"]:
                r = next((n for n in m.node_tree.nodes if n.type == "VALTORGB"), None)
                if r:
                    r.color_ramp.elements[0].color = cel["SHADOW"]
                    r.color_ramp.elements[1].position = cel["SHADOW_AT"]
    # 髪と服の内側の線（Freestyle）。顔は縫い目に線が出るので外す。線はこのコレクションの中だけに引く
    lines = cel["freestyle_lines"](scene, []) if cel["LINES"] else None
    _Y.update(arm=arm, meshes=meshes, col=col, spawned=[], center=center, rest_feet=feet, lines=lines)


def _feet_z(arm):
    pb = arm.pose.bones
    return min((arm.matrix_world @ pb[n].head).z for n in ("L_Foot", "R_Foot", "L_ToeBase", "R_ToeBase"))


def _lift_skirt(arm):
    """太ももが前に出ているぶん、前と横のスカートの骨を同じだけ前へ回す。"""
    pb = arm.pose.bones
    down = Vector((0, 0, -1))
    lift = 0.0
    for s in ("L", "R"):
        d = (pb[f"{s}_Thigh"].tail - pb[f"{s}_Thigh"].head).normalized()
        lift = max(lift, math.degrees(down.angle(d)) * (1 if d.y < 0 else 0))
    if lift < 15:
        return
    for name, k in _SKIRT_LIFT.items():
        if name in pb:
            rotate_bone(arm, name, "X", -lift * k * 0.95)


def spawn_yuchusu(pose="stand", loc=(0, 0, 0), yaw=0.0, extra=None, seat=None, s=1.0, face=None):
    """ポーズを付けた複製を置く。loc は足元。座りポーズで seat（座面の点）があれば、お尻をそこに合わせる。"""
    load_yuchusu()
    arm = _Y["arm"].copy()
    arm.data = _Y["arm"].data.copy()
    scene.collection.objects.link(arm)
    parts = []
    for m in _Y["meshes"]:
        ob = m.copy()
        if face and ob.data.shape_keys:        # シェイプキーの値はメッシュごとなので、表情を付けるときは複製する
            ob.data = m.data.copy()
            kb = ob.data.shape_keys.key_blocks
            for k, v in _face_values(face).items():
                key = kb.get("EA_" + k) or kb.get(k)
                if key:
                    key.value = v
                else:
                    print(f"[charakuru] 表情のシェイプキー {k!r} がありません（使える表情: {', '.join(face_names())}）")
        scene.collection.objects.link(ob)
        if _Y["lines"] and not ob.data.shape_keys:    # 頭（シェイプキー付き）以外に線を引く
            _Y["lines"].objects.link(ob)
        ob.parent = arm
        ob.modifiers["Armature"].object = arm
        parts.append(ob)
    arm.scale = _Y["arm"].scale * s
    arm.location = (0, 0, 0)
    arm.rotation_mode = "XYZ"        # glTF から入った骨は QUATERNION で、rotation_euler が効かない（向きが無視されていた）
    arm.rotation_euler = (0, 0, math.radians(yaw))
    bpy.context.view_layer.update()
    set_pose(arm, pose, extra)
    _lift_skirt(arm)
    if seat is not None:
        arm.location = Vector(seat) - anchor(arm, "seat")
    else:
        off = Matrix.Rotation(math.radians(yaw), 3, "Z") @ (_Y["center"] * HUMAN * s)
        arm.location = Vector(loc) - off + Vector((0, 0, _Y["rest_feet"] * HUMAN * s - _feet_z(arm)))
    bpy.context.view_layer.update()
    _Y["spawned"] += [arm] + parts
    return arm


def yuchusu_marks(cam_ob):
    """置いたゆうちゅすの顔と両手が、画面のどこに写るか（0〜1、左上が原点）。確認用の切り抜きに使う。"""
    from bpy_extras.object_utils import world_to_camera_view
    out = []
    arms = [o for o in _Y.get("spawned", []) if o.type == "ARMATURE"]
    right = cam_ob.matrix_world.to_3x3() @ Vector((1, 0, 0))
    for i, arm in enumerate(arms):
        for key, size in (("face", 0.30), ("hand_r", 0.20), ("hand_l", 0.20)):
            w = anchor(arm, key)
            p = world_to_camera_view(scene, cam_ob, w)
            q = world_to_camera_view(scene, cam_ob, w + right * size * YUCHUSU_H * 0.5)
            if 0 <= p.x <= 1 and 0 <= p.y <= 1 and p.z > 0:
                r = math.hypot((q.x - p.x) * scene.render.resolution_x / scene.render.resolution_y, q.y - p.y)
                out.append({"who": f"yu{i}", "key": key, "x": round(p.x, 4), "y": round(1 - p.y, 4), "r": round(r, 4)})
    return out


def clear_yuchusu():
    for ob in _Y.get("spawned", []):
        data = ob.data
        bpy.data.objects.remove(ob, do_unlink=True)
        if data and data.users == 0:
            if isinstance(data, bpy.types.Armature):
                bpy.data.armatures.remove(data)
            elif isinstance(data, bpy.types.Mesh):
                bpy.data.meshes.remove(data)
    if _Y:
        _Y["spawned"] = []


load_yuchusu()   # 読み込んだらすぐ用意する（name3d_blender.py は spawn の前に YUCHUSU_H と FOCUS を使う）
