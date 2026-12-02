"""Blender側: ネームJSONのコマごとに、ポトケを置いてカメラを決め、コマの縦横比で描画する。
単体では動かない。scripts/name3d.py が potoke.py（POTOKE_ONLY_BUILD=True）の後ろにつないで流す。
前提の変数: NAME_PATH, OUT_DIR, STEM, PAGE_W, PAGE_H, PAGES（None なら全ページ）
potoke.py から: scene, cam, target, sun, set_light_dir
"""
import bpy, json, math, os
from mathutils import Vector

POTOKE_H = 1.05                      # ポトケの高さ（もこもこ込み、メートル）
KEEP = {"Floor", "Cam", "CamTarget", "Sun"}
SUPERSAMPLE = 2                      # コマの2倍の大きさで描いて、ページにまとめるときに縮める（線がくっきりする）
WHO_POTOKE = {"ポトケ", "potoke", "Potoke"}

# --- 組み立てたポトケを「元」コレクションにまとめ、描画からは外す（インスタンスで並べる） ---
src = bpy.data.collections.get("PotokeSrc") or bpy.data.collections.new("PotokeSrc")
if src.name not in scene.collection.children:
    scene.collection.children.link(src)
for ob in list(scene.objects):
    if ob.name in KEEP or ob.instance_type == "COLLECTION":
        continue
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    src.objects.link(ob)
bpy.context.view_layer.layer_collection.children[src.name].exclude = True

# --- カメラ: 縦の画角を固定して、距離で写る大きさを決める ---
for c in list(cam.constraints):
    cam.constraints.remove(c)
cam.data.sensor_fit = "VERTICAL"
cam.data.sensor_height = 24.0
cam.data.lens = 50.0
VFOV = 2 * math.atan(cam.data.sensor_height / 2 / cam.data.lens)


def parse_camera(text):
    """ネームの camera（日本語）から、仰角と方位（度）を決める。"""
    t = text or ""
    if "俯瞰" in t:
        el = 45.0
    elif "アオリ" in t:
        el = -18.0
    else:
        el = 6.0                     # アイレベル
    if "背後" in t or "後ろ" in t:
        yaw = 180.0
    elif "真横" in t or "横" in t:
        yaw = 90.0
    elif "斜め" in t:
        yaw = 35.0
    elif "正面" in t:
        yaw = 0.0
    else:
        yaw = 18.0                   # 指定なしは少しだけ斜め
    return el, yaw


_YUCHUSU_LOADED = []


def use_yuchusu():
    """ゆうちゅすの部品（yuchusu_blender.py）を必要になったときに一度だけ読み込む。"""
    if not _YUCHUSU_LOADED:
        # YUCHUSU_MODEL: "charakuru"（Charakuru で作り直した VRM）か "tripo"（元の USDZ から作ったもの）
        mod = "charakuru_blender.py" if globals().get("YUCHUSU_MODEL") == "charakuru" else "yuchusu_blender.py"
        exec(open(SCRIPTS_DIR + "/" + mod, encoding="utf-8").read(), globals())
        _YUCHUSU_LOADED.append(True)


def current_marks():
    """いま置いている人物の顔・手の画面上の位置（確認用）。"""
    return yuchusu_marks(cam) if _YUCHUSU_LOADED else []


def is_yuchusu(who):
    return who in {"ゆうちゅす", "yuchusu", "youchusu", "YOUCHUSU"}


def panel_lens_roll(panel):
    """レンズ（mm）と画面の傾き（度）。数字の指定がなければ camera の言葉から決める。
    広角 → 24mm（近づいて遠近を強く）、望遠 → 85mm、ダッチ/傾け → 14度傾ける。"""
    t = panel.get("camera", "")
    lens = 24.0 if "広角" in t else 85.0 if "望遠" in t else 50.0
    roll = 14.0 if ("ダッチ" in t or "傾け" in t) else 0.0
    return panel.get("lens", lens), panel.get("roll", roll)


