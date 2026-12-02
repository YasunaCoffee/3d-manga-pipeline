"""漫画から作った動画に、ネームと同じ吹き出し・擬音を重ねる（name3d の描き方をそのまま使う）。
吹き出しと擬音は、それぞれ決めた時刻に「ぽんっ」と出す（小さく出て、少し大きくなってから落ち着く）。

使い方: python3 scripts/name3d_video.py <ネームJSON> <動画.mp4> <キュー.json> <出力.mp4>
キュー.json: [{"panel": [ページ, コマ], "t": [開始秒, 終了秒],
              "bubbles": {"0": {"bx": 80, "by": 20, "at": 3.3}},     # 位置（画面の%）と出す時刻（秒）。番号はネームの bubbles の順
              "sfx": {"0": {"x": 30, "y": 70, "at": 0.5}}}]           # 擬音も同じ。at を省くとカットの頭で出す
台詞と擬音の文字はネームJSONから取る。位置と時刻は動画に合わせてキューで決める（コマと構図が違うため）。
喋り出しの時刻は、音の大きさを0.1秒ごとに見て決めた（声の入っているところが大きくなる）。
"""
import json, os, subprocess, sys, tempfile
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import name3d
from manga_fx import sfx

FSIZE = 56                       # 吹き出しの字の大きさ（1080px幅の縦動画で読める大きさ）
SFX_SCALE = 1.7                  # 擬音はページより大きめに
POP = (0.4, 0.8, 1.15, 1.05, 0.97)   # 出るときの大きさ（1コマずつ）。最後に 1.0 で落ち着く


def layer(draw_fn, w, h):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw_fn(im)
    return im


def scaled(im, s):
    """im の中身を、中身の真ん中を中心に s 倍する。"""
    box = im.getbbox()
    if not box or s == 1.0:
        return im
    part = im.crop(box)
    pw, ph = max(1, round(part.width * s)), max(1, round(part.height * s))
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.alpha_composite(part.resize((pw, ph), Image.LANCZOS), (round(cx - pw / 2), round(cy - ph / 2)))
    return out


def elements(panel, cue, w, h):
    """(出す時刻, 重ね絵) を擬音・吹き出しの順に返す。"""
    name3d.PAGE_W, name3d.PAGE_H = w, h          # draw_bubble は PAGE_W/H に対する%で置く
    start = cue["t"][0]
    for i, e in enumerate(panel.get("sfx", [])):
        e = {**e, "size": round(e.get("size", 60) * SFX_SCALE), **cue.get("sfx", {}).get(str(i), {})}
        at = e.pop("at", start)
        e.setdefault("seed", 10 + i)
        yield at, layer(lambda im: sfx(im, e.pop("text"), e.pop("x"), e.pop("y"), w, h, **e), w, h)
    for i, b in enumerate(panel.get("bubbles", [])):
        b = {**b, **cue.get("bubbles", {}).get(str(i), {})}
        at = b.pop("at", start)
        yield at, layer(lambda im: name3d.draw_bubble(ImageDraw.Draw(im), b, fsize=FSIZE, canvas=im), w, h)


def main():
    name_path, video, cues_path, out = sys.argv[1:5]
    name = json.load(open(name_path, encoding="utf-8"))
    cues = json.load(open(cues_path, encoding="utf-8"))
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                            "stream=width,height,r_frame_rate", "-of", "csv=p=0", video],
                           capture_output=True, text=True, check=True).stdout.strip()
    w, h, rate = probe.split(",")
    w, h = int(w), int(h)
    num, den = map(int, rate.split("/"))
    frame = den / num
    tmp = tempfile.mkdtemp()
    args, chain, last, n = ["ffmpeg", "-v", "error", "-y", "-i", video], [], "0:v", 0
    for cue in cues:
        pi, ci = cue["panel"]
        end = cue["t"][1]
        for at, im in elements(name["pages"][pi - 1]["panels"][ci - 1], cue, w, h):
            steps = [(s, at + k * frame, at + (k + 1) * frame) for k, s in enumerate(POP)]
            steps.append((1.0, at + len(POP) * frame, end))
            for s, a, b in steps:
                n += 1
                png = os.path.join(tmp, f"e{n}.png")
                scaled(im, s).save(png)
                args += ["-i", png]
                # 終わりは「未満」にして、次のコマの絵と重ならないようにする
                chain.append(f"[{last}][{n}:v]overlay=0:0:enable='gte(t,{a:.3f})*lt(t,{b:.3f})'[v{n}]")
                last = f"v{n}"
    args += ["-filter_complex", ";".join(chain), "-map", f"[{last}]", "-map", "0:a?", "-c:a", "copy",
             "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", out]
    subprocess.run(args, check=True)
    print("saved", out)


if __name__ == "__main__":
    main()
