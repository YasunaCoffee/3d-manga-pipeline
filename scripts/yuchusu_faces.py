"""ゆうちゅすの表情テクスチャを作る（basecolor_cel_<表情>.png）。
目と口はテクスチャに描かれているので、表情は「正面から見た顔」に漫画の目や口を描き、
yuchusu_facemap.py が書いた対応表でテクスチャへ貼り込んで作る。
手前に前髪があるところは奥行きで見分け、髪には描かない。

使い方: .venv/bin/python scripts/yuchusu_faces.py assets/yuchusu [--preview]
  --preview … テクスチャを作らず、正面の顔に重ねた見本（face_preview.png）だけ作る

表情を足すときは EXPRESSIONS に関数を足す。座標は face_front.png（2048px）の上のピクセル。
"""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

D = sys.argv[1]
PREVIEW = "--preview" in sys.argv

# face_front.png の上の目印（px）。ER は画面の左に写る目（ゆうちゅすの右目）
ER, EL = (758, 1200), (1251, 1198)
MOUTH = (990, 1488)
LINE = (52, 30, 34, 255)          # 線（まつ毛の色に合わせた焦げ茶）
MOUTH_IN = (150, 40, 52, 255)     # 口の中
TONGUE = (238, 120, 130, 255)
BLUSH = (246, 120, 140, 150)
TEAR = (120, 200, 255, 230)
GLOOM = (90, 110, 200, 200)       # ガーンの縦線
W = 16                            # 線の太さ


def _skin():
    im = np.asarray(Image.open(os.path.join(D, "face_front.png")).convert("RGB"))
    a = im[1320:1370, 700:820].reshape(-1, 3)         # 目の下の頬（目のまわりと同じ色）
    return tuple(int(v) for v in np.median(a, 0)) + (255,)


SKIN = _skin()


def _soft_fill(d, box, blur=22):
    """肌の色で塗る。ふちをぼかして、まわりの肌となじませる。"""
    img = d._image
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).ellipse(box, fill=255)
    m = m.filter(ImageFilter.GaussianBlur(blur))
    m = Image.fromarray(np.clip(np.asarray(m).astype(int) * 2, 0, 255).astype(np.uint8))   # 中はしっかり消す
    lay = Image.new("RGBA", img.size, SKIN)
    lay.putalpha(m)
    img.alpha_composite(lay)


def erase_eyes(d, which=("R", "L")):
    """元の目（まつ毛ごと）を肌の色で消す。"""
    if "R" in which:
        _soft_fill(d, [ER[0] - 205, ER[1] - 140, ER[0] + 160, ER[1] + 105])
    if "L" in which:
        _soft_fill(d, [EL[0] - 160, EL[1] - 140, EL[0] + 200, EL[1] + 105])


def erase_mouth(d):
    _soft_fill(d, [MOUTH[0] - 75, MOUTH[1] - 32, MOUTH[0] + 75, MOUTH[1] + 32], 12)


def arc(d, c, rx, ry, a0, a1, w=W, col=LINE):
    d.arc([c[0] - rx, c[1] - ry, c[0] + rx, c[1] + ry], a0, a1, fill=col, width=w)


def blush(d):
    for c in (ER, EL):
        d.ellipse([c[0] - 105, c[1] + 95, c[0] + 105, c[1] + 160], fill=BLUSH)
        for i in range(-2, 3):                          # 斜線
            x = c[0] + i * 36
            d.line([x + 14, c[1] + 105, x - 14, c[1] + 150], fill=(220, 70, 100, 220), width=7)


def open_mouth(d, w=120, h=90, tongue=True, cy=0):
    x, y = MOUTH[0], MOUTH[1] + cy
    box = [x - w / 2, y - h * 0.35, x + w / 2, y + h * 0.65]
    d.chord(box, 0, 180, fill=MOUTH_IN)               # 下が丸い「D」形
    d.line([box[0], y - h * 0.35 + h / 2, box[2], y - h * 0.35 + h / 2], fill=LINE, width=W - 4)
    if tongue:
        d.chord([x - w * 0.3, y + h * 0.15, x + w * 0.3, y + h * 0.6], 180, 360, fill=TONGUE)
    d.arc(box, 0, 180, fill=LINE, width=W - 4)