def rolled(q, roll):
    """カメラの向き q を、視線を軸に roll 度まわす（画面が傾く）。"""
    from mathutils import Quaternion
    return (q @ Quaternion((0, 0, 1), math.radians(roll))).to_euler()


def clear_figures():
    for ob in list(scene.objects):
        if ob.instance_type == "COLLECTION" and ob.instance_collection == src:
            bpy.data.objects.remove(ob, do_unlink=True)
    if _YUCHUSU_LOADED:
        clear_yuchusu()


def render_panel(panel, out_path):
    clear_figures()
    r = panel["rect"]
    w_px = max(64, round(PAGE_W * r["w"] / 100))
    h_px = max(64, round(PAGE_H * r["h"] / 100))
    aspect = w_px / h_px

    figs = [f for f in panel.get("figures", []) if f.get("who") in WHO_POTOKE or is_yuchusu(f.get("who"))]
    el, yaw = parse_camera(panel.get("camera", ""))
    el, yaw = panel.get("el", el), panel.get("yaw", yaw)       # 数字で上書きできる
    lens, roll = panel_lens_roll(panel)
    cam.data.lens = lens
    vfov = 2 * math.atan(cam.data.sensor_height / 2 / lens)
    # 写す範囲: ゆうちゅすがいれば、その focus（face/bust/waist/full）で決める。いなければポトケの高さ
    yu = next((f for f in figs if is_yuchusu(f.get("who"))), None)
    if yu:
        use_yuchusu()
        cz, span = FOCUS.get(yu.get("focus", "full"), FOCUS["full"])
        center_z, span = cz * YUCHUSU_H, span * YUCHUSU_H
        scale = yu.get("scale", 90) / 100
    else:
        center_z, span = POTOKE_H / 2, POTOKE_H
        scale = max([f.get("scale", 40) for f in figs] or [40]) / 100
    vis_h = span / scale                              # target の距離で、コマの高さに写る範囲
    dist = (vis_h / 2) / math.tan(vfov / 2)

    e, y = math.radians(el), math.radians(yaw)
    to_cam = Vector((math.sin(y) * math.cos(e), -math.cos(y) * math.cos(e), math.sin(e)))
    fwd = -to_cam
    right = fwd.cross(Vector((0, 0, 1))).normalized()
    up = right.cross(fwd).normalized()
    right_flat = Vector((right.x, right.y, 0)).normalized()

    # 人物: fx（コマ内の横位置%）を、カメラから見た左右の位置に置く
    for i, f in enumerate(figs):
        x = (f.get("fx", 50) - 50) / 100 * vis_h * aspect
        fig_yaw = yaw + (180.0 if f.get("pose") == "back" else f.get("yaw", 0.0))
        if is_yuchusu(f.get("who")):
            spawn_yuchusu(f.get("pose", "stand"), right_flat * x, fig_yaw, f.get("extra"), face=f.get("face"))
            continue
        inst = bpy.data.objects.new(f"Potoke_{i}", None)
        inst.instance_type = "COLLECTION"
        inst.instance_collection = src
        inst.location = right_flat * x
        inst.rotation_euler = (0, 0, math.radians(fig_yaw))
        scene.collection.objects.link(inst)

    # fy（コマ内の縦位置%）: 人物が下にあるほど、カメラの狙いを上にずらす
    fy = (yu or {}).get("fy") if yu else None
    if fy is None:
        fy = sum(f.get("fy", 50) for f in figs) / len(figs) if figs else 50
    aim = Vector((0, 0, center_z)) + up * ((fy - 50) / 100 * vis_h)
    target.location = aim
    pos = aim + to_cam * dist
    pos.z = max(pos.z, 0.08)                         # アオリでも床の下には潜らない
    cam.location = pos
    cam.rotation_euler = rolled((aim - pos).to_track_quat("-Z", "Y"), roll)

    scene.render.resolution_x, scene.render.resolution_y = w_px, h_px
    scene.render.resolution_percentage = 100 * SUPERSAMPLE
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return {"path": out_path, "w": w_px, "h": h_px, "el": el, "yaw": yaw,
            "cam": [round(v, 3) for v in pos], "figures": len(figs), "marks": current_marks()}


