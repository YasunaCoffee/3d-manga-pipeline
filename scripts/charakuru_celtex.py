"""Charakuru 版ゆうちゅすの色テクスチャを、アニメ寄りのベタ塗りにする。
Tripo のテクスチャには陰影やグラデーションが描き込まれていて、そのままだと3Dっぽく見える。
細かい質感をならし、明るさの揺れ（描き込まれた陰影）を広い範囲の平均に寄せてから色数を減らす。色合いは残す。

使い方: python3 scripts/charakuru_celtex.py <元の色テクスチャ.png> <出力.png> <色数>
  色数の目安: 髪 6、服 12、頭 40（少ないと顔の肌がまだらになる）、小物 20
（元の画像は Blender の glTF 取り込みで入る Material_* の画像。作り方は scripts/charakuru_build.py）

試してやめたこと: 明るさを縮めた画像で塗り分けて範囲ごとに平均色1色にする方法は、
金髪と緑の髪・肌とピンクの服・白ソックスと黒い靴が混ざって色が濁った。
"""
import sys
from PIL import Image, ImageEnhance, ImageFilter

SIZE = 4096
MEDIAN = (9, 9, 7, 5)  # ならし（毛筋・織り目などの細かい質感を消す）
FLAT_L = 0.92          # 明るさの揺れを、広い範囲の平均に寄せる割合
FLAT_BLUR = 48         # その「広い範囲」の大きさ（px）
CONTRAST = 0.88        # 明暗の差を弱めて、残った陰影を目立たなくする
PASTEL = 0.14          # 白を混ぜる割合（パステル寄りに明るく）
SATURATION = 1.12      # 白を混ぜて淡くなるぶんを戻す

src, out, colors = sys.argv[1], sys.argv[2], int(sys.argv[3])
im = Image.open(src).convert("RGB").resize((SIZE, SIZE), Image.LANCZOS)
for k in MEDIAN:
    im = im.filter(ImageFilter.MedianFilter(k))
L, A, B = im.convert("LAB").split()
L = Image.blend(L, L.filter(ImageFilter.GaussianBlur(FLAT_BLUR)), FLAT_L)
im = Image.merge("LAB", (L, A, B)).convert("RGB")
im = ImageEnhance.Contrast(im).enhance(CONTRAST)
im = Image.blend(im, Image.new("RGB", im.size, "white"), PASTEL)
im = ImageEnhance.Color(im).enhance(SATURATION)
im = im.quantize(colors=colors, method=Image.Quantize.FASTOCTREE, kmeans=8, dither=Image.Dither.NONE).convert("RGB")
im = im.filter(ImageFilter.ModeFilter(5)).filter(ImageFilter.ModeFilter(5))   # 色の境目のごみを消す
im.save(out)
print("saved", out, im.size)
