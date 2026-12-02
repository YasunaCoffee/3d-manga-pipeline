"""鹿（一般的な形。まるみのある簡略形）。正面（鼻先）は -Y 向き。
head_down=0 で頭を上げ、1 で鼻先を地面すれすれ（ポトケのにおいをかぐ高さ）まで下げる。
使い方（Blender 内）:
    exec(open(".../scripts/props/deer.py", encoding="utf-8").read(), globals())
    d = build_deer(location=(0, 0, 0), rotation_z=0, head_down=1.0, antlers=False)
    prop_point(d, "nose")   # 鼻先（ワールド座標）。ポトケは鼻先の少し前に置く
"""
PROPS_DIR = globals().get("PROPS_DIR", "/Users/yasunamiura/dev/3d-manga-pipeline/scripts/props")
if "Kit" not in globals():
    exec(open(PROPS_DIR + "/common.py", encoding="utf-8").read(), globals())


def _seg(k, part, p0, p1, r0, r1, mat, segs=16, outline=None):
    """p0 から p1 への円すい台（首や脚）。"""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    q = d.to_track_quat("Z", "Y")
    e = q.to_euler()
    return k.cyl(part, r0, r1, d.length, (p0 + p1) / 2, mat,
                 rot=tuple(math.degrees(a) for a in e), segs=segs, outline=outline)


