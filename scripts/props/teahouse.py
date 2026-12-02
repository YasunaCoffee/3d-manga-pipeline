"""茶屋の店先。軒（ひさし）、柱、のれん、奥の壁と障子、商品台、樽、鉢植え、縁台。
正面は -Y 向き。x が間口（左右）、+y が店の奥。
使い方（Blender 内）:
    exec(open(".../scripts/props/teahouse.py", encoding="utf-8").read(), globals())
    th = build_teahouse(location=(0, 0, 0), rotation_z=0, bench=True)
    prop_point(th, "table_top")   # 商品台の上（ワールド座標）。盆を置くならここ
    prop_points(th, "bench_seats")  # 縁台の座面の上5か所
単品でも使える: build_barrel(...), build_potted_plant(...)
"""
PROPS_DIR = globals().get("PROPS_DIR", "/Users/yasunamiura/dev/3d-manga-pipeline/scripts/props")
if "Kit" not in globals():
    exec(open(PROPS_DIR + "/common.py", encoding="utf-8").read(), globals())
if "build_bench" not in globals():
    load_prop("bench")


def _mats():
    return dict(
        wood=prop_mat("ShopWood", (0.62, 0.48, 0.36), (0.48, 0.36, 0.30)),
        wood_l=prop_mat("ShopWoodLight", (0.82, 0.70, 0.55), (0.68, 0.56, 0.46)),
        roof=prop_mat("ShopRoof", (0.45, 0.47, 0.52), (0.33, 0.34, 0.40)),
        wall=prop_mat("ShopWall", (0.95, 0.93, 0.87), (0.80, 0.79, 0.78)),
        shoji=prop_mat("ShopShoji", (0.99, 0.98, 0.94), (0.88, 0.87, 0.85)),
        noren=prop_mat("ShopNoren", (0.24, 0.32, 0.52), (0.17, 0.22, 0.38)),
        mark=prop_mat("ShopNorenMark", (0.97, 0.96, 0.92), (0.85, 0.85, 0.86)),
        cloth=prop_mat("ShopTableCloth", (0.80, 0.25, 0.22), (0.62, 0.18, 0.20)),
        hoop=prop_mat("BarrelHoop", (0.30, 0.28, 0.27), (0.22, 0.20, 0.21)),
        pot=prop_mat("PlantPot", (0.62, 0.45, 0.38), (0.48, 0.34, 0.30)),
        leaf=prop_mat("PlantLeaf", (0.50, 0.66, 0.42), (0.35, 0.50, 0.34)),
        stone=prop_mat("ShopStone", (0.78, 0.77, 0.74), (0.62, 0.62, 0.64)),
    )


def _barrel_parts(k, M, x, y, r=0.24, h=0.55):
    bulge = lambda t: 1.0 + 0.10 * math.sin(math.pi * t)
    k.cyl("Barrel", r, r, h, (x, y, h / 2), M["wood_l"], segs=28, profile=bulge)
    for i, t in enumerate((0.15, 0.85)):
        k.torus(f"BarrelHoop_{i}", r * bulge(t) + 0.004, 0.012, (x, y, h * t), M["hoop"], outline=0)
    k.cyl("BarrelLid", r * 0.96, r * 0.96, 0.03, (x, y, h + 0.012), M["wood"], segs=28)


def _plant_parts(k, M, x, y, s=1.0):
    k.cyl("Pot", 0.17 * s, 0.22 * s, 0.30 * s, (x, y, 0.15 * s), M["pot"], segs=20)
    import random
    rnd = random.Random(7)
    for i in range(7):
        a = 2 * math.pi * i / 7
        rr = 0.12 * s if i else 0.0
        z = (0.48 + rnd.uniform(-0.04, 0.1)) * s + (0.12 * s if i == 0 else 0)
        k.ball(f"Leaf_{i}", (0.16 * s, 0.16 * s, 0.13 * s),
               (x + rr * math.cos(a), y + rr * math.sin(a), z), M["leaf"], segs=16)


def build_barrel(location=(0, 0, 0), rotation_z=0.0, scale=1.0, outline=0.004, name="Barrel"):
    """樽ひとつ。root["top"]: ふたの上（root から見た座標）。"""
    k = Kit(name, outline)
    _barrel_parts(k, _mats(), 0, 0)
    return k.finish(location, rotation_z, HUMAN_SCALE * scale, top=[0, 0, 0.58])


