#!/bin/sh
# 小道具の確認レンダー: sh scripts/props/check.sh tray
D="$(cd "$(dirname "$0")" && pwd)"
TMP="${TMPDIR:-/tmp}/prop_check_$1.py"
{ echo "PROP = \"$1\""; cat "$D/render_check.py"; } > "$TMP"
python3 "$D/../bl_send.py" "$TMP"