# =====================================================================
# 舞台モード: ネームJSONの "world"（全コマ共通のセット）と、コマの "stage"
# （そのコマだけの小道具・ポトケ・カメラ）を、3Dの座標で指定する。
#   座標は [x, y, z] か、参照の文字列 "id.key.番号"（例 "tray.slots.1"、"teahouse.table_top"、"deer"）
#   world: {"gray": true, "props": [{"id","type","at","yaw","args"}]}
#   stage: {"props": [... 同上 ..., "align": {"key":"nose","to":参照,"offset":[..],"match_z":true}],
#           "potoke": [{"on":参照,"offset":[..],"yaw":度 | "face_to":参照,"pose":"back","s":1}],
#           "yuchusu": [{"on":参照,"offset":[..],"yaw":度 | "face_to":参照,"pose":"wave","face":"smile","extra":[..],"s":1}],
#             （pose が "sit" のときは on の点にお尻を合わせる。目印 "yu0.face" "yu0.hand_r" などで参照できる）
#           "cam": {"aim":参照,"aim_offset":[..],"yaw":度,"el":度,"dist":d | "pos":参照,"lens":50}}
# =====================================================================
PROPS_DIR = globals().get("PROPS_DIR") or "/Users/yasunamiura/dev/3d-manga-pipeline/scripts/props"
BUILDERS = {"tray": "build_tray", "bench": "build_bench", "teahouse": "build_teahouse",
            "deer": "build_deer", "distant": "build_distant_view", "pagoda": "build_pagoda",
            "barrel": "build_barrel", "plant": "build_potted_plant", "room": "build_room", "takoyaki": "build_takoyaki"}
FILES = {"tray": "tray", "bench": "bench", "teahouse": "teahouse", "deer": "deer", "distant": "distant",
         "pagoda": "distant", "barrel": "teahouse", "plant": "teahouse", "room": "room", "takoyaki": "room"}
_props_loaded = set()
WORLD = {}            # id -> 親Empty（全コマ共通）


def _load_props(gray):
    if _props_loaded:
        return
    globals()["PROPS_GRAY"] = gray
    exec(open(PROPS_DIR + "/common.py", encoding="utf-8").read(), globals())
    for f in set(FILES.values()):
        exec(open(f"{PROPS_DIR}/{f}.py", encoding="utf-8").read(), globals())
    _props_loaded.add(True)


def resolve(ref, table):
    """[x,y,z] か "id.key.番号" をワールド座標にする。"""
    if ref is None:
        return None
    if isinstance(ref, (list, tuple)):
        return Vector(ref)
    parts = ref.split(".")
    root = table[parts[0]]
    if isinstance(root, _YuAnchor):
        return anchor(root.arm, parts[1]) if len(parts) > 1 else root.arm.matrix_world.translation.copy()
    if len(parts) == 1:
        return root.matrix_world.translation.copy()
    v = root[parts[1]]
    if len(v) == 3 and len(parts) == 2:
        return prop_point(root, parts[1])
    pts = prop_points(root, parts[1])
    return pts[int(parts[2]) if len(parts) > 2 else 0]


def build_prop(spec, table):
    fn = globals()[BUILDERS[spec["type"]]]
    args = dict(spec.get("args", {}))
    at = resolve(spec.get("at", [0, 0, 0]), table) + Vector(spec.get("offset", (0, 0, 0)))
    root = fn(location=tuple(at), rotation_z=spec.get("yaw", 0.0), **args)
    bpy.context.view_layer.update()
    al = spec.get("align")
    if al:
        goal = resolve(al["to"], table) + Vector(al.get("offset", (0, 0, 0)))
        if al.get("match_z") and spec["type"] == "deer":
            # 鼻の高さが goal に合う head_down を二分探索で探す（下げるほど鼻が低い）
            lo, hi = 0.0, 1.0
            for _ in range(7):
                mid = (lo + hi) / 2
                remove_tree(root)
                args["head_down"] = mid
                root = fn(location=tuple(at), rotation_z=spec.get("yaw", 0.0), **args)
                bpy.context.view_layer.update()
                if prop_point(root, al["key"]).z > goal.z:
                    lo = mid
                else:
                    hi = mid
        cur = prop_point(root, al["key"])
        d = goal - cur
        root.location += Vector((d.x, d.y, 0))
        bpy.context.view_layer.update()
    table[spec["id"]] = root
    return root