def build_deer(location=(0, 0, 0), rotation_z=0.0, head_down=0.0, antlers=False, scale=1.0,
               outline=0.004, name="Deer"):
    """鹿を組み立てて、親の Empty を返す。肩の高さ 約0.85m、頭を上げると約1.35m。
    root["nose"]: 鼻先（root から見た座標）"""
    k = Kit(name, outline)
    fur = prop_mat("DeerFur", (0.78, 0.58, 0.42), (0.62, 0.44, 0.34))
    fur_d = prop_mat("DeerFurDark", (0.62, 0.45, 0.33), (0.48, 0.34, 0.27))
    belly = prop_mat("DeerBelly", (0.96, 0.92, 0.85), (0.82, 0.78, 0.76))
    ink = prop_mat("DeerInk", (0.08, 0.07, 0.07), (0.05, 0.05, 0.05))
    horn = prop_mat("DeerAntler", (0.93, 0.88, 0.76), (0.78, 0.73, 0.66))
    h = max(0.0, min(1.0, head_down))

    # 胴: 前が少し高い卵形
    def body_shape(v):
        return Vector((v.x * (1 + 0.08 * v.y), v.y, v.z * (1 - 0.10 * v.y)))
    k.ball("Body", (0.21, 0.52, 0.24), (0, 0.12, 0.86), fur, segs=32, deform=body_shape)
    k.ball("Belly", (0.17, 0.42, 0.12), (0, 0.12, 0.72), belly, segs=24, outline=0)
    k.ball("Rump", (0.13, 0.06, 0.12), (0, 0.63, 0.86), belly, segs=16, outline=outline * 0.7)   # おしりの白
    k.ball("Tail", (0.045, 0.04, 0.08), (0, 0.66, 0.92), belly, rot=(-25, 0, 0), segs=12)
    # 背中の白い斑点（まばら）
    for i, (x, y) in enumerate([(-0.10, -0.12), (0.10, -0.08), (-0.12, 0.10), (0.12, 0.18),
                                (-0.08, 0.32), (0.07, 0.40), (0.0, 0.02), (0.0, 0.25)]):
        z = 0.86 + 0.24 * math.sqrt(max(0.0, 1 - (x / 0.21) ** 2 - ((y - 0.12) / 0.52) ** 2)) - 0.012
        k.ball(f"Spot_{i}", (0.022, 0.03, 0.012), (x, y, z), belly, segs=10, outline=0)
    # 脚: 太もも（胴に埋まる）＋ 細い脚 ＋ ひづめ
    for sx in (-1, 1):
        for sy, y in (("F", -0.24), ("B", 0.46)):
            x = sx * 0.11
            k.ball(f"Thigh_{sy}{sx}", (0.075, 0.11, 0.17), (x, y, 0.72), fur, segs=16, outline=0)
            knee = (x, y + (0.02 if sy == "F" else -0.03), 0.38)
            _seg(k, f"LegU_{sy}{sx}", (x, y, 0.68), knee, 0.045, 0.032, fur_d, segs=12)
            _seg(k, f"LegL_{sy}{sx}", knee, (x, y, 0.04), 0.03, 0.024, fur_d, segs=12)
            k.cyl(f"Hoof_{sy}{sx}", 0.028, 0.024, 0.05, (x, y - 0.005, 0.025), ink, segs=10)
    # 首と頭: head_down で位置と傾きを補間
    base = Vector((0, -0.34, 0.98))
    top_up, top_dn = Vector((0, -0.52, 1.30)), Vector((0, -0.70, 0.42))
    top = top_up.lerp(top_dn, h)
    _seg(k, "Neck", base, top, 0.11, 0.075, fur, segs=20)
    k.ball("NeckJoin", (0.12, 0.13, 0.14), base, fur, segs=16, outline=0)
    pitch = 15 + 60 * h                        # 鼻先の下向きの角度（度）
    R = Matrix.Rotation(math.radians(pitch), 3, "X")
    fwd = R @ Vector((0, -1, 0))
    head_c = top + fwd * 0.07 + R @ Vector((0, 0, 0.03))
    k.ball("Head", (0.085, 0.12, 0.09), head_c, fur, rot=(pitch, 0, 0), segs=24)
    snout_c = head_c + R @ Vector((0, -0.12, -0.025))
    k.ball("Snout", (0.055, 0.08, 0.055), snout_c, fur, rot=(pitch, 0, 0), segs=16)
    nose = snout_c + R @ Vector((0, -0.075, 0.005))
    k.ball("Nose", (0.03, 0.02, 0.022), nose, ink, rot=(pitch, 0, 0), segs=12)
    k.ball("Muzzle", (0.045, 0.05, 0.03), snout_c + R @ Vector((0, -0.01, -0.03)), belly,
           rot=(pitch, 0, 0), segs=12, outline=0)
    for sx in (-1, 1):
        eye = head_c + R @ Vector((sx * 0.07, -0.04, 0.025))
        k.ball(f"Eye_{sx}", (0.016, 0.016, 0.02), eye, ink, rot=(pitch, 0, 0), segs=12, outline=0)
        ear_c = head_c + R @ Vector((sx * 0.10, 0.05, 0.08))
        k.ball(f"Ear_{sx}", (0.075, 0.025, 0.04), ear_c, fur, rot=(pitch, sx * -25, sx * -20), segs=16)
        k.ball(f"EarIn_{sx}", (0.055, 0.012, 0.025), ear_c + R @ Vector((0, -0.016, 0)), belly,
               rot=(pitch, sx * -25, sx * -20), segs=12, outline=0)
        if antlers:
            # 枝分かれした角（一般的な3又）
            a0 = head_c + R @ Vector((sx * 0.045, 0.03, 0.08))
            up = R @ Vector((sx * 0.35, 0.25, 1)).normalized()
            a1 = a0 + up * 0.22
            a2 = a1 + (R @ Vector((sx * 0.15, 0.35, 1)).normalized()) * 0.20
            _seg(k, f"Antler_{sx}a", a0, a1, 0.018, 0.014, horn, segs=10)
            _seg(k, f"Antler_{sx}b", a1, a2, 0.014, 0.008, horn, segs=10)
            _seg(k, f"Antler_{sx}c", a1, a1 + (R @ Vector((sx * 0.1, -0.7, 0.7)).normalized()) * 0.13,
                 0.012, 0.007, horn, segs=10)
            _seg(k, f"Antler_{sx}d", a0 + up * 0.08, a0 + up * 0.08 + (R @ Vector((0, -1, 0.5)).normalized()) * 0.10,
                 0.012, 0.007, horn, segs=10)
    nose_tip = nose + fwd * 0.02
    return k.finish(location, rotation_z, HUMAN_SCALE * scale, nose=list(nose_tip))
