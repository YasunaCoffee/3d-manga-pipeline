"""ゆうちゅすのポーズ集（Blender側）。yuchusu.blend の YuchusuRig に使う。
単体では動かない。name3d_blender.py などが exec で読み込み、set_pose(arm, "wave") のように呼ぶ。

回転はすべて「骨の付け根を中心に、リグの座標で回す」と書く（子の骨もいっしょに回る）。
リグの座標: +X = ゆうちゅすの左手側、-Y = 正面、+Z = 上。角度は度。
"""
import bpy, math
from mathutils import Matrix, Vector

_AX = {"X": Vector((1, 0, 0)), "Y": Vector((0, 1, 0)), "Z": Vector((0, 0, 1))}

# 腕は「骨の向き」で書く: ("aim", 骨, (x, y, z))。左右対称のものは mirror() で反対側を作る
def mirror(entries):
    out = []
    for e in entries:
        if e[0] == "aim" and e[1][:2] in ("L_", "R_"):
            other = ("R_" if e[1][:2] == "L_" else "L_") + e[1][2:]
            out.append(("aim", other, (-e[2][0], e[2][1], e[2][2])))
    return out


def sym(entries):
    return entries + mirror(entries)


_L_DOWN = [("aim", "L_Upperarm", (0.28, 0.02, -1)), ("aim", "L_Forearm", (0.12, -0.12, -1))]
_R_DOWN = mirror(_L_DOWN)

POSES = {
    "tpose": [],
    "stand": _L_DOWN + _R_DOWN,
    # 右手を顔の横で振る
    "wave": _L_DOWN + [("aim", "R_Upperarm", (-1, -0.25, -0.15)), ("aim", "R_Forearm", (-0.2, -0.15, 1)),
                       ("Head", "Y", 6)],
    # 右手でピース（顔の横）。首を少しかしげる
    "peace": _L_DOWN + [("aim", "R_Upperarm", (-0.6, -0.45, -0.45)), ("aim", "R_Forearm", (0.15, -0.35, 1)),
                        ("twist", "R_Forearm", 40),            # V の字が正面から見えるように
                        ("spread", "R", 14),                   # 指を開いて V をはっきり
                        ("Head", "Y", 10), ("Spine02", "Y", -4)],
    # 右手で正面を指さす
    "point": _L_DOWN + [("aim", "R_Upperarm", (-0.15, -1, 0.05)), ("aim", "R_Forearm", (-0.05, -1, 0.05)),
                        ("Spine02", "Z", 8)],
    # 右手をこちらへ差し出して握手をもとめる（指は軽く曲げるだけ）
    "handshake": _L_DOWN + [("aim", "R_Upperarm", (-0.12, -1, -0.28)), ("aim", "R_Forearm", (-0.1, -1, -0.15)),
                            ("twist", "R_Forearm", 90),        # 親指を上にする
                            ("Head", "Y", 8)],
    # 両手を腰に
    "hips": sym([("aim", "L_Upperarm", (0.6, 0.15, -0.75)), ("aim", "L_Forearm", (-0.55, -0.05, -0.8))]),
    # 右手をあごに当てて考える（左手で右ひじを支える）
    "think": [("aim", "R_Upperarm", (-0.2, -0.35, -0.9)), ("aim", "R_Forearm", (0.3, -0.45, 0.85)),
              ("aim", "L_Upperarm", (0.25, -0.25, -0.95)), ("aim", "L_Forearm", (-0.9, -0.4, 0.1)),
              ("Head", "Y", -8), ("Head", "X", 6)],
    # 両手を顔の横に上げておどろく
    "surprise": sym([("aim", "L_Upperarm", (0.85, -0.3, -0.25)), ("aim", "L_Forearm", (0.15, -0.3, 1))])
                + [("Head", "X", -8)],
    # 胸の前で手を合わせて照れる
    "shy": sym([("aim", "L_Upperarm", (0.22, -0.25, -0.95)), ("aim", "L_Forearm", (-0.6, -0.55, -0.35))])
           + [("Head", "X", 10), ("Head", "Y", 6)],
    # 腰かける（座面の高さは anchor "seat" を使う）。手はひざの上
    "sit": [("L_Thigh", "X", -82), ("R_Thigh", "X", -82), ("L_Calf", "X", 82), ("R_Calf", "X", 82)]
           + sym([("aim", "L_Upperarm", (0.2, -0.3, -0.95)), ("aim", "L_Forearm", (0.0, -0.95, -0.3))]),
    # 前へ飛びつく（両手を前へ、上体を倒し、右足を後ろへ蹴り上げる）
    "dive": [("Waist", "X", -28), ("Head", "X", 18), ("L_Thigh", "X", -20), ("R_Thigh", "X", 35), ("R_Calf", "X", 50)]
            + sym([("aim", "L_Upperarm", (0.18, -1, 0.35)), ("aim", "L_Forearm", (0.08, -1, 0.3))]),
    # 両手で何かを口もとに持つ（たこ焼きをかじる）
    "hold": sym([("aim", "L_Upperarm", (0.3, -0.35, -0.88)), ("aim", "L_Forearm", (-0.35, -0.8, 0.5))])
            + [("Head", "X", 6)],
    # 前かがみでのぞきこむ（手は後ろ）
    "lean": [("Waist", "X", -22), ("Head", "X", -10)]
            + sym([("aim", "L_Upperarm", (0.2, 0.45, -0.9)), ("aim", "L_Forearm", (-0.5, 0.5, -0.5))]),
}
POSES["back"] = POSES["stand"]