def remove_tree(root):
    for ob in list(root.children_recursive) + [root]:
        bpy.data.objects.remove(ob, do_unlink=True)


def place_potoke(specs, table, cam_pos):
    for i, p in enumerate(specs):
        loc = resolve(p.get("on", [0, 0, 0]), table) + Vector(p.get("offset", (0, 0, 0)))
        if "yaw" in p:
            yaw = p["yaw"]
        else:
            to = resolve(p["face_to"], table) if "face_to" in p else cam_pos
            d = to - loc
            yaw = math.degrees(math.atan2(d.x, -d.y))
        if p.get("pose") == "back":
            yaw += 180.0
        inst = bpy.data.objects.new(f"Potoke_{i}", None)
        inst.instance_type = "COLLECTION"
        inst.instance_collection = src
        inst.location = loc
        inst.rotation_euler = (0, 0, math.radians(yaw))
        s = p.get("s", 1.0)
        inst.scale = (s, s, s)
        scene.collection.objects.link(inst)


class _YuAnchor:
    """ゆうちゅすの目印を resolve から "yu0.face" のように引けるようにする。"""
    def __init__(self, arm):
        self.arm = arm
        self.matrix_world = arm.matrix_world


def place_yuchusu(specs, table, cam_pos):
    use_yuchusu()
    for i, p in enumerate(specs):
        loc = resolve(p.get("on", [0, 0, 0]), table) + Vector(p.get("offset", (0, 0, 0)))
        if "yaw" in p:
            yaw = p["yaw"]
        else:
            to = resolve(p["face_to"], table) if "face_to" in p else cam_pos
            d = to - loc
            yaw = math.degrees(math.atan2(d.x, -d.y))
        if p.get("pose") == "back":
            yaw += 180.0
        seat = loc if p.get("pose") == "sit" and "on" in p else None
        arm = spawn_yuchusu(p.get("pose", "stand"), loc, yaw, p.get("extra"), seat=seat, s=p.get("s", 1.0), face=p.get("face"))
        table[p.get("id", f"yu{i}")] = _YuAnchor(arm)


def stage_camera(c, table):
    aim = resolve(c.get("aim", [0, 0, 0.5]), table) + Vector(c.get("aim_offset", (0, 0, 0)))
    if "pos" in c:
        pos = resolve(c["pos"], table)
    else:
        e, y = math.radians(c.get("el", 6)), math.radians(c.get("yaw", 0))
        to_cam = Vector((math.sin(y) * math.cos(e), -math.cos(y) * math.cos(e), math.sin(e)))
        pos = aim + to_cam * c.get("dist", 6)
    pos.z = max(pos.z, 0.08)
    cam.data.sensor_fit = "VERTICAL"
    cam.data.lens = c.get("lens", 50)
    cam.location = pos
    cam.rotation_euler = rolled((aim - pos).to_track_quat("-Z", "Y"), c.get("roll", 0))
    return pos


