"""漫画の効果: 集中線・スピード線・擬音（描き文字）。name3d.py がページにまとめるときに使う。

ネームJSONのコマに書く:
  "fx": [
    {"type": "focus", "cx": 50, "cy": 45, "inner": 0.35, "n": 90},    # 集中線。中心はコマ内の%、inner は空ける楕円の大きさ（コマに対する割合）
    {"type": "speed", "angle": -20, "n": 60, "clear": 0.3},          # スピード線（流線）。angle は線の向き（度、右向き0・反時計回り）
    {"type": "flash", "cx": 50, "cy": 45, "inner": 0.3}              # ウニフラッシュ（白抜きの放射＋細い線）
  ],
  "sfx": [
    {"text": "ドン", "x": 80, "y": 12, "size": 120, "rot": -12, "vertical": false, "fill": "white", "grow": 1.25}
  ]   # x, y はページに対する%（フキダシと同じ）。grow は1文字ごとに大きくなる割合
"""
import math, os, random
from PIL import Image, ImageDraw, ImageFont

SFX_FONTS = [
    os.path.expanduser("~/Library/Fonts/NotoSansJP-Black.ttf"),
    os.path.expanduser("~/Library/Fonts/NotoSansJP-ExtraBold.ttf"),
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
]
SS = 2      # 効果線は2倍で描いて縮める（線の先をなめらかにする）


def _font(size):
    for p in SFX_FONTS:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _rays(w, h, cx, cy, inner, n, rnd, width=(0.004, 0.012), jitter=0.45):
    """中心 (cx, cy) から外へ向かう細い三角形の列（マスク画像を返す）。"""
    W, H = w * SS, h * SS
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    R = math.hypot(W, H)
    rx, ry = inner * W / 2, inner * H / 2
    for _ in range(n):
        a = rnd.uniform(0, 2 * math.pi)
        k = 1 + rnd.uniform(0, jitter)                 # 線ごとに内側の端をばらつかせる
        tip = (cx * SS + math.cos(a) * rx * k, cy * SS + math.sin(a) * ry * k)
        da = rnd.uniform(*width)
        p1 = (cx * SS + math.cos(a - da) * R, cy * SS + math.sin(a - da) * R)
        p2 = (cx * SS + math.cos(a + da) * R, cy * SS + math.sin(a + da) * R)
        d.polygon([tip, p1, p2], fill=255)
    return m.resize((w, h), Image.LANCZOS)


def focus_lines(canvas, box, cx=50, cy=50, inner=0.35, n=90, seed=1, color=(0, 0, 0)):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    m = _rays(w, h, w * cx / 100, h * cy / 100, inner, n, random.Random(seed))
    canvas.paste(color, (x0, y0), m)


def flash(canvas, box, cx=50, cy=50, inner=0.3, n=70, seed=2):
    """ウニフラッシュ: 外側を黒い放射で埋め、白い細い線を重ねる。"""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    rnd = random.Random(seed)
    black = _rays(w, h, w * cx / 100, h * cy / 100, inner * 1.15, n * 2, rnd, width=(0.02, 0.05), jitter=0.25)
    canvas.paste((0, 0, 0), (x0, y0), black)
    white = _rays(w, h, w * cx / 100, h * cy / 100, inner * 1.3, n, rnd, width=(0.002, 0.006), jitter=0.6)
    canvas.paste((255, 255, 255), (x0, y0), white)


