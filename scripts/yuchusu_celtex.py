"""ゆうちゅすの色テクスチャを、セルルック用の平塗りにする。
Tripo のテクスチャは陰影や細かい質感が描き込まれていて、セルの影と重なると生っぽく見える。
メディアンで細かい模様をならしてから色数を減らし、塗り分けのはっきりした絵にする。

使い方: python3 scripts/yuchusu_celtex.py <basecolor.jpg|model.usdz> assets/yuchusu/basecolor_cel.png
"""
import io, sys, zipfile
from PIL import Image, ImageEnhance, ImageFilter

SIZE = 4096        # 描画に使う大きさ（縮めるとぼやける）
COLORS = 192       # 減らしたあとの色数（少ないとピンクがくすんだり、網目がまだらになる）
SATURATION = 1.35  # アニメ寄りに少しだけ鮮やかに
MEDIAN = (3, 3)    # ならしの強さ（2回かける。強すぎるとぼやけ、UVの切れ目で色がにじむ）

src, out = sys.argv[1], sys.argv[2]
if src.endswith(".usdz"):
    z = zipfile.ZipFile(src)
    name = next(n for n in z.namelist() if "basecolor" in n.lower())
    im = Image.open(io.BytesIO(z.read(name)))
else:
    im = Image.open(src)
im = im.convert("RGB").resize((SIZE, SIZE), Image.LANCZOS)
for k in MEDIAN:
    im = im.filter(ImageFilter.MedianFilter(k))
im = ImageEnhance.Color(im).enhance(SATURATION)
im = im.quantize(colors=COLORS, method=Image.Quantize.FASTOCTREE, kmeans=3, dither=Image.Dither.NONE).convert("RGB")
im = im.filter(ImageFilter.ModeFilter(3))      # 色の境目に残る1〜2pxのごみを消す
im.save(out)
print("saved", out, im.size)
