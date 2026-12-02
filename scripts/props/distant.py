"""遠景: 池と五重塔（一般的な形）と、まわりの木立ち。コマの奥に置く背景用。
色は haze（0〜1）で空の色へ寄せて、遠くに見せる。線（outline）も細めでよい。
正面は -Y 向き。池が手前（y が小さい側）、塔が奥。
使い方（Blender 内）:
    exec(open(".../scripts/props/distant.py", encoding="utf-8").read(), globals())
    v = build_distant_view(location=(0, 0, 0), rotation_z=0, haze=0.35)
    build_pagoda(location=..., haze=0.35)      # 塔だけ
    prop_point(v, "pond_edge")   # 池の手前のほとり（人が歩く道の目安）
カメラは遠いので、clip_end を 5000 くらいまで伸ばすこと（root["clip_end_hint"]）。
"""
PROPS_DIR = globals().get("PROPS_DIR", "/Users/yasunamiura/dev/3d-manga-pipeline/scripts/props")
if "Kit" not in globals():
    exec(open(PROPS_DIR + "/common.py", encoding="utf-8").read(), globals())
import random

SKY = (0.94, 0.95, 0.97)


def _hz(rgb, haze):
    return tuple(c + (s - c) * haze for c, s in zip(rgb, SKY))


def _dmats(haze):
    m = lambda n, lit, shade: prop_mat(f"{n}_h{int(haze * 100)}", _hz(lit, haze), _hz(shade, haze))
    return dict(
        body=m("PagodaBody", (0.72, 0.40, 0.32), (0.55, 0.30, 0.28)),
        wall=m("PagodaWall", (0.95, 0.93, 0.87), (0.95, 0.93, 0.87)),   # 影なし（遠くで影がちらつくため）
        roof=m("PagodaRoof", (0.42, 0.44, 0.50), (0.30, 0.31, 0.38)),
        metal=m("PagodaSpire", (0.62, 0.55, 0.40), (0.46, 0.40, 0.32)),
        stone=m("DistStone", (0.80, 0.79, 0.76), (0.64, 0.64, 0.66)),
        water=m("PondWater", (0.62, 0.78, 0.86), (0.50, 0.66, 0.78)),
        grass=m("DistGrass", (0.80, 0.86, 0.70), (0.68, 0.75, 0.62)),
        leaf=m("DistLeaf", (0.42, 0.58, 0.40), (0.30, 0.43, 0.32)),
        trunk=m("DistTrunk", (0.50, 0.40, 0.33), (0.38, 0.30, 0.27)),
    )


def _pagoda_parts(k, M, x0, y0, tiers=5):
    """五重塔: 基壇・各層の軸部と屋根・相輪。高さ 約32m（実物m）。"""
    z = 0.0
    k.box("PgBase", (8.5, 8.5, 1.2), (x0, y0, 0.6), M["stone"], bevel=0.1)
    z = 1.2
    w0 = 6.0
    for i in range(tiers):
        w = w0 * (1 - 0.075 * i)
        hb = 3.0 if i == 0 else 2.4
        k.box(f"PgBody_{i}", (w, w, hb), (x0, y0, z + hb / 2), M["body"], bevel=0.05)
        # 白い壁の面（正面と横に、柱のあいだ）
        for s in (-1, 1):
            k.box(f"PgWallF_{i}{s}", (w * 0.28, 0.05, hb * 0.6), (x0 + s * w * 0.22, y0 - w / 2 - 0.16, z + hb * 0.5),
                  M["wall"], bevel=0, outline=0)
        z += hb
        # 屋根: 薄く大きい軒の板（四角すい台）＋ その上の低い四角すい台
        R = w * 1.0
        k.cyl(f"PgEave_{i}", R * 1.38, R * 1.25, 0.35, (x0, y0, z + 0.15), M["roof"], rot=(0, 0, 45), segs=4)
        k.cyl(f"PgRoof_{i}", R * 1.22, w * 0.62, 1.1, (x0, y0, z + 0.85), M["roof"], rot=(0, 0, 45), segs=4)
        z += 1.35
    # 相輪: 細い柱に輪を9つ、てっぺんに玉
    sp = 9.0
    k.cyl("PgSpire", 0.18, 0.12, sp, (x0, y0, z + sp / 2), M["metal"], segs=12)
    for j in range(9):
        k.torus(f"PgRing_{j}", 0.55 - 0.02 * j, 0.08, (x0, y0, z + 1.4 + j * 0.62), M["metal"], segs=20)
    k.ball("PgTop", (0.35, 0.35, 0.45), (x0, y0, z + sp + 0.2), M["metal"], segs=12)
    return z + sp + 0.6


