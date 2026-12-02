"""小道具の確認レンダー。potoke.py でポトケを組んで（描画はしない）、その横に小道具を置いて描画する。
使い方: 先に PROP（"tray" など）を定義してから流す。scripts/props/check.sh <名前> が楽。
出力: renders/props/<PROP>.png （ビューが複数あれば <PROP>_<view>.png）
"""
import bpy, math, os
from mathutils import Vector

ROOT = "/Users/yasunamiura/dev/3d-manga-pipeline"
PROPS_DIR = ROOT + "/scripts/props"
OUT_DIR = ROOT + "/renders/props"
PROP = globals().get("PROP", "tray")

g = {"POTOKE_ONLY_BUILD": True, "__name__": "potoke_build"}
exec(open(ROOT + "/scripts/potoke.py", encoding="utf-8").read(), g)
scene, cam, target, sun = g["scene"], g["cam"], g["target"], g["sun"]
for c in list(cam.constraints):
    cam.constraints.remove(c)

# 組んだポトケを1つのコレクションにまとめ、インスタンスで並べられるようにする
KEEP = {"Floor", "Cam", "CamTarget", "Sun"}
src = bpy.data.collections.get("PotokeSrc") or bpy.data.collections.new("PotokeSrc")
if src.name not in scene.collection.children:
    scene.collection.children.link(src)
for ob in list(scene.objects):
    if ob.name in KEEP:
        continue
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    src.objects.link(ob)
bpy.context.view_layer.layer_collection.children[src.name].exclude = True


def potoke(loc, yaw=0.0, s=1.0):
    inst = bpy.data.objects.new("PotokeInst", None)
    inst.instance_type = "COLLECTION"
    inst.instance_collection = src
    inst.location = loc
    inst.rotation_euler = (0, 0, math.radians(yaw))
    inst.scale = (s, s, s)
    scene.collection.objects.link(inst)
    return inst


exec(open(PROPS_DIR + "/common.py", encoding="utf-8").read(), globals())
floor = bpy.data.objects["Floor"]
floor.scale = (40, 40, 1)
cam.data.clip_end = 5000


def shoot(name, loc, aim, lens=50, res=(1200, 900)):
    os.makedirs(OUT_DIR, exist_ok=True)
    cam.location = loc
    cam.data.lens = lens
    cam.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.render.resolution_x, scene.render.resolution_y = res
    path = f"{OUT_DIR}/{name}.png"
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("rendered", path)


def look_at_dist(aim, dist, el=15, yaw=20):
    e, y = math.radians(el), math.radians(yaw)
    d = Vector((math.sin(y) * math.cos(e), -math.cos(y) * math.cos(e), math.sin(e)))
    return Vector(aim) + d * dist


if PROP == "tray":
    load_prop("tray")
    t = build_tray(location=(0, 0, 0), slots=3)
    for p in prop_points(t, "slots"):
        potoke(p)
    t2 = build_tray(location=(0, 5.5, 0), slots=3, shape="round", name="TrayRound")
    for p in prop_points(t2, "slots"):
        potoke(p, yaw=0)
    aim = (0, 1.5, 0.4)
    shoot("tray", look_at_dist(aim, 12, el=32, yaw=18), aim)
    shoot("tray_top", look_at_dist((0, 0, 0.4), 7, el=70, yaw=0), (0, 0, 0.4))

elif PROP == "bench":
    load_prop("bench")
    b = build_bench(location=(0, 0, 0), rotation_z=0)
    seats = prop_points(b, "seats")
    potoke(seats[1])
    potoke(seats[3], yaw=-20)
    shoot("bench", look_at_dist((0, 0, 3), 30, el=16, yaw=25), (0, 0, 3))
    for ob in [o for o in scene.objects if o.name.startswith("Bench")]:
        ob.hide_render = True
        for c in ob.children:
            c.hide_render = True
    b2 = build_bench(location=(0, 0, 0), rotation_z=0, umbrella=True, name="BenchUmb")
    for i in (0, 4):
        potoke(prop_points(b2, "seats")[i])
    shoot("bench_umbrella", look_at_dist((0, 0, 10), 60, el=10, yaw=25), (0, 0, 10))

elif PROP == "teahouse":
    load_prop("teahouse")
    th = build_teahouse(location=(0, 0, 0))
    load_prop("tray")
    tr = build_tray(location=prop_point(th, "table_top"), slots=3)
    for p in prop_points(tr, "slots"):
        potoke(p)
    potoke(prop_points(th, "bench_seats")[3])
    aim = (0, 5, 11)
    shoot("teahouse", look_at_dist(aim, 110, el=8, yaw=18), aim)
    shoot("teahouse_close", look_at_dist(prop_point(th, "table_top") + Vector((0, 0, 1)), 16, el=22, yaw=-15),
          prop_point(th, "table_top") + Vector((0, 0, 1.5)))

elif PROP == "deer":
    load_prop("deer")
    d = build_deer(location=(0, 0, 0), rotation_z=0, head_down=1.0)
    n = prop_point(d, "nose")
    for i, x in enumerate((-1.3, 0, 1.3)):
        potoke((n.x + x, n.y - 0.9 - abs(x) * 0.3, 0), yaw=180 + x * 12)
    build_deer(location=(18, 6, 0), rotation_z=30, head_down=0.0, antlers=True, name="DeerStag")
    aim = (6, 0, 5)
    shoot("deer", look_at_dist(aim, 60, el=8, yaw=60), aim)
    shoot("deer_close", look_at_dist(n + Vector((0, -0.5, 1.2)), 14, el=10, yaw=70), n + Vector((0, -0.5, 1.2)))

elif PROP == "distant":
    load_prop("distant")
    v = build_distant_view(location=(0, 0, 0))
    floor.hide_render = True
    aim = (40, 200, 110)
    shoot("distant", (-60, -900, 150), aim, lens=40)
    # 茶屋の軒先の手前から、池と塔を見る（「そばの茶屋」のコマの例）
    load_prop("teahouse")
    th = build_teahouse(location=(0, -560, 0), rotation_z=180)     # 店の正面を塔のほうへ向ける
    potoke(prop_points(th, "bench_seats")[1], yaw=180)
    potoke(prop_points(th, "bench_seats")[2], yaw=180)
    shoot("distant_with_teahouse", (-16, -574, 13), (40, 200, 100), lens=20)