def reset_pose(arm):
    for pb in arm.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()


def rotate_bone(arm, name, axis, deg):
    """骨 name を、付け根を中心にリグ座標の axis 軸まわりに deg 度回す（子も一緒に回る）。"""
    pb = arm.pose.bones[name]
    h = pb.head.copy()
    R = Matrix.Rotation(math.radians(deg), 4, _AX[axis])
    pb.matrix = Matrix.Translation(h) @ R @ Matrix.Translation(-h) @ pb.matrix
    bpy.context.view_layer.update()


def aim_bone(arm, name, direction):
    """骨 name を、付け根を中心に回して、リグ座標の direction の向きにする（子も一緒に回る）。"""
    pb = arm.pose.bones[name]
    cur = (pb.tail - pb.head).normalized()
    q = cur.rotation_difference(Vector(direction).normalized())
    h = pb.head.copy()
    pb.matrix = Matrix.Translation(h) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h) @ pb.matrix
    bpy.context.view_layer.update()


def curl_fingers(arm, side, fingers, deg):
    """指を手のひら側に曲げる。side は "L"/"R"、fingers は ["Index","Mid","Ring","Pinky","Thumb"] のどれか。
    人差し指〜小指は「手のひらの幅の向き」を軸に、親指は「手の向き（手首→中指の付け根）」を軸に回す。"""
    pb = arm.pose.bones
    width = (pb[f"{side}_Index1"].head - pb[f"{side}_Pinky1"].head).normalized()
    along = (pb[f"{side}_Mid1"].head - pb[f"{side}_Hand"].head).normalized()
    sign = CURL_SIGN if side == "R" else -CURL_SIGN
    for fg in fingers:
        for k in (1, 2, 3):
            b = pb[f"{side}_{fg}{k}"]
            ax = along * THUMB_SIGN if fg == "Thumb" else width
            h = b.head.copy()
            R = Matrix.Rotation(math.radians(deg * sign * (0.7 if fg == "Thumb" else 1.0)), 4, ax)
            b.matrix = Matrix.Translation(h) @ R @ Matrix.Translation(-h) @ b.matrix
            bpy.context.view_layer.update()


CURL_SIGN, THUMB_SIGN = 1.0, 1.0


