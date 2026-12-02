"""ネームJSON（aituber-tukuru と同じ書式）から、ポトケの3Dネーム画を作る。

1. Blender（アドオンのソケット localhost:9876）に potoke.py と name3d_blender.py を流し、コマごとに描画する。
2. ページの大きさ（1086×1448）にコマを並べ、枠線とフキダシ（縦書きのセリフ）を重ねる。

使い方:
  python3 scripts/name3d.py names/potoke-sample.json            # 描画してページにまとめる
  python3 scripts/name3d.py names/potoke-sample.json --compose-only   # 描画済みのコマでまとめ直すだけ
  python3 scripts/name3d.py names/yuchusu-karada.json --pages 1      # 1ページ目だけ
出力: renders/name3d/<stem>-p<N>-c<M>.png（コマ）、<stem>-p<N>-name3d.png（ページ）、
      <stem>-p<N>-check.png（人物の顔と手を拡大して並べた確認シート）、<stem>-marks.json（その位置）
"""
import argparse, json, math, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from bl_send import send  # noqa: E402
from manga_fx import apply_panel_fx, apply_sfx  # noqa: E402

PAGE_W, PAGE_H = 1086, 1448          # aituber-tukuru の完成基準
GUTTER = 7                            # コマのすき間（片側、px）
BORDER = 4
FONT_CANDIDATES = [
    os.path.expanduser("~/dev/aituber-tukuru/tools/ShipporiAntique-Regular.ttf"),
    "/System/Library/Fonts/ヒラギノ明朝 ProN.ttc",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
]
ROTATE = {"〜", "～", "→", "←"}    # 縦書き用の字形がフォントにない字は、横書きの字を90度回して置く
VERTICAL = {"…": "︙", "ー": "丨", "、": "︑", "。": "︒", "（": "︵", "）": "︶", "「": "﹁", "」": "﹂"}


def preflight(name):
    """描く前の確認: Blender につながるか、ゆうちゅすのモデルがあるか、ポーズ名が正しいか。"""
    import re, socket
    problems, warnings = [], []
    try:
        socket.create_connection(("localhost", 9876), timeout=3).close()
    except OSError:
        problems.append("Blender に接続できません。Blender を起動し、サイドバーの BlenderMCP で Connect を押してください（localhost:9876）。")
    uses_yu = any(f.get("who") in YUCHUSU_NAMES for pg in name["pages"] for pn in pg["panels"] for f in pn.get("figures", [])) \
        or any(pn.get("stage", {}).get("yuchusu") for pg in name["pages"] for pn in pg["panels"])
    model = yuchusu_model(name)
    blend = os.path.join(ROOT, "assets", "yuchusu", "yuchusu.blend")
    if uses_yu and model == "charakuru":
        if not os.path.exists(CHARAKURU_BLEND):
            problems.append("assets/charakuru/charakuru_cel.blend がありません。作り方は scripts/charakuru_build.py の使い方を参照。")
    elif uses_yu and not os.path.exists(blend):
        problems.append("assets/yuchusu/yuchusu.blend がありません。sh scripts/yuchusu_setup.sh <model.usdz> で作ってください。")
    elif uses_yu and not os.path.exists(os.path.join(ROOT, "assets", "yuchusu", "basecolor_cel.png")):
        warnings.append("basecolor_cel.png がないので、平塗りではなく元のテクスチャで描きます。")
    src = open(os.path.join(ROOT, "scripts", "yuchusu_pose.py"), encoding="utf-8").read()
    poses = set(re.findall(r'^    "(\w+)":', src[src.index("POSES = {"):], re.M)) | {"back"}
    if model == "charakuru":
        cs = open(os.path.join(ROOT, "scripts", "charakuru_blender.py"), encoding="utf-8").read()
        faces = set(re.findall(r'^    "(\w+)": \{', cs[cs.index("FACES = {"):], re.M))
    else:
        yd = os.path.join(ROOT, "assets", "yuchusu")
        faces = {f[5:-4] for f in os.listdir(yd) if f.startswith("face_") and f.endswith(".png")} if os.path.isdir(yd) else set()
    for pi, pg in enumerate(name["pages"], 1):
        for ci, pn in enumerate(pg["panels"], 1):
            specs = [f for f in pn.get("figures", []) if f.get("who") in YUCHUSU_NAMES] + pn.get("stage", {}).get("yuchusu", [])
            for f in specs:
                if f.get("pose", "stand") not in poses:
                    warnings.append(f"p{pi}c{ci}: ポーズ「{f.get('pose')}」はありません（stand で描きます）。使えるもの: {', '.join(sorted(poses))}")
                if f.get("face") and f["face"] not in faces and not (model == "charakuru" and ("+" in f["face"] or ":" in f["face"])):
                    warnings.append(f"p{pi}c{ci}: 表情「{f['face']}」はありません（元の顔で描きます）。使えるもの: {', '.join(sorted(faces)) or 'なし（scripts/yuchusu_setup.sh で作る）'}")
    for w in warnings:
        print("注意:", w)
    if problems:
        sys.exit("\n".join("止めました: " + p for p in problems))


