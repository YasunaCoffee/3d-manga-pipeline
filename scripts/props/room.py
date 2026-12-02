"""ゆうちゅすの部屋。ピンクの壁、窓とカーテン、ベッド、机（モニターとラズパイの小箱）、丸いラグ、
壁の電飾とポスター。人が原点に立ち、-Y 側からカメラで撮る前提で、奥（+Y）と左（-X）に壁がある。
右（+X）と手前（-Y）は、カメラを置くために壁を作らない。
使い方（Blender 内）:
    exec(open(".../scripts/props/room.py", encoding="utf-8").read(), globals())
    r = build_room(location=(0, 0, 0))
    prop_point(r, "rug")          # ラグの中心（人を立たせる場所）
    prop_points(r, "bed_seats")   # ベッドの縁に腰かける3か所（座面の点。+X 向きに座る）
    prop_point(r, "desk_top")     # 机の上（モニターの手前）
"""
PROPS_DIR = globals().get("PROPS_DIR", "/Users/yasunamiura/dev/3d-manga-pipeline/scripts/props")
if "Kit" not in globals():
    exec(open(PROPS_DIR + "/common.py", encoding="utf-8").read(), globals())

ROOM_BACK_Y, ROOM_LEFT_X, ROOM_H = 1.8, -2.6, 2.6      # 実物のメートル


def _room_mats():
    return dict(
        wall=prop_mat("RoomWall", (1.00, 0.88, 0.91), (0.90, 0.76, 0.84)),
        wall2=prop_mat("RoomWallSide", (0.95, 0.89, 0.98), (0.83, 0.77, 0.90)),
        floor=prop_mat("RoomFloor", (0.86, 0.74, 0.62), (0.72, 0.60, 0.52)),
        ceil=prop_mat("RoomCeiling", (0.99, 0.96, 0.97), (0.99, 0.96, 0.97)),
        board=prop_mat("RoomBaseboard", (0.98, 0.97, 0.96), (0.85, 0.84, 0.86)),
        white=prop_mat("RoomWhite", (0.99, 0.98, 0.98), (0.86, 0.85, 0.88)),
        sky=prop_mat("RoomSky", (0.72, 0.88, 1.00), (0.72, 0.88, 1.00)),
        curtain=prop_mat("RoomCurtain", (1.00, 0.62, 0.74), (0.86, 0.48, 0.62)),
        duvet=prop_mat("RoomDuvet", (1.00, 0.74, 0.82), (0.86, 0.58, 0.70)),
        rug=prop_mat("RoomRug", (0.98, 0.70, 0.80), (0.84, 0.56, 0.68)),
        black=prop_mat("RoomBlack", (0.20, 0.19, 0.22), (0.13, 0.12, 0.15)),
        screen=prop_mat("RoomScreen", (0.80, 0.70, 1.00), (0.80, 0.70, 1.00)),
        mint=prop_mat("RoomMint", (0.62, 0.90, 0.82), (0.48, 0.76, 0.70)),
        pcb=prop_mat("RoomPcb", (0.30, 0.66, 0.42), (0.22, 0.50, 0.32)),
        red=prop_mat("RoomLed", (1.00, 0.30, 0.35), (1.00, 0.30, 0.35)),
        bulb=prop_mat("RoomBulb", (1.00, 0.93, 0.62), (1.00, 0.93, 0.62)),
        tako=prop_mat("RoomTako", (0.86, 0.62, 0.36), (0.70, 0.46, 0.28)),
        sauce=prop_mat("RoomTakoSauce", (0.42, 0.20, 0.12), (0.32, 0.14, 0.10)),
        nori=prop_mat("RoomTakoNori", (0.30, 0.55, 0.25), (0.22, 0.42, 0.20)),
        poster1=prop_mat("RoomPoster1", (0.55, 0.80, 1.00), (0.45, 0.66, 0.86)),
        poster2=prop_mat("RoomPoster2", (1.00, 0.85, 0.40), (0.86, 0.70, 0.34)),
    )


def _takoyaki_parts(k, M, x, y, z, r=0.16):
    """たこ焼き（クッション）: 丸い生地、上半分にソース、マヨの線、青のりの点。中心が (x, y, z)。"""
    k.ball("Tako", (r, r, r * 0.85), (x, y, z), M["tako"], segs=20)
    k.ball("TakoSauce", (r * 0.93, r * 0.93, r * 0.55), (x, y, z + r * 0.38), M["sauce"], segs=20, outline=0)
    for i, dx in enumerate((-0.45, 0.0, 0.45)):
        k.cyl(f"TakoMayo_{i}", r * 0.05, r * 0.05, r * 1.3, (x + dx * r, y, z + r * 0.78 - abs(dx) * r * 0.25),
              M["white"], rot=(90, 0, 0), segs=8, outline=0)
    import random
    rnd = random.Random(5)
    for i in range(10):
        a, b = rnd.uniform(0, 6.28), rnd.uniform(0.0, 0.7)
        k.ball(f"TakoNori_{i}", (r * 0.06, r * 0.06, r * 0.03),
               (x + math.cos(a) * b * r, y + math.sin(a) * b * r, z + r * (0.86 - 0.3 * b * b)), M["nori"], segs=6, outline=0)


