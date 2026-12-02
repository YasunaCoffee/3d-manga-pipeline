#!/bin/sh
# ゆうちゅすの3Dモデル（Tripo の USDZ）から、name3d で使う assets/yuchusu/ を一度に作る。
# 使い方: sh scripts/yuchusu_setup.sh ~/Downloads/tripo_convert_xxxx.usdz
#   1. .venv に usd-core と numpy を入れる（なければ）
#   2. 骨とスキンの重みを取り出す → 3. Blender を裏で動かして軽いリグ付き .blend にする（約3分）
#   4. セルルック用の平塗りテクスチャを作る
#   5. 表情（smile, shock など）ごとに、顔を描き替えたテクスチャを作る
set -eu
USDZ="${1:?USDZ のパスを渡してください}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
OUT="$ROOT/assets/yuchusu"
mkdir -p "$OUT"
if [ ! -x "$ROOT/.venv/bin/python" ]; then
  python3 -m venv "$ROOT/.venv"
fi
"$ROOT/.venv/bin/python" -c "import pxr, numpy, PIL" 2>/dev/null || "$ROOT/.venv/bin/pip" install -q usd-core numpy pillow
TMP="$(mktemp -d)"
"$ROOT/.venv/bin/python" -I "$ROOT/scripts/yuchusu_extract.py" "$USDZ" "$TMP/skin.npz"
"$BLENDER" -b --factory-startup -P "$ROOT/scripts/yuchusu_build.py" -- "$USDZ" "$TMP/skin.npz" "$OUT/yuchusu.blend" \
  2>&1 | grep -E "faces|saved|Error|Traceback" || true
rm -f "$OUT/yuchusu.blend1"
python3 "$ROOT/scripts/yuchusu_celtex.py" "$USDZ" "$OUT/basecolor_cel.png"
"$BLENDER" -b --factory-startup -P "$ROOT/scripts/yuchusu_facemap.py" -- "$OUT" 2>&1 | grep -E "facemap|Error|Traceback" || true
"$ROOT/.venv/bin/python" -I "$ROOT/scripts/yuchusu_faces.py" "$OUT"
rm -rf "$TMP"
echo "できました: $OUT"