def spread_fingers(arm, side, deg):
    """人差し指と中指を、手のひらの面の中で左右に開く（ピースの V をはっきりさせる）。"""
    pb = arm.pose.bones
    width = (pb[f"{side}_Index1"].head - pb[f"{side}_Pinky1"].head).normalized()
    along = (pb[f"{side}_Mid1"].head - pb[f"{side}_Hand"].head).normalized()
    normal = width.cross(along).normalized()
    for fg, sgn in (("Index", 1), ("Mid", -1)):
        b = pb[f"{side}_{fg}1"]
        h = b.head.copy()
        R = Matrix.Rotation(math.radians(deg * sgn), 4, normal)
        b.matrix = Matrix.Translation(h) @ R @ Matrix.Translation(-h) @ b.matrix
        bpy.context.view_layer.update()


# ポーズごとの指（曲げる指、角度）
HANDS = {
    "peace": [("R", ["Ring", "Pinky"], 80), ("R", ["Thumb"], 60)],
    "point": [("R", ["Mid", "Ring", "Pinky", "Thumb"], 70)],
    "handshake": [("R", ["Index", "Mid", "Ring", "Pinky"], 8)],
    "dive": [("L", ["Index", "Mid", "Ring", "Pinky"], 30), ("R", ["Index", "Mid", "Ring", "Pinky"], 30)],
    "hold": [("L", ["Index", "Mid", "Ring", "Pinky"], 40), ("R", ["Index", "Mid", "Ring", "Pinky"], 40)],
    "hips": [("L", ["Index", "Mid", "Ring", "Pinky"], 35), ("R", ["Index", "Mid", "Ring", "Pinky"], 35)],
    "stand": [("L", ["Index", "Mid", "Ring", "Pinky"], 20), ("R", ["Index", "Mid", "Ring", "Pinky"], 20)],
}


def twist_bone(arm, name, deg):
    """骨 name を、それ自体の向き（付け根→先）を軸に deg 度ひねる（手首を返すなど）。"""
    pb = arm.pose.bones[name]
    ax = (pb.tail - pb.head).normalized()
    h = pb.head.copy()
    pb.matrix = Matrix.Translation(h) @ Matrix.Rotation(math.radians(deg), 4, ax) @ Matrix.Translation(-h) @ pb.matrix
    bpy.context.view_layer.update()


def set_pose(arm, pose="stand", extra=None):
    """ポーズ名（POSES のキー）と、追加の指定（[骨, 軸, 度] か ["aim", 骨, [x,y,z]]）を当てる。"""
    reset_pose(arm)
    for e in [("curl",) + h for h in HANDS.get(pose, [])] + POSES.get(pose, POSES["stand"]) + [tuple(x) for x in (extra or [])]:
        if e[0] == "aim":
            aim_bone(arm, e[1], e[2])
        elif e[0] == "twist":           # ["twist", 骨, 度]
            twist_bone(arm, e[1], e[2])
        elif e[0] == "spread":          # ["spread", "R", 度]
            spread_fingers(arm, e[1], e[2])
        elif e[0] == "curl":            # ["curl", "R", ["Index", ...], 度]
            curl_fingers(arm, e[1], e[2], e[3])
        else:
            rotate_bone(arm, *e)


def anchor(arm, key):
    """ポーズ後の目印（ワールド座標）。head=頭の中心、face=顔の前、hand_r/hand_l、seat=座ったときのお尻、feet=足元"""
    mw = arm.matrix_world
    pb = arm.pose.bones
    if key == "head":
        return mw @ (pb["Head"].head + Vector((0, 0, 0.05)))
    if key == "face":
        return mw @ (pb["Head"].head + Vector((0, -0.05, 0.04)))
    if key == "hand_r":
        return mw @ pb["R_Hand"].tail
    if key == "hand_l":
        return mw @ pb["L_Hand"].tail
    if key == "seat":
        return mw @ (pb["Pelvis"].head + Vector((0, 0.01, -0.05)))
    return mw @ Vector((0, 0, 0))