def build_takoyaki(location=(0, 0, 0), rotation_z=0.0, scale=1.0, outline=0.003, name="Takoyaki"):
    """たこ焼きクッションひとつ（直径約32cm）。location は中心。"""
    k = Kit(name, outline)
    _takoyaki_parts(k, _room_mats(), 0, 0, 0)
    return k.finish(location, rotation_z, HUMAN_SCALE * scale, top=[0, 0, 0.16])


def build_room(location=(0, 0, 0), rotation_z=0.0, scale=1.0, outline=0.004, name="Room"):
    k = Kit(name, outline)
    M = _room_mats()
    BY, LX, H = ROOM_BACK_Y, ROOM_LEFT_X, ROOM_H
    RX, FY = 4.2, -4.0                       # 床と奥の壁を右・手前へどこまでのばすか
    wall_t = 0.1
    # 床・壁・幅木
    k.box("Floor", (RX - LX, BY - FY, 0.04), ((RX + LX) / 2, (BY + FY) / 2, -0.02), M["floor"], bevel=0, outline=0)
    for i in range(1, 14):                   # 床板の継ぎ目（細い線）
        x = LX + i * 0.42
        if x < RX:
            k.box(f"FloorLine_{i}", (0.008, BY - FY, 0.002), (x, (BY + FY) / 2, 0.001), M["black"], bevel=0, outline=0)
    k.box("WallBack", (RX - LX, wall_t, H), ((RX + LX) / 2, BY + wall_t / 2, H / 2), M["wall"], bevel=0)
    k.box("WallLeft", (wall_t, BY - FY, H), (LX - wall_t / 2, (BY + FY) / 2, H / 2), M["wall2"], bevel=0)
    # 天井。光（太陽）をさえぎらないよう、影を落とさない設定にする
    ceil = k.box("Ceiling", (RX - LX, BY - FY, 0.04), ((RX + LX) / 2, (BY + FY) / 2, H + 0.02), M["ceil"], bevel=0, outline=0)
    ceil.visible_shadow = False
    M["ceil"].shadow_method = "NONE"
    k.box("BoardBack", (RX - LX, 0.02, 0.08), ((RX + LX) / 2, BY - 0.01, 0.04), M["board"], bevel=0.004)
    k.box("BoardLeft", (0.02, BY - FY, 0.08), (LX + 0.01, (BY + FY) / 2, 0.04), M["board"], bevel=0.004)

    # 窓（奥の壁の右寄り）とカーテン
    wx, wz, ww, wh = 1.35, 1.45, 1.2, 1.1
    k.box("WindowSky", (ww, 0.02, wh), (wx, BY - 0.01, wz), M["sky"], bevel=0, outline=0)
    for nm, sz, lc in (("WinTop", (ww + 0.1, 0.06, 0.06), (wx, BY - 0.03, wz + wh / 2)),
                       ("WinBottom", (ww + 0.16, 0.12, 0.05), (wx, BY - 0.06, wz - wh / 2)),
                       ("WinL", (0.06, 0.06, wh), (wx - ww / 2, BY - 0.03, wz)),
                       ("WinR", (0.06, 0.06, wh), (wx + ww / 2, BY - 0.03, wz)),
                       ("WinMid", (0.04, 0.05, wh), (wx, BY - 0.03, wz)),
                       ("WinBar", (ww, 0.05, 0.04), (wx, BY - 0.03, wz + 0.12))):
        k.box(nm, sz, lc, M["white"], bevel=0.006)
    k.cyl("CurtainRod", 0.015, 0.015, ww + 0.9, (wx, BY - 0.12, wz + wh / 2 + 0.14), M["white"], rot=(0, 90, 0), segs=10)
    for side in (-1, 1):
        cx0 = wx + side * (ww / 2 + 0.12)
        for j in range(4):                    # ひだを細い円柱の並びで
            k.cyl(f"Curtain_{'LR'[side > 0]}{j}", 0.055, 0.07, wh + 0.45,
                  (cx0 + side * (j - 1.5) * 0.09, BY - 0.13 - (j % 2) * 0.03, wz - 0.06), M["curtain"], segs=12)

    # 電飾（奥の壁の上の方で、ゆるくたわむ）
    for i in range(22):
        t = i / 21
        x = LX + 0.3 + t * (RX - LX - 0.6)
        z = H - 0.28 - 0.16 * math.sin(math.pi * ((t * 3) % 1))
        k.ball(f"Bulb_{i}", (0.035, 0.035, 0.045), (x, BY - 0.05, z), M["bulb"], segs=10, outline=0.002)

    # ポスター（机の上の壁）
    k.box("Poster1", (0.42, 0.015, 0.58), (-1.0, BY - 0.01, 1.62), M["poster1"], bevel=0.004)
    k.box("Poster2", (0.36, 0.015, 0.36), (-0.45, BY - 0.01, 1.78), M["poster2"], bevel=0.004)
    k.ball("PosterHeart_L", (0.06, 0.01, 0.06), (-0.48, BY - 0.025, 1.80), M["red"], segs=12, outline=0)
    k.ball("PosterHeart_R", (0.06, 0.01, 0.06), (-0.42, BY - 0.025, 1.80), M["red"], segs=12, outline=0)

    # 机（奥の壁ぞい）とモニター、ラズパイの小箱、マグ
    dx, dw, dd, dh = -0.75, 1.1, 0.55, 0.72
    dy = BY - dd / 2 - 0.02
    k.box("DeskTop", (dw, dd, 0.04), (dx, dy, dh - 0.02), M["white"], bevel=0.01)
    for sx in (-1, 1):
        k.box(f"DeskLeg_{'LR'[sx > 0]}", (0.04, dd - 0.06, dh - 0.04), (dx + sx * (dw / 2 - 0.04), dy, (dh - 0.04) / 2),
              M["white"], bevel=0.005)
    k.box("MonitorBody", (0.62, 0.04, 0.38), (dx + 0.05, dy + 0.12, dh + 0.33), M["black"], bevel=0.01)
    k.box("MonitorScreen", (0.56, 0.01, 0.32), (dx + 0.05, dy + 0.095, dh + 0.33), M["screen"], bevel=0, outline=0)
    k.box("MonitorNeck", (0.05, 0.04, 0.14), (dx + 0.05, dy + 0.15, dh + 0.07), M["black"], bevel=0.005)
    k.box("MonitorFoot", (0.22, 0.14, 0.015), (dx + 0.05, dy + 0.13, dh + 0.008), M["black"], bevel=0.004)
    k.box("Keyboard", (0.38, 0.12, 0.02), (dx + 0.05, dy - 0.12, dh + 0.01), M["mint"], bevel=0.005)
    # ラズパイ5（ゆうちゅすの家）: 透明ケースのかわりにミントの小箱、中に緑の基板と赤いランプ
    px, py = dx + 0.45, dy - 0.05
    k.box("PiCase", (0.10, 0.07, 0.035), (px, py, dh + 0.018), M["mint"], bevel=0.006)
    k.box("PiBoard", (0.085, 0.056, 0.004), (px, py, dh + 0.037), M["pcb"], bevel=0, outline=0)
    k.ball("PiLed", (0.006, 0.006, 0.006), (px - 0.035, py - 0.03, dh + 0.04), M["red"], segs=8, outline=0)
    k.cyl("Mug", 0.04, 0.04, 0.09, (dx - 0.38, dy - 0.08, dh + 0.045), M["curtain"], segs=16)

    # ベッド（左の壁ぞい、長い向きが y）
    bx, by, bw, bl, bh = LX + 0.55, 0.15, 1.0, 2.0, 0.42
    k.box("BedFrame", (bw + 0.06, bl + 0.06, 0.22), (bx, by, 0.11), M["white"], bevel=0.02)
    k.box("BedHead", (bw + 0.06, 0.06, 0.85), (bx, by + bl / 2 + 0.03, 0.42), M["white"], bevel=0.02)
    k.box("Mattress", (bw, bl, 0.16), (bx, by, 0.30), M["white"], bevel=0.03)
    k.box("Duvet", (bw + 0.08, bl * 0.68, 0.08), (bx, by - bl * 0.16, bh - 0.02), M["duvet"], bevel=0.035)
    k.ball("Pillow", (0.32, 0.2, 0.07), (bx, by + bl / 2 - 0.25, bh + 0.02), M["white"], segs=16)
    # たこ焼きクッション（好物）
    _takoyaki_parts(k, M, bx + 0.12, by + 0.35, bh + 0.11)

    # 丸いラグ（人の足元）
    k.cyl("Rug", 1.05, 1.05, 0.015, (0, 0, 0.008), M["rug"], segs=48, outline=0.003)
    k.cyl("RugInner", 0.75, 0.75, 0.004, (0, 0, 0.017), M["white"], segs=48, outline=0)

    seats = []
    for i in (-1, 0, 1):
        seats += [bx + bw / 2 - 0.12, by - 0.2 + i * 0.45, bh]
    return k.finish(location, rotation_z, HUMAN_SCALE * scale,
                    rug=[0, 0, 0.02], bed_seats=seats, desk_top=[dx + 0.05, dy - 0.1, dh], pi=[px, py, dh + 0.04])