def speed_lines(canvas, box, angle=0, n=60, clear=0.0, seed=3, color=(0, 0, 0)):
    """平行なスピード線。clear>0 ならコマの中央をその割合だけ空ける。"""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    W, H = w * SS, h * SS
    rnd = random.Random(seed)
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    a = math.radians(-angle)
    ux, uy = math.cos(a), math.sin(a)                 # 線の向き
    px, py = -uy, ux                                  # 線に直交する向き
    R = math.hypot(W, H)
    cxs, cys = W / 2, H / 2
    for _ in range(n):
        off = rnd.uniform(-R / 2, R / 2)
        if clear and abs(off) < clear * R / 2 * rnd.uniform(0.7, 1.0):
            continue
        start = rnd.uniform(-R / 2, R / 4)
        length = rnd.uniform(0.3, 0.9) * R
        t = rnd.uniform(1.0, 4.0) * SS               # 太さ
        sx, sy = cxs + px * off + ux * start, cys + py * off + uy * start
        ex, ey = sx + ux * length, sy + uy * length
        d.polygon([(sx, sy), (ex + px * t, ey + py * t), (ex - px * t, ey - py * t)], fill=255)
    canvas.paste(color, (x0, y0), m.resize((w, h), Image.LANCZOS))


def sfx(canvas, text, x, y, page_w, page_h, size=110, rot=0, vertical=False, fill="white",
        stroke=None, grow=1.0, seed=4):
    """描き文字の擬音。白（または色）の文字を太い黒で縁取り、1文字ずつ少し傾けて並べる。"""
    rnd = random.Random(seed)
    stroke = stroke or max(4, int(size * 0.12))
    glyphs = []
    s = size
    for ch in text:
        f = _font(int(s))
        pad = stroke * 2 + int(s * 0.2)
        g = Image.new("RGBA", (int(s * 1.4) + pad * 2, int(s * 1.4) + pad * 2), (0, 0, 0, 0))
        dd = ImageDraw.Draw(g)
        c = (g.width / 2, g.height / 2)
        dd.text(c, ch, font=f, anchor="mm", fill=(0, 0, 0, 255), stroke_width=stroke + max(2, stroke // 3),
                stroke_fill=(255, 255, 255, 255))           # いちばん外に白いふち（背景から浮かせる）
        dd.text(c, ch, font=f, anchor="mm", fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0, 255))
        g = g.rotate(rnd.uniform(-10, 10), resample=Image.BICUBIC, expand=True)
        glyphs.append((g, s))
        s *= grow
    step = [gs * (0.82 if ch not in "ーッっ〜！!" else 0.7) for (_, gs), ch in zip(glyphs, text)]
    if vertical:
        Wt = max(g.width for g, _ in glyphs)
        Ht = int(sum(step) + glyphs[-1][0].height)
    else:
        Wt = int(sum(step) + glyphs[-1][0].width)
        Ht = max(g.height for g, _ in glyphs)
    layer = Image.new("RGBA", (Wt, Ht), (0, 0, 0, 0))
    pos = 0.0
    for (g, gs), st in zip(glyphs, step):
        if vertical:
            layer.alpha_composite(g, (int((Wt - g.width) / 2 + rnd.uniform(-0.06, 0.06) * gs), int(pos)))
        else:
            layer.alpha_composite(g, (int(pos), int((Ht - g.height) / 2 + rnd.uniform(-0.08, 0.08) * gs)))
        pos += st
    layer = layer.rotate(rot, resample=Image.BICUBIC, expand=True)
    cx, cy = page_w * x / 100, page_h * y / 100
    canvas.paste(layer, (int(cx - layer.width / 2), int(cy - layer.height / 2)), layer)


def apply_panel_fx(canvas, box, panel):
    for i, e in enumerate(panel.get("fx", [])):
        t = e.get("type")
        kw = {k: v for k, v in e.items() if k != "type"}
        kw.setdefault("seed", i + 1)
        if t == "focus":
            focus_lines(canvas, box, **kw)
        elif t == "flash":
            flash(canvas, box, **kw)
        elif t == "speed":
            speed_lines(canvas, box, **kw)


def apply_sfx(canvas, panel, page_w, page_h):
    for i, e in enumerate(panel.get("sfx", [])):
        kw = dict(e)
        kw.setdefault("seed", 10 + i)
        sfx(canvas, kw.pop("text"), kw.pop("x"), kw.pop("y"), page_w, page_h, **kw)