def _tree(k, M, x, y, s, rnd, i):
    k.cyl(f"Trunk_{i}", 0.35 * s, 0.25 * s, 3.0 * s, (x, y, 1.5 * s), M["trunk"], segs=8)
    for j in range(rnd.randint(3, 5)):
        a = rnd.uniform(0, 2 * math.pi)
        rr = rnd.uniform(0.6, 1.8) * s
        r = rnd.uniform(1.6, 2.4) * s
        k.ball(f"Crown_{i}_{j}", (r, r, r * 0.85),
               (x + rr * math.cos(a), y + rr * math.sin(a), (4.0 + rnd.uniform(-0.5, 1.5)) * s), M["leaf"], segs=14)


def build_pagoda(location=(0, 0, 0), rotation_z=0.0, haze=0.35, scale=1.0, outline=0.12, name="Pagoda"):
    """五重塔だけ。root["top"]: てっぺん（root から見た座標）。"""
    k = Kit(name, outline)
    h = _pagoda_parts(k, _dmats(haze), 0, 0)
    return k.finish(location, rotation_z, HUMAN_SCALE * scale, top=[0, 0, h], clip_end_hint=5000)


def build_distant_view(location=(0, 0, 0), rotation_z=0.0, haze=0.35, trees=14, ground=True, scale=1.0,
                       outline=0.12, seed=3, name="DistantView"):
    """池＋五重塔＋木立ちの遠景を組み立てて、親の Empty を返す。広さ 約100m×90m（実物m）。
    root["pond_edge"]: 池の手前のほとり / root["pagoda_top"]: 塔のてっぺん / root["pond_center"]"""
    k = Kit(name, outline)
    M = _dmats(haze)
    rnd = random.Random(seed)
    if ground:
        verts = [(55 * math.cos(2 * math.pi * i / 48), 18 + 48 * math.sin(2 * math.pi * i / 48), 0.0)
                 for i in range(48)]
        k.mesh("Ground", verts, [list(range(48))], M["grass"], outline=0)
    # 池: ふちの揺れた楕円の板
    pc = (0.0, 6.0)
    n = 64
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        r = 1 + 0.06 * math.sin(3 * a + 0.7) + 0.04 * math.sin(5 * a + 2.1)
        pts.append((pc[0] + 26 * r * math.cos(a), pc[1] + 10 * r * math.sin(a), 0.06))
    k.mesh("Pond", pts, [list(range(n))], M["water"], thick=0.05)
    # 池のふちの石
    for i in range(18):
        a = 2 * math.pi * i / 18 + rnd.uniform(-0.1, 0.1)
        r = 1 + 0.06 * math.sin(3 * a + 0.7) + 0.04 * math.sin(5 * a + 2.1) + 0.03
        s = rnd.uniform(0.5, 0.9)
        k.ball(f"Rock_{i}", (s * 1.2, s, s * 0.55), (pc[0] + 26 * r * math.cos(a), pc[1] + 10 * r * math.sin(a), 0.1),
               M["stone"], rot=(0, 0, math.degrees(a)), segs=10)
    # 五重塔（池の向こう、少し右）
    px, py = 10.0, 34.0
    top = _pagoda_parts(k, M, px, py)
    # 木立ち: 塔の両わきと池の左右に
    spots = []
    while len(spots) < trees:
        x = rnd.uniform(-48, 48)
        y = rnd.uniform(18, 58)
        if abs(x - px) < 9 and abs(y - py) < 9:
            continue
        if abs(x - px) < 16 and y < py:          # 塔の手前はあけておく
            continue
        if ((x - pc[0]) / 29) ** 2 + ((y - pc[1]) / 13) ** 2 < 1:
            continue
        spots.append((x, y))
    for i, (x, y) in enumerate(spots):
        _tree(k, M, x, y, rnd.uniform(1.4, 2.0), rnd, i)
    return k.finish(location, rotation_z, HUMAN_SCALE * scale, pagoda_top=[px, py, top],
                    pond_center=[pc[0], pc[1], 0.06], pond_edge=[pc[0], pc[1] - 12.0, 0.0], clip_end_hint=5000)