YUCHUSU_NAMES = {"ゆうちゅす", "yuchusu", "youchusu", "YOUCHUSU"}
CHARAKURU_BLEND = os.path.join(ROOT, "assets", "charakuru", "charakuru_cel.blend")


def yuchusu_model(name):
    """ゆうちゅすに使うモデル。ネームの "yuchusu_model" で選ぶ（"charakuru" か "tripo"）。
    指定がなければ、Charakuru 版（assets/charakuru/charakuru_cel.blend）があればそれを使う。"""
    m = name.get("yuchusu_model")
    if m:
        return m
    return "charakuru" if os.path.exists(CHARAKURU_BLEND) else "tripo"
CHECK_LABEL = {"face": "顔", "hand_r": "右手", "hand_l": "左手"}


def check_sheet(name, out_dir, stem, pages):
    """描いたコマから、人物の顔と手のまわりを切り抜いて1枚に並べる（手の崩れ・顔の切れを見落とさないため）。"""
    mp = os.path.join(out_dir, f"{stem}-marks.json")
    if not os.path.exists(mp):
        return []
    marks = json.load(open(mp, encoding="utf-8"))
    outs = []
    for pi, page in enumerate(name["pages"], start=1):
        if pages and pi not in pages:
            continue
        tiles = []
        for ci, _ in enumerate(page["panels"], start=1):
            src = os.path.join(out_dir, f"{stem}-p{pi}-c{ci}.png")
            if not os.path.exists(src):
                continue
            im = Image.open(src).convert("RGB")
            pad = im.height // 2                       # はみ出した切り抜きは白で埋める
            padded = Image.new("RGB", (im.width + pad * 2, im.height + pad * 2), "white")
            padded.paste(im, (pad, pad))
            for m in marks.get(f"p{pi}c{ci}", []):
                r = int(im.height * m.get("r", 0.14))
                r = max(r, 24)
                cx, cy = m["x"] * im.width, m["y"] * im.height
                box = [int(v) + pad for v in (cx - r, cy - r, cx + r, cy + r)]
                tile = padded.crop(box).resize((260, 260), Image.LANCZOS)
                tiles.append((f"c{ci} {m['who']} {CHECK_LABEL.get(m['key'], m['key'])}", tile))
        if not tiles:
            continue
        cols = 4
        rows = (len(tiles) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * 270 + 10, rows * 296 + 10), "white")
        d = ImageDraw.Draw(sheet)
        for i, (label, tile) in enumerate(tiles):
            x, y = 10 + (i % cols) * 270, 10 + (i // cols) * 296
            d.text((x, y), label, font=font(18), fill="black")
            sheet.paste(tile, (x, y + 26))
        out = os.path.join(out_dir, f"{stem}-p{pi}-check.png")
        sheet.save(out)
        outs.append(out)
    return outs


def render_panels(name_path, out_dir, stem, pages, style=None):
    name = json.load(open(name_path, encoding="utf-8"))
    code = "POTOKE_ONLY_BUILD = True\n"
    code += open(os.path.join(ROOT, "scripts", "potoke.py"), encoding="utf-8").read()
    code += (f"\nNAME_PATH = {name_path!r}\nOUT_DIR = {out_dir!r}\nSTEM = {stem!r}\n"
             f"PAGE_W, PAGE_H = {PAGE_W}, {PAGE_H}\nPAGES = {pages!r}\n"
             f"PROPS_DIR = {os.path.join(ROOT, 'scripts', 'props')!r}\n"
             f"SCRIPTS_DIR = {os.path.join(ROOT, 'scripts')!r}\n"
             f"YUCHUSU_BLEND = {os.path.join(ROOT, 'assets', 'yuchusu', 'yuchusu.blend')!r}\n"
             f"CHARAKURU_BLEND = {CHARAKURU_BLEND!r}\nYUCHUSU_MODEL = {yuchusu_model(name)!r}\n"
             f"CHARAKURU_STYLE = {name.get('yuchusu_style')!r}\nRENDER_STYLE = {style!r}\n")   # "anime"（線なし、既定）か "line"
    code += open(os.path.join(ROOT, "scripts", "name3d_blender.py"), encoding="utf-8").read()
    res = send("execute_code", {"code": code}, timeout=900)
    if res.get("status") != "success":
        sys.exit(f"Blender error: {json.dumps(res, ensure_ascii=False)[:2000]}")
    out = res["result"].get("result", "")
    last = [l for l in out.splitlines() if l.startswith("[")]
    return json.loads(last[-1]) if last else []


def font(size):
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def panel_box(rect):
    x0 = PAGE_W * rect["x"] / 100 + GUTTER
    y0 = PAGE_H * rect["y"] / 100 + GUTTER
    x1 = PAGE_W * (rect["x"] + rect["w"]) / 100 - GUTTER
    y1 = PAGE_H * (rect["y"] + rect["h"]) / 100 - GUTTER
    return [round(v) for v in (x0, y0, x1, y1)]


def put_rotated(canvas, ch, f, center, size):
    g = Image.new("L", (size * 2, size * 2), 0)
    ImageDraw.Draw(g).text((size, size), ch, font=f, fill=255, anchor="mm")
    g = g.rotate(-90)
    canvas.paste((0, 0, 0), (round(center[0] - size), round(center[1] - size)), g)


def draw_bubble(draw, b, fsize=30, canvas=None):
    """縦書きのフキダシ。行は右から左へ並べる。(bx, by) はフキダシの中心（ページに対する%）。"""
    lines = b["text"].split("\n")
    f = font(fsize)
    col_w, step = fsize + 8, fsize + 2
    tw = col_w * len(lines)
    th = step * max(len(l) for l in lines)
    pad_x, pad_y = fsize * 0.9, fsize * 0.8
    w, h = tw + pad_x * 2, th + pad_y * 2
    cx = min(max(PAGE_W * b["bx"] / 100, w / 2 + 4), PAGE_W - w / 2 - 4)
    cy = min(max(PAGE_H * b["by"] / 100, h / 2 + 4), PAGE_H - h / 2 - 4)
    box = [cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2]
    if b.get("who") == "caption":
        draw.rectangle(box, fill="white", outline="black", width=3)
    elif b.get("shape") == "spiky":
        pts, n = [], 22
        for i in range(n * 2):
            a = math.pi * i / n
            k = 1.28 if i % 2 == 0 else 0.95
            pts.append((cx + math.cos(a) * w / 2 * k, cy + math.sin(a) * h / 2 * k))
        draw.polygon(pts, fill="white", outline="black", width=3)
    else:
        draw.ellipse(box, fill="white", outline="black", width=3)
    x = cx + tw / 2 - col_w / 2
    for line in lines:
        y = cy - th / 2
        for ch in line:
            if ch in ROTATE and canvas is not None:
                put_rotated(canvas, ch, f, (x, y + step / 2), fsize)
            else:
                draw.text((x, y + step / 2), VERTICAL.get(ch, ch), font=f, fill="black", anchor="mm")
            y += step
        x -= col_w


TONE_WHITE, TONE_DARK, TONE_BLACK = 178, 115, 55   # 明るさ（0〜255）の区切り: 白／薄い網点／濃い網点／黒


def screentone(im):
    """カラーのコマを白黒漫画にする: 明るいところは白、中くらいは網点トーン、暗いところは濃い網点、線とごく暗いところは黒。"""
    g = im.convert("L")
    w, h = g.size

    def dots(step, r):                         # 45度に並べた網点（2倍で描いたコマに合わせた大きさ）
        t = Image.new("L", (w, h), 255)
        d = ImageDraw.Draw(t)
        for y in range(-step, h + step, step):
            off = (y // step) % 2 * step / 2
            for x in range(-step, w + step, step):
                cx, cy = x + off, y
                d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=0)
        return t
    light, dark = dots(7, 1.6), dots(7, 2.8)
    out = Image.new("L", (w, h), 255)
    # しきい値: 肌や白い服は白のまま残す（顔に網点が乗ると重たい）。ピンクや影は薄い網点、濃い色は濃い網点
    out.paste(light, mask=g.point(lambda v: 255 if TONE_DARK <= v < TONE_WHITE else 0))
    out.paste(dark, mask=g.point(lambda v: 255 if TONE_BLACK <= v < TONE_DARK else 0))
    out.paste(0, mask=g.point(lambda v: 255 if v < TONE_BLACK else 0))
    return out.convert("RGB")


def compose(name, out_dir, stem, pages, style=None, art_dir=None):
    """art_dir を渡すと、3Dで描いたコマの代わりに art_dir/p<N>-c<M>.png（画像生成AIで描き直した絵など）を使う。
    その絵は縦横比がコマと違ってもよい（コマいっぱいに合わせて中央を切り出す）。集中線は絵に描き込み済みとして足さない。"""
    outs = []
    for pi, page in enumerate(name["pages"], start=1):
        if pages and pi not in pages:
            continue
        canvas = Image.new("RGB", (PAGE_W, PAGE_H), "white")
        draw = ImageDraw.Draw(canvas)
        for ci, panel in enumerate(page["panels"], start=1):
            box = panel_box(panel["rect"])
            src = os.path.join(art_dir, f"p{pi}-c{ci}.png") if art_dir else os.path.join(out_dir, f"{stem}-p{pi}-c{ci}.png")
            if os.path.exists(src):
                im = Image.open(src).convert("RGB")
                if art_dir:
                    full = (round(PAGE_W * panel["rect"]["w"] / 100), round(PAGE_H * panel["rect"]["h"] / 100))
                    im = ImageOps.fit(im, full, Image.LANCZOS)
                # 2倍で描いたコマを、コマ全体の大きさに縮める
                full_w = round(PAGE_W * panel["rect"]["w"] / 100)
                if im.width != full_w:
                    im = im.resize((full_w, round(im.height * full_w / im.width)), Image.LANCZOS)
                # 描画はコマ全体の大きさ。すき間の分だけ中央を切り出す
                bw, bh = box[2] - box[0], box[3] - box[1]
                sx, sy = (im.width - bw) // 2, (im.height - bh) // 2
                im = im.crop((max(sx, 0), max(sy, 0), max(sx, 0) + bw, max(sy, 0) + bh)).resize((bw, bh))
                if style == "tone":
                    im = screentone(im)
                elif style == "line":
                    im = im.convert("L").point(lambda v: 255 if v > 160 else 0).convert("RGB")
                canvas.paste(im, box[:2])
            if not art_dir:
                apply_panel_fx(canvas, box, panel)      # 集中線・スピード線（コマの中だけ）
            draw.rectangle(box, outline="black", width=BORDER)
            if panel.get("money"):
                draw.text((box[0] + 8, box[1] + 6), "決", font=font(18), fill=(200, 60, 60))
        for panel in page["panels"]:
            apply_sfx(canvas, panel, PAGE_W, PAGE_H)    # 擬音はコマ枠の上に（はみ出してよい）
        for panel in page["panels"]:
            for b in panel.get("bubbles", []):
                draw_bubble(draw, b, canvas=canvas)
        out = os.path.join(out_dir, f"{stem}-p{pi}-name3d.png")
        if style in ("tone", "line"):
            canvas = canvas.convert("L").convert("RGB")      # 擬音の色も白黒に
        canvas.save(out)
        outs.append(out)
    return outs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name_json")
    ap.add_argument("--pages", type=int, nargs="*", help="描くページ番号（省略で全部）")
    ap.add_argument("--out-dir", default=os.path.join(ROOT, "renders", "name3d"))
    ap.add_argument("--compose-only", action="store_true")
    ap.add_argument("--style", choices=["color", "tone", "line"], default="color",
                    help="color=カラー（既定）、tone=白黒＋網点トーン、line=白地に黒い線だけ。出力名に -tone / -line が付く")
    ap.add_argument("--art-dir", help="描き直したコマの絵のフォルダ（p<N>-c<M>.png）。3Dは描かず、絵に台詞・擬音を重ねる。出力名に -art が付く")
    a = ap.parse_args()
    name_path = os.path.abspath(a.name_json)
    stem = os.path.splitext(os.path.basename(name_path))[0]
    style = None if a.style == "color" else a.style
    if style:
        stem += "-" + style
    name = json.load(open(name_path, encoding="utf-8"))
    os.makedirs(a.out_dir, exist_ok=True)
    if a.art_dir:
        for out in compose(name, a.out_dir, stem + "-art", a.pages, style, os.path.abspath(a.art_dir)):
            print("page:", out)
        return
    if not a.compose_only:
        preflight(name)
        infos = render_panels(name_path, a.out_dir, stem, a.pages, style)
        mp = os.path.join(a.out_dir, f"{stem}-marks.json")
        marks = json.load(open(mp, encoding="utf-8")) if os.path.exists(mp) else {}
        for info in infos:
            print(f"p{info['page']}c{info['panel']}: {info['w']}x{info['h']} 仰角{info['el']:+.0f}° 方位{info['yaw']:.0f}° "
                  f"人物{info['figures']}")
            marks[f"p{info['page']}c{info['panel']}"] = info.get("marks", [])
        json.dump(marks, open(mp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for out in compose(name, a.out_dir, stem, a.pages, style):
        print("page:", out)
    for out in check_sheet(name, a.out_dir, stem, a.pages):
        print("check:", out)


if __name__ == "__main__":
    main()