SCLERA = (236, 238, 244, 255)
IRIS = (205, 180, 60, 255)        # ゆうちゅすの黄色い瞳
IRIS_DARK = (120, 92, 30, 255)


def _wobble(cx, cy, r, n=14, amp=0.22, seed=0):
    """ふちがガタガタの丸（うつろな瞳）。"""
    rnd = np.random.default_rng(seed)
    return [(cx + r * (1 + amp * rnd.uniform(-1, 1)) * 0.8 * math.cos(2 * math.pi * i / n),
             cy + r * (1 + amp * rnd.uniform(-1, 1)) * math.sin(2 * math.pi * i / n)) for i in range(n)]


def _heart(cx, cy, s):
    pts = []
    for i in range(40):
        t = 2 * math.pi * i / 40
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * s / 16, cy - y * s / 16))
    return pts


def _spiral(d, cx, cy, r, col, w):
    pts = [(cx + r * t / 12 * math.cos(t), cy + r * t / 12 * math.sin(t)) for t in np.linspace(0.3, 12, 120)]
    d.line(pts, fill=col, width=w, joint="curve")


def eye(d, c, side, kind="round", look=(0, 0), lid=0.0, lid_tilt=0.0, iris=IRIS, rx=105, ry=82):
    """漫画の目を1つ描く。side は外側の向き（画面の左の目が -1、右の目が +1）。
    kind: round（ふつう）/ sparkle（キラキラ）/ heart / spiral / hollow（うつろ）/ dot（点）
    look: 黒目のずれ（rx に対する割合）。lid: 上まぶたが下りる量（0〜1）。lid_tilt: まぶたの傾き（+ で内側が下がる＝怒り）"""
    img = d._image
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    box = [c[0] - rx, c[1] - ry, c[0] + rx, c[1] + ry]
    ld.ellipse(box, fill=SCLERA)
    ix, iy = c[0] + look[0] * rx, c[1] + look[1] * ry + 8
    if kind in ("round", "sparkle"):
        r = 62 if kind == "round" else 70
        ld.ellipse([ix - r * 0.85, iy - r, ix + r * 0.85, iy + r], fill=IRIS_DARK)
        ld.ellipse([ix - r * 0.7, iy - r * 0.85, ix + r * 0.7, iy + r * 0.85], fill=iris)
        ld.ellipse([ix - 22, iy - 30, ix + 22, iy + 30], fill=LINE)
        hl = (255, 255, 255, 255)
        ld.ellipse([ix - 34 * side - 20, iy - 50, ix - 34 * side + 18, iy - 6], fill=hl)
        if kind == "sparkle":
            ld.ellipse([ix + 28 * side - 12, iy + 18, ix + 28 * side + 12, iy + 42], fill=hl)
            sx, sy = ix - 10 * side, iy - 5
            ld.polygon([(sx, sy - 38), (sx + 9, sy - 9), (sx + 38, sy), (sx + 9, sy + 9), (sx, sy + 38),
                        (sx - 9, sy + 9), (sx - 38, sy), (sx - 9, sy - 9)], fill=hl)
    elif kind == "heart":
        ld.ellipse([ix - 60, iy - 68, ix + 60, iy + 68], fill=(170, 40, 140, 255))
        ld.polygon(_heart(ix, iy - 4, 40), fill=(255, 255, 255, 255))
    elif kind == "spiral":
        _spiral(ld, ix, iy, 58, (120, 170, 30, 255), 11)
    elif kind == "hollow":
        ld.polygon(_wobble(ix, iy, 58, seed=1 if side < 0 else 2), fill=(120, 120, 128, 255))
        ld.polygon(_wobble(ix, iy, 30, seed=3 if side < 0 else 4), fill=LINE)
    elif kind == "dot":
        ld.ellipse([ix - 16, iy - 16, ix + 16, iy + 16], fill=LINE)
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).ellipse(box, fill=255)
    top = c[1] - ry + lid * 2 * ry
    if lid > 0 or lid_tilt:
        # まぶた: 線より上を消す（傾きつき）
        inner, outer = top + lid_tilt * ry, top - lid_tilt * ry
        lx, rx_ = (c[0] - rx - 5, c[0] + rx + 5)
        yl, yr = (outer, inner) if side < 0 else (inner, outer)
        ImageDraw.Draw(mask).polygon([(lx - 10, c[1] - ry - 40), (rx_ + 10, c[1] - ry - 40), (rx_ + 10, yr), (lx - 10, yl)], fill=0)
    lay.putalpha(Image.fromarray(np.minimum(np.asarray(lay.getchannel("A")), np.asarray(mask))))
    img.alpha_composite(lay)
    # 線: 上まつ毛（太く、外側にはね）と下のふち
    if lid > 0 or lid_tilt:
        d.line([(lx, yl), (rx_, yr)], fill=LINE, width=W + 10)
        ox, oy = (lx, yl) if side < 0 else (rx_, yr)
    else:
        arc(d, c, rx + 4, ry + 4, 185, 355, W + 10)
        ox, oy = c[0] + side * (rx - 2), c[1] - 22
    d.polygon([(ox, oy - 14), (ox + side * 48, oy - 34), (ox + side * 8, oy + 16)], fill=LINE)   # はね
    arc(d, c, rx - 6, ry, 35, 145, W - 6)