def render_stage(panel, out_path):
    clear_figures()
    if panel["stage"].get("props"):
        _load_props(False)
    st = panel["stage"]
    table = dict(WORLD)
    # ゆうちゅすの目印（"yu0.hand_r" など）に置く小道具は、ゆうちゅすを置いたあとで作る
    def _after_yu(spec):
        at = spec.get("at")
        return isinstance(at, str) and at.split(".")[0].startswith("yu")
    local = [build_prop(s, table) for s in st.get("props", []) if not _after_yu(s)]
    # カメラを先に決める（ポトケの向きの既定は「カメラを向く」）
    # ゆうちゅすは先に置く（カメラの狙いに "yu0.face" などを使えるように）。向きの既定はカメラ側
    if st.get("yuchusu"):
        pre = st.get("cam", {})
        guess = resolve(pre["pos"], table) if "pos" in pre else None
        place_yuchusu(st["yuchusu"], table, guess if guess is not None else Vector((0, -6, 1.2)))
    local += [build_prop(s, table) for s in st.get("props", []) if _after_yu(s)]
    cam_pos = stage_camera(st.get("cam", {}), table)
    place_potoke(st.get("potoke", []), table, cam_pos)
    r = panel["rect"]
    w_px = max(64, round(PAGE_W * r["w"] / 100))
    h_px = max(64, round(PAGE_H * r["h"] / 100))
    scene.render.resolution_x, scene.render.resolution_y = w_px, h_px
    scene.render.resolution_percentage = 100 * SUPERSAMPLE
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    marks = current_marks()
    for root in local:
        remove_tree(root)
    clear_figures()
    return {"path": out_path, "w": w_px, "h": h_px, "el": st.get("cam", {}).get("el", 0),
            "yaw": st.get("cam", {}).get("yaw", 0), "cam": [round(v, 2) for v in cam_pos],
            "figures": len(st.get("potoke", [])) + len(st.get("yuchusu", [])), "marks": marks}


name = json.load(open(NAME_PATH, encoding="utf-8"))
os.makedirs(OUT_DIR, exist_ok=True)
world = name.get("world")
if world:
    _load_props(world.get("gray", True))
    cam.data.clip_start, cam.data.clip_end = 0.05, 6000
    floor_ob = bpy.data.objects.get("Floor")
    if floor_ob:
        floor_ob.scale = (400, 400, 1)
    for spec in world.get("props", []):
        build_prop(spec, WORLD)


def manga_style(style):
    """白黒漫画の描き方（name3d.py --style）。tone: 色のまま全体に黒い線を引く（白黒とトーンは name3d.py が後で付ける）。
    line: すべてを白で塗り、黒い線だけにする。線は Freestyle で、キャラも部屋も小道具も同じ線で描く。"""
    scene.render.use_freestyle = True
    scene.render.line_thickness_mode = "ABSOLUTE"
    scene.render.line_thickness = 1.0
    vl = scene.view_layers[0]
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    fs.crease_angle = math.radians(95)        # Charakuru のメッシュは細かいので、鋭い折れ目だけ拾う（120度だと服が線で真っ黒）
    for other in fs.linesets:                  # ほかの線（ポトケ用・キャラの内側の線）は描かない
        other.show_render = False
    ls = fs.linesets.get("MangaLines") or fs.linesets.new("MangaLines")
    ls.show_render = True
    ls.select_by_visibility, ls.select_by_collection = True, False
    ls.select_silhouette = ls.select_border = ls.select_crease = ls.select_external_contour = True
    ls.linestyle.color = (0, 0, 0)
    ls.linestyle.thickness = 3.0               # 2倍で描いて縮めるので、ページ上では約1.5px
    ls.linestyle.use_length_min, ls.linestyle.length_min = True, 14.0  # 短い線のごみを消す
    if style == "line":
        white = bpy.data.materials.get("MangaWhite") or bpy.data.materials.new("MangaWhite")
        white.use_nodes = True
        nt = white.node_tree
        nt.nodes.clear()
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (1, 1, 1, 1)
        nt.links.new(em.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
        vl.material_override = white


if globals().get("RENDER_STYLE") in ("tone", "line"):
    manga_style(RENDER_STYLE)
done = []
for pi, page in enumerate(name["pages"], start=1):
    if PAGES and pi not in PAGES:
        continue
    for ci, panel in enumerate(page["panels"], start=1):
        out = os.path.join(OUT_DIR, f"{STEM}-p{pi}-c{ci}.png")
        info = render_stage(panel, out) if "stage" in panel else render_panel(panel, out)
        info.update(page=pi, panel=ci)
        done.append(info)
clear_figures()
scene.view_layers[0].material_override = None      # 次にカラーで描くときに白塗りが残らないように
print(json.dumps(done, ensure_ascii=False))
