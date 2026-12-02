"""縁台（茶屋の前に置く木の長いす）。赤い敷き布と、大きな日傘をつけられる。
使い方（Blender 内）:
    exec(open(".../scripts/props/bench.py", encoding="utf-8").read(), globals())
    b = build_bench(location=(0, 0, 0), rotation_z=0, cloth=True, umbrella=False)
    prop_points(b, "seats")   # 座面の上の5か所（ワールド座標）。ポトケや盆をそこに置く
"""
PROPS_DIR = globals().get("PROPS_DIR", "/Users/yasunamiura/dev/3d-manga-pipeline/scripts/props")
if "Kit" not in globals():
    exec(open(PROPS_DIR + "/common.py", encoding="utf-8").read(), globals())

BENCH_W, BENCH_D, BENCH_H = 1.8, 0.6, 0.42     # 実物のメートル


def build_bench(location=(0, 0, 0), rotation_z=0.0, cloth=True, umbrella=False, scale=1.0,
                outline=0.004, name="Bench"):
    """縁台を組み立てて、親の Empty を返す。長い向きが x。
    root["seat_z"]: 座面（布があれば布）の上の高さ（実物m、root から見た値）
    root["seats"]: 座面の上に横一列5か所の点（平たい列）→ prop_points(root, "seats")"""
    k = Kit(name, outline)
    wood = prop_mat("BenchWood", (0.80, 0.66, 0.50), (0.64, 0.50, 0.40))
    wood_d = prop_mat("BenchWoodDark", (0.62, 0.48, 0.36), (0.48, 0.36, 0.30))
    red = prop_mat("BenchCloth", (0.80, 0.25, 0.22), (0.62, 0.18, 0.20))
    W, D, H = BENCH_W, BENCH_D, BENCH_H
    slat_t = 0.035
    # 座面: 細い板を5枚
    n = 5
    gap = 0.012
    sw = (D - gap * (n - 1)) / n
    for i in range(n):
        y = -D / 2 + sw / 2 + i * (sw + gap)
        k.box(f"Slat_{i}", (W, sw, slat_t), (0, y, H - slat_t / 2), wood, bevel=0.004)
    # 板を受ける横木と脚
    leg = 0.06
    for sx in (-1, 1):
        x = sx * (W / 2 - 0.12)
        k.box(f"Rail_{'LR'[sx > 0]}", (0.07, D, 0.06), (x, 0, H - slat_t - 0.03), wood_d, bevel=0.005)
        for sy in (-1, 1):
            k.box(f"Leg_{'LR'[sx > 0]}{'FB'[sy > 0]}", (leg, leg, H - slat_t - 0.06),
                  (x, sy * (D / 2 - 0.06), (H - slat_t - 0.06) / 2), wood_d, bevel=0.005)
        k.box(f"Brace_{'LR'[sx > 0]}", (0.04, D - 0.12, 0.04), (x, 0, 0.12), wood_d, bevel=0.004)
    k.box("BraceLong", (W - 0.24, 0.04, 0.04), (0, 0, 0.12), wood_d, bevel=0.004)
    seat_z = H
    if cloth:
        # 赤い敷き布（縁台の端から少したれる）
        cw, cd, ct = W * 0.82, D + 0.06, 0.012
        k.box("Cloth", (cw, cd, ct), (0, 0, H + ct / 2), red, bevel=0.004)
        for sy in (-1, 1):
            k.box(f"ClothHang_{'FB'[sy > 0]}", (cw, ct, 0.07), (0, sy * (cd / 2 - ct / 2), H - 0.03), red, bevel=0.003)
        seat_z = H + ct
    seats = []
    for i in range(5):
        seats += [(i - 2) * (W * 0.82 / 5), 0.0, seat_z]
    if umbrella:
        # 野点傘ふうの日傘: 縁台の後ろ側に立てる
        pole_h = 2.6
        px, py = 0.0, D / 2 + 0.25
        k.cyl("UmbPole", 0.022, 0.022, pole_h, (px, py, pole_h / 2), wood_d, segs=12)
        canopy = k.cone("UmbCanopy", 1.35, 0.55, (px, py, pole_h - 0.15), red, segs=32)
        k.ball("UmbTop", (0.05, 0.05, 0.05), (px, py, pole_h + 0.14), wood_d, segs=12)
        k.box("UmbBase", (0.3, 0.3, 0.12), (px, py, 0.06), wood_d, bevel=0.02)
    return k.finish(location, rotation_z, HUMAN_SCALE * scale, seat_z=seat_z, seats=seats)