def both_eyes(d, **kw):
    erase_eyes(d)
    lk = kw.pop("look", (0, 0))
    eye(d, ER, -1, look=lk, **kw)
    eye(d, EL, +1, look=lk, **kw)


def sweat(d, x=1380, y=1010, s=1.0):
    d.polygon([(x, y - 60 * s), (x + 30 * s, y), (x, y + 25 * s), (x - 30 * s, y)], fill=TEAR)
    d.ellipse([x - 30 * s, y - 20 * s, x + 30 * s, y + 30 * s], fill=TEAR)


# ---------------------------------------------------------------- 表情
def smile(d):            # にっこり（^ ^ と開いた口）
    erase_eyes(d)
    erase_mouth(d)
    for c in (ER, EL):
        arc(d, (c[0], c[1] + 30), 95, 75, 200, 340, W + 4)
    open_mouth(d, 150, 115)
    blush(d)


def happy(d):            # わくわく（元の目のまま、口を開けて照れ）
    erase_mouth(d)
    open_mouth(d, 140, 105)
    blush(d)


def shock(d):            # ガーン（うつろな瞳、縦に開いた口、目のあいだに縦線）
    both_eyes(d, kind="hollow", rx=112, ry=95)
    erase_mouth(d)
    x, y = MOUTH
    d.ellipse([x - 48, y - 40, x + 48, y + 95], fill=MOUTH_IN, outline=LINE, width=W - 4)
    for i in range(6):                                  # 縦線
        xx = 930 + i * 26
        d.line([xx, 1130, xx, 1270], fill=GLOOM, width=10)
    sweat(d)


def cry(d):              # 号泣（> < と滝の涙、波の口）
    erase_eyes(d)
    erase_mouth(d)
    s = 85
    d.line([ER[0] - s, ER[1] - 55, ER[0] + s * 0.7, ER[1], ER[0] - s, ER[1] + 55], fill=LINE, width=W + 6, joint="curve")
    d.line([EL[0] + s, EL[1] - 55, EL[0] - s * 0.7, EL[1], EL[0] + s, EL[1] + 55], fill=LINE, width=W + 6, joint="curve")
    for c in (ER, EL):
        d.polygon([(c[0] - 40, c[1] + 50), (c[0] + 40, c[1] + 50), (c[0] + 60, c[1] + 330), (c[0] - 60, c[1] + 330)], fill=TEAR)
    x, y = MOUTH
    pts = [(x - 75 + i * 15, y + 18 + (12 if i % 2 else -12)) for i in range(11)]
    d.chord([x - 75, y - 20, x + 75, y + 80], 180, 360, fill=MOUTH_IN)
    d.line(pts, fill=LINE, width=W - 4, joint="curve")


