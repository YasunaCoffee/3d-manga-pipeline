"""木の盆。ポトケが2〜3匹（slots 匹）横に並べる大きさ。
使い方（Blender 内）:
    exec(open(".../scripts/props/tray.py", encoding="utf-8").read(), globals())
    tray = build_tray(location=(0, 0, 0), rotation_z=0, slots=3, shape="rect")
    for p in prop_points(tray, "slots"):   # ポトケを立たせる位置（ワールド座標、盆の底板の上）
        ...
"""
PROPS_DIR = globals().get("PROPS_DIR", "/Users/yasunamiura/dev/3d-manga-pipeline/scripts/props")
if "Kit" not in globals():
    exec(open(PROPS_DIR + "/common.py", encoding="utf-8").read(), globals())

# 実物のメートル（親の scale=HUMAN_SCALE で、ポトケの世界の大きさになる）
TRAY_PITCH = 0.12      # 1匹ぶんの幅（ポトケ幅 1.1 単位 = 実物 0.11m ＋すき間）
TRAY_DEPTH = 0.20      # 奥行
TRAY_RIM_H = 0.025     # 縁の高さ（ポトケの1/4くらい。足元が少し隠れる）
TRAY_BASE_T = 0.010    # 底板の厚み
TRAY_RIM_T = 0.011     # 縁の板の厚み


def build_tray(location=(0, 0, 0), rotation_z=0.0, slots=3, shape="rect", scale=1.0,
               outline=0.0022, name="Tray"):
    """木の盆を組み立てて、親の Empty を返す。
    shape: "rect"（角盆、横一列）/ "round"（丸盆、円く並ぶ）
    root["slots"]: ポトケを置く位置（root から見た座標の平たい列）→ prop_points(root, "slots")
    root["top_z"]: 底板の上面の高さ（root から見た値、実物m）"""
    k = Kit(name, outline)
    wood = prop_mat("TrayWood", (0.93, 0.83, 0.68), (0.82, 0.70, 0.58))
    wood_d = prop_mat("TrayWoodDark", (0.86, 0.74, 0.59), (0.74, 0.61, 0.50))
    top = TRAY_BASE_T
    slot_pts = []
    if shape == "round":
        R = max(0.10, TRAY_PITCH * slots / (2 * math.pi) * 1.6 + 0.06)
        k.cyl("Base", R, R, TRAY_BASE_T, (0, 0, TRAY_BASE_T / 2), wood, segs=48)
        # 縁: 低い筒の上ぶたを抜いて内壁をつける
        rim = k.cyl("RimWall", R, R * 1.02, TRAY_RIM_H, (0, 0, TRAY_BASE_T + TRAY_RIM_H / 2 - 0.004), wood_d, segs=48)
        _hollow(rim, R - TRAY_RIM_T)
        ring_r = 0.0 if slots == 1 else R - TRAY_RIM_T - 0.065
        for i in range(slots):
            a = math.pi / 2 + 2 * math.pi * i / slots + (math.pi if slots == 2 else 0) / 2
            slot_pts += [ring_r * math.cos(a), ring_r * math.sin(a), top]
    else:
        L = TRAY_PITCH * slots + 0.04
        D = TRAY_DEPTH
        k.box("Base", (L, D, TRAY_BASE_T), (0, 0, TRAY_BASE_T / 2), wood, bevel=0.002)
        h = TRAY_RIM_H
        z = TRAY_BASE_T + h / 2 - 0.003
        t = TRAY_RIM_T
        k.box("RimFront", (L, t, h), (0, -D / 2 + t / 2, z), wood_d, bevel=0.002)
        k.box("RimBack", (L, t, h), (0, D / 2 - t / 2, z), wood_d, bevel=0.002)
        k.box("RimLeft", (t, D - 2 * t, h), (-L / 2 + t / 2, 0, z), wood_d, bevel=0.002)
        k.box("RimRight", (t, D - 2 * t, h), (L / 2 - t / 2, 0, z), wood_d, bevel=0.002)
        # 持ち手のくぼみ（左右の縁の上に小さな切れ込みの代わりに、少し高い角）
        for s in (-1, 1):
            k.box(f"Grip_{'LR'[s > 0]}", (t * 1.4, D * 0.35, 0.006),
                  (s * (L / 2 - t / 2), 0, TRAY_BASE_T + h - 0.003 + 0.003), wood_d, bevel=0.001)
        for i in range(slots):
            slot_pts += [(i - (slots - 1) / 2) * TRAY_PITCH, 0.0, top]
    return k.finish(location, rotation_z, HUMAN_SCALE * scale, slots=slot_pts, top_z=top, slot_count=slots)


def _hollow(ob, inner_r):
    """筒の上面を穴あきにする（丸盆の縁）。上のふたを消し、内側の壁を足す。"""
    import bmesh as _bm
    bm = _bm.new()
    bm.from_mesh(ob.data)
    zmax = max(v.co.z for v in bm.verts)
    zmin = min(v.co.z for v in bm.verts)
    cap = [f for f in bm.faces if all(abs(v.co.z - zmax) < 1e-6 for v in f.verts) and len(f.verts) > 4]
    bot = [f for f in bm.faces if all(abs(v.co.z - zmin) < 1e-6 for v in f.verts) and len(f.verts) > 4]
    top_edge = [e for e in bm.edges if all(abs(v.co.z - zmax) < 1e-6 for v in e.verts)]
    _bm.ops.delete(bm, geom=cap + bot, context="FACES_ONLY")
    # 上の縁を内側へ押し出し、下へ下ろして内壁にする
    ret = _bm.ops.extrude_edge_only(bm, edges=[e for e in bm.edges if e.is_boundary and
                                               all(abs(v.co.z - zmax) < 1e-6 for v in e.verts)])
    nv = [v for v in ret["geom"] if isinstance(v, _bm.types.BMVert)]
    for v in nv:
        d = Vector((v.co.x, v.co.y, 0)).normalized() * inner_r
        v.co = Vector((d.x, d.y, zmax))
    ret = _bm.ops.extrude_edge_only(bm, edges=[e for e in bm.edges if e.is_boundary and
                                               all(abs(v.co.z - zmax) < 1e-6 for v in e.verts)])
    nv = [v for v in ret["geom"] if isinstance(v, _bm.types.BMVert)]
    for v in nv:
        v.co.z = zmin
    _bm.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