def build_potted_plant(location=(0, 0, 0), rotation_z=0.0, scale=1.0, outline=0.004, name="Plant"):
    """鉢植えひとつ（高さ約0.7m）。"""
    k = Kit(name, outline)
    _plant_parts(k, _mats(), 0, 0)
    return k.finish(location, rotation_z, HUMAN_SCALE * scale)


def build_teahouse(location=(0, 0, 0), rotation_z=0.0, bench=True, scale=1.0, outline=0.006,
                   name="Teahouse"):
    """茶屋の店先を組み立てて、親の Empty を返す。間口 約5.4m、軒先の高さ 約2.3m。
    root["table_top"]: 商品台の上の中央 / root["bench_seats"]: 縁台の座面5か所 / root["door"]: のれんの前の地面"""
    k = Kit(name, outline)
    M = _mats()
    W = 5.4            # 間口
    DEPTH = 2.4        # 店の奥行（軒下の土間）
    H = 2.3            # 軒桁の高さ
    post = 0.13
    # 地面の石（敷居の前の踏み石）と土間の床
    k.box("Floor", (W, DEPTH, 0.08), (0, DEPTH / 2, 0.04), M["stone"], bevel=0.01)
    # 柱: 正面に3本、奥の角に2本
    for i, x in enumerate((-W / 2, 0.55, W / 2)):
        k.box(f"Post_{i}", (post, post, H), (x, 0, H / 2), M["wood"], bevel=0.01)
    for i, x in enumerate((-W / 2, W / 2)):
        k.box(f"PostBack_{i}", (post, post, H + 0.6), (x, DEPTH, (H + 0.6) / 2), M["wood"], bevel=0.01)
    # 桁（柱の上の横木）と、両側の梁
    k.box("Beam", (W + 0.3, 0.16, 0.2), (0, 0, H + 0.1), M["wood"], bevel=0.015)
    for s in (-1, 1):
        k.box(f"SideBeam_{'LR'[s > 0]}", (0.14, DEPTH, 0.16), (s * W / 2, DEPTH / 2, H + 0.08), M["wood"], bevel=0.01)
    # 奥の壁（しっくい）と障子
    k.box("BackWall", (W, 0.1, H + 0.6), (0, DEPTH, (H + 0.6) / 2), M["wall"], bevel=0.01)
    for i, cx in enumerate((-0.9, 0.0, 0.9)):
        k.box(f"Shoji_{i}", (0.88, 0.04, 1.75), (cx - 0.6, DEPTH - 0.07, 0.95), M["shoji"], bevel=0.004)
        # 障子の桟: たて2本・よこ4本
        for j in (1, 2):
            k.box(f"ShojiV_{i}{j}", (0.025, 0.02, 1.75), (cx - 0.6 - 0.44 + 0.88 * j / 3, DEPTH - 0.1, 0.95),
                  M["wood_l"], bevel=0, outline=0)
        for j in (1, 2, 3, 4):
            k.box(f"ShojiH_{i}{j}", (0.88, 0.02, 0.025), (cx - 0.6, DEPTH - 0.1, 0.075 + 1.75 * j / 5),
                  M["wood_l"], bevel=0, outline=0)
        k.box(f"ShojiFrame_{i}", (0.88, 0.05, 0.05), (cx - 0.6, DEPTH - 0.08, 1.83), M["wood"], bevel=0.004)
    # 両わきの袖壁（奥半分だけ）
    for s in (-1, 1):
        k.box(f"SideWall_{'LR'[s > 0]}", (0.08, DEPTH * 0.55, H), (s * W / 2, DEPTH * 0.72, H / 2), M["wall"], bevel=0.01)
    # 軒（ひさし）: 奥が高く前が低い板。前へ 1.1m 張り出す
    over = 1.1
    back_z, front_z = H + 0.75, H + 0.12
    ang = math.degrees(math.atan2(back_z - front_z, DEPTH + over))
    L = math.hypot(back_z - front_z, DEPTH + over)
    ry0 = (DEPTH - over) / 2
    rz0 = (back_z + front_z) / 2 + 0.12
    k.box("Roof", (W + 1.2, L, 0.09), (0, ry0, rz0), M["roof"], rot=(ang, 0, 0), bevel=0.02)
    # 瓦の筋: 屋根の上に、前後方向の細い丸棒を並べる
    n = 22
    for i in range(n):
        x = -(W + 1.0) / 2 + (W + 1.0) * i / (n - 1)
        k.cyl(f"Tile_{i}", 0.04, 0.04, L * 0.98, (x, ry0, rz0 + 0.06), M["roof"],
              rot=(ang - 90, 0, 0), segs=10, outline=outline * 0.5)
    # 軒先の板（鼻隠し）
    fy = ry0 - L / 2 * math.cos(math.radians(ang))
    fz = rz0 - L / 2 * math.sin(math.radians(ang))
    k.box("Fascia", (W + 1.25, 0.06, 0.16), (0, fy - 0.02, fz), M["wood"], bevel=0.01)
    # のれん: 入口（左の柱と中の柱のあいだ）に、4枚
    nx0, nx1 = -W / 2 + post, 0.55 - post / 2
    k.cyl("NorenRod", 0.02, 0.02, nx1 - nx0 + 0.2, ((nx0 + nx1) / 2, -0.12, H - 0.06), M["wood"],
          rot=(0, 90, 0), segs=10)
    panels = 4
    pw = (nx1 - nx0) / panels
    for i in range(panels):
        x0 = nx0 + i * pw + 0.012
        x1 = x0 + pw - 0.024
        verts, faces = [], []
        cols, rows = 6, 6
        for r in range(rows + 1):
            for c in range(cols + 1):
                u, v = c / cols, r / rows
                x = x0 + (x1 - x0) * u
                z = H - 0.06 - 0.95 * v
                y = -0.12 - 0.02 * math.sin(math.pi * u) * v - 0.03 * v * (i % 2)   # ふくらみと、交互のずれ
                verts.append((x, y, z))
        for r in range(rows):
            for c in range(cols):
                a = r * (cols + 1) + c
                faces.append((a, a + 1, a + cols + 2, a + cols + 1))
        k.mesh(f"Noren_{i}", verts, faces, M["noren"], thick=0.012)
    # のれんの白い丸じるし（まん中の2枚にまたがる円）
    mx = nx0 + pw * 2
    mark = k.cyl("NorenMark", 0.28, 0.28, 0.01, (mx, -0.195, H - 0.55), M["mark"], rot=(90, 0, 0), segs=36,
                 outline=0)
    # 商品台（右の間口）: 台と、赤い布
    tx, ty = (0.55 + W / 2) / 2, -0.35
    tw, td, th = 1.7, 0.7, 0.78
    k.box("TableTop", (tw, td, 0.05), (tx, ty, th - 0.025), M["wood_l"], bevel=0.008)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box(f"TableLeg_{sx}{sy}", (0.06, 0.06, th - 0.05), (tx + sx * (tw / 2 - 0.06), ty + sy * (td / 2 - 0.06),
                                                                  (th - 0.05) / 2), M["wood"], bevel=0.005)
    k.box("TableShelf", (tw - 0.1, td - 0.1, 0.03), (tx, ty, 0.22), M["wood"], bevel=0.005)
    k.box("TableCloth", (tw + 0.04, td + 0.04, 0.012), (tx, ty, th + 0.006), M["cloth"], bevel=0.004)
    k.box("TableClothFront", (tw + 0.04, 0.012, 0.18), (tx, ty - td / 2 - 0.02, th - 0.08), M["cloth"], bevel=0.003)
    # 値札の立て札（文字はなし）
    k.box("Sign", (0.32, 0.02, 0.45), (tx + tw / 2 - 0.25, ty + td / 2 - 0.05, th + 0.24), M["wall"], bevel=0.004)
    k.box("SignFrame", (0.36, 0.03, 0.04), (tx + tw / 2 - 0.25, ty + td / 2 - 0.05, th + 0.47), M["wood"], bevel=0.004)
    # 樽（商品台の右）と鉢植え（入口の左）
    _barrel_parts(k, M, W / 2 + 0.05, -0.55)
    _plant_parts(k, M, -W / 2 - 0.15, -0.5)
    _plant_parts(k, M, -W / 2 + 0.35, -0.75, s=0.8)
    props = dict(table_top=[tx - 0.3, ty, th + 0.012], door=[(nx0 + nx1) / 2, -0.4, 0.0])
    root = k.finish((0, 0, 0), 0.0, 1.0)
    if bench:
        b = build_bench(location=(-0.9, -1.6, 0), rotation_z=0, name=name + "Bench")
        # build_bench は自分で HUMAN_SCALE 倍になっている。茶屋の root（あとで HUMAN_SCALE 倍）の子にするので 1 に戻す
        b.scale = (1, 1, 1)
        b.parent = root
        props["bench_seats"] = list(b["seats"])
        bs = props["bench_seats"]
        for i in range(0, len(bs), 3):
            bs[i] += -0.9
            bs[i + 1] += -1.6
    return k.finish(location, rotation_z, HUMAN_SCALE * scale, **props)