def deadpan(d):          # 真顔（点の目と一本線の口）
    erase_eyes(d)
    erase_mouth(d)
    for c in (ER, EL):
        d.ellipse([c[0] - 22, c[1] - 22, c[0] + 22, c[1] + 22], fill=LINE)
    d.line([MOUTH[0] - 45, MOUTH[1], MOUTH[0] + 45, MOUTH[1]], fill=LINE, width=W - 2)


def angry(d):            # ぷんすか（内側が下がったまぶた、への字の口、怒りマーク）
    both_eyes(d, lid=0.25, lid_tilt=0.35, look=(0, 0.1))
    erase_mouth(d)
    arc(d, (MOUTH[0], MOUTH[1] + 30), 55, 32, 200, 340, W - 2)
    x, y = 1360, 900                                   # 怒りマーク
    for a in range(4):
        t = math.radians(45 + 90 * a)
        cx, cy = x + 45 * math.cos(t), y + 45 * math.sin(t)
        arc(d, (cx, cy), 32, 32, math.degrees(t) + 120, math.degrees(t) + 240, 14, (215, 40, 60, 255))


def wink(d):             # ウインク（左の目は閉じてまつ毛、星が飛ぶ）
    erase_eyes(d)
    erase_mouth(d)
    eye(d, ER, -1, kind="sparkle")
    arc(d, (EL[0], EL[1] - 10), 100, 55, 20, 160, W + 8)          # 閉じた目（下向きの弧）
    for k in range(3):                                            # まつ毛
        t = math.radians(40 + 50 * k)
        x0, y0 = EL[0] + 100 * math.cos(t), EL[1] - 10 + 55 * math.sin(t)
        d.line([x0, y0, x0 + 26 * math.cos(t), y0 + 26 * math.sin(t)], fill=LINE, width=W - 2)
    x, y = EL[0] + 150, EL[1] + 70
    pts = [(x + (44 if i % 2 == 0 else 18) * math.cos(math.radians(-90 + 36 * i)),
            y + (44 if i % 2 == 0 else 18) * math.sin(math.radians(-90 + 36 * i))) for i in range(10)]
    d.polygon(pts, fill=(60, 110, 230, 255))
    open_mouth(d, 130, 95)


def sparkle(d):          # キラキラ（大きな瞳に星のハイライト）
    both_eyes(d, kind="sparkle", rx=115, ry=92)
    erase_mouth(d)
    open_mouth(d, 140, 105)
    blush(d)


def heart(d):            # ハート目
    both_eyes(d, kind="heart", rx=110, ry=88)
    erase_mouth(d)
    open_mouth(d, 150, 115)
    blush(d)


def dizzy(d):            # ぐるぐる目（目を回す）
    both_eyes(d, kind="spiral", rx=110, ry=88)
    erase_mouth(d)
    x, y = MOUTH
    d.line([(x - 60 + i * 15, y + (10 if i % 2 else -10)) for i in range(9)], fill=LINE, width=W - 4, joint="curve")
    for i in range(6):
        xx = 930 + i * 26
        d.line([xx, 1130, xx, 1260], fill=GLOOM, width=10)
    sweat(d)


def jito(d):             # ジト目（半分閉じたまぶた、小さな口）
    both_eyes(d, lid=0.48, look=(0, 0.25))
    erase_mouth(d)
    d.line([MOUTH[0] - 35, MOUTH[1] + 4, MOUTH[0] + 35, MOUTH[1] - 4], fill=LINE, width=W - 4)


def side(d):             # 横目（黒目を寄せて、気まずい汗）
    both_eyes(d, lid=0.3, look=(0.42, 0.1))
    erase_mouth(d)
    arc(d, (MOUTH[0] + 15, MOUTH[1] + 20), 40, 22, 200, 340, W - 4)
    sweat(d, 1400, 1080, 0.9)


def shy(d):              # 照れ（元の目、波の口、赤面）
    erase_mouth(d)
    x, y = MOUTH
    d.line([(x - 45 + i * 15, y + (8 if i % 2 else -8)) for i in range(7)], fill=LINE, width=W - 4, joint="curve")
    blush(d)


EXPRESSIONS = {"smile": smile, "happy": happy, "sparkle": sparkle, "heart": heart, "wink": wink,
               "shy": shy, "jito": jito, "side": side, "angry": angry, "shock": shock, "dizzy": dizzy,
               "cry": cry, "deadpan": deadpan}


# ---------------------------------------------------------------- 貼り込み
def _raster(tri, size):
    """三角形（3×2, px）に入るピクセルと重心座標。"""
    x0, y0 = np.floor(tri.min(0)).astype(int)
    x1, y1 = np.ceil(tri.max(0)).astype(int)
    x0, y0 = max(x0, 0), max(y0, 0)
    x1, y1 = min(x1, size - 1), min(y1, size - 1)
    if x1 < x0 or y1 < y0:
        return None
    gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
    a, b, c = tri
    den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
    if abs(den) < 1e-9:
        return None
    w0 = ((b[1] - c[1]) * (gx - c[0]) + (c[0] - b[0]) * (gy - c[1])) / den
    w1 = ((c[1] - a[1]) * (gx - c[0]) + (a[0] - c[0]) * (gy - c[1])) / den
    w2 = 1 - w0 - w1
    m = (w0 >= -0.02) & (w1 >= -0.02) & (w2 >= -0.02)    # 縁を少し広げて継ぎ目のすき間をなくす
    if not m.any():
        return None
    return gx[m].astype(int), gy[m].astype(int), np.stack([w0[m], w1[m], w2[m]], 1)


REGION = (440, 830, 1580, 1730)   # 表情シールに使う正面の絵の範囲（px）。目・眉・汗・涙・口が入る
GRID = (96, 76)                   # シールの細かさ（横・縦の頂点数）
LIFT = 0.07                       # 顔の面からシールを浮かせる距離（単位）


def zbuffer(fm):
    """正面から見た、一番手前の面の奥行き（px ごと）。"""
    xy, depth, S = fm["xy"], fm["depth"], int(fm["S"])
    zbuf = np.full((S, S), np.inf)
    for t in range(len(xy)):
        r = _raster(xy[t], S)
        if r is None:
            continue
        px, py, w = r
        np.minimum.at(zbuf, (py, px), w @ depth[t])
    return zbuf


def save_noline(fm, zbuf):
    """目と口のまわりの頂点（表情を付けたとき、くぼみの縁の輪郭線を消す）。"""
    S = int(fm["S"])
    m = Image.new("L", (S, S), 0)
    md = ImageDraw.Draw(m)
    for box in ([ER[0] - 215, ER[1] - 185, ER[0] + 170, ER[1] + 110], [EL[0] - 170, EL[1] - 185, EL[0] + 225, EL[1] + 110],
                [MOUTH[0] - 85, MOUTH[1] - 40, MOUTH[0] + 85, MOUTH[1] + 40]):
        md.ellipse(box, fill=255)
    mk = np.asarray(m) > 0
    pv = fm["vxy"].astype(int).clip(0, S - 1)
    near = fm["vdepth"] <= zbuf[pv[:, 1], pv[:, 0]] + 0.4          # 後ろ髪は除く
    noline = fm["vid"][mk[pv[:, 1], pv[:, 0]] & near]
    np.save(os.path.join(D, "face_noline.npy"), noline)
    print("noline verts", len(noline))


def save_decal(fm, zbuf):
    """顔の前に浮かせる、なめらかな表情シールの形（骨の座標）。
    顔の奥行きを多項式でならし、前髪（手前に出たところ）と目のくぼみ（奥のところ）は外して当てはめる。
    前髪はシールより手前にあるので、髪の毛は表情の上にちゃんと重なる。"""
    S, SCALE, f = int(fm["S"]), float(fm["SCALE"]), fm["face"]
    x0, y0, x1, y1 = REGION
    gx, gy = np.meshgrid(np.linspace(x0, x1, GRID[0]), np.linspace(y0, y1, GRID[1]))
    # 当てはめに使う点（細かめに取る）
    sx, sy = np.meshgrid(np.arange(x0 - 60, x1 + 60, 8), np.arange(y0 - 60, y1 + 60, 8))
    sx, sy = sx.ravel(), sy.ravel()
    sz = zbuf[sy.clip(0, S - 1), sx.clip(0, S - 1)]
    ok = np.isfinite(sz)
    sx, sy, sz = sx[ok], sy[ok], sz[ok]

    def basis(x, y):
        u, v = (x - 1000) / 600, (y - 1300) / 600
        return np.stack([u ** i * v ** j for i in range(5) for j in range(5 - i)], -1)

    keep = np.ones(len(sz), bool)
    for _ in range(6):
        coef, *_ = np.linalg.lstsq(basis(sx[keep], sy[keep]), sz[keep], rcond=None)
        r = sz - basis(sx, sy) @ coef
        keep = (r > -0.06) & (r < 0.06)                # 前髪・くぼみを外す
    gz = basis(gx.ravel(), gy.ravel()) @ coef - LIFT
    X = f[0] + (gx.ravel() / S - 0.5) * SCALE
    Z = f[2] - (gy.ravel() / S - 0.5) * SCALE
    world = np.c_[X, gz, Z, np.ones(len(X))]
    local = (world @ np.asarray(fm["arm_inv"]).T)[:, :3]
    nx, ny = GRID
    quads = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]
    uv = np.c_[(gx.ravel() - x0) / (x1 - x0), 1 - (gy.ravel() - y0) / (y1 - y0)]
    np.savez(os.path.join(D, "face_decal.npz"), verts=local, quads=np.array(quads), uv=uv)
    print("decal", len(local), "verts, fit on", int(keep.sum()), "/", len(keep), "points")


def main():
    front = Image.open(os.path.join(D, "face_front.png")).convert("RGBA")
    if PREVIEW:
        tiles = []
        for name, fn in EXPRESSIONS.items():
            ov = Image.new("RGBA", front.size, (0, 0, 0, 0))
            fn(ImageDraw.Draw(ov))
            im = Image.alpha_composite(front, ov).crop((450, 700, 1550, 1800)).resize((440, 440))
            ImageDraw.Draw(im).text((10, 10), name, fill=(0, 0, 0, 255))
            tiles.append(im)
        sheet = Image.new("RGB", (440 * 4, 440 * ((len(tiles) + 3) // 4)), "white")
        for i, t in enumerate(tiles):
            sheet.paste(t, ((i % 4) * 440, (i // 4) * 440))
        sheet.save(os.path.join(D, "face_preview.png"))
        print("saved face_preview.png")
        return
    fm = np.load(os.path.join(D, "facemap.npz"))
    zbuf = zbuffer(fm)
    save_noline(fm, zbuf)
    save_decal(fm, zbuf)
    for old in os.listdir(D):                     # 前の方式（テクスチャの描き替え）の残り
        if old.startswith("basecolor_cel_"):
            os.remove(os.path.join(D, old))
    for name, fn in EXPRESSIONS.items():
        ov = Image.new("RGBA", front.size, (0, 0, 0, 0))
        fn(ImageDraw.Draw(ov))
        ov.crop(REGION).save(os.path.join(D, f"face_{name}.png"))
    print("saved", len(EXPRESSIONS), "faces")


main()
