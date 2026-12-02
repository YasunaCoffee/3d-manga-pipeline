# 3d-manga-pipeline

3Dで決めた構図とポーズから、漫画のコマと短い動画を自動で作るパイプライン。

ネーム（Claude）→ 3Dキャラ（Tripo）→ ポーズとカメラ（Blender MCP）→ 作画（画像生成）→ チェック用エージェント → 漫画と動画

Blender MCP のセットアップ：[docs/setup.md](docs/setup.md)

## ゆうちゅす（AIギャル）の3Dネーム

Tripo で作ったゆうちゅすの USDZ（骨78本・スキン付き）を、ポーズを付けられる軽い .blend にして name3d から使う。

```bash
# 1回だけ: USDZ → assets/yuchusu/（リグ付き .blend、平塗りテクスチャ、表情のテクスチャ。約4分。assets/ は git に入れない）
sh scripts/yuchusu_setup.sh <model.usdz>
# ネーム画（Blender をアドオンのソケット付きで起動しておく。コマは2倍の大きさで描いて縮める）
python3 scripts/name3d.py names/yuchusu-karada.json
```

ネタからネームを作って確認するまでの手順は、スキル `/name3d-manga`（[.claude/skills/name3d-manga/SKILL.md](.claude/skills/name3d-manga/SKILL.md)）にまとめてある。
描くと `renders/name3d/<stem>-p<N>-check.png` に、人物の顔と手を拡大して並べた確認シートもできる。

ネームJSONの `figures` に `{"who": "ゆうちゅす", "pose": "peace", "focus": "bust", "fx": 50, "fy": 50, "scale": 90}` のように書く。

- `pose`: stand / wave / peace / point / handshake / hips / think / surprise / shy / sit / lean / dive（飛びつく） / hold（両手で口もとに持つ） / back / tpose（[scripts/yuchusu_pose.py](scripts/yuchusu_pose.py)）
- `face`: 表情。smile（にっこり ^ ^）/ happy（元の目で口を開ける）/ sparkle（キラキラ目）/ heart（ハート目）/ wink（ウインク＋星）/ shy（照れ）/ jito（ジト目）/ side（横目＋汗）/ angry（ぷんすか）/ shock（ガーン・うつろな目）/ dizzy（ぐるぐる目）/ cry（> < 号泣）/ deadpan（点の目の真顔）。舞台モードの `yuchusu` にも同じく書ける
- `focus`: face / bust / waist / full（写す範囲。`scale` はその範囲がコマの高さに占める%）
- `extra`: 追加の調整。`["Head", "X", 10]`（骨を軸まわりに回す）、`["aim", "R_Forearm", [x, y, z]]`（骨をその向きに）、`["twist", "R_Forearm", 90]`（骨をそれ自体の向きを軸にひねる。手首を返す）、`["curl", "R", ["Ring", "Pinky"], 70]`（指を手のひら側に曲げる）、`["spread", "R", 14]`（人差し指と中指を開く）
- 大きさは小道具と同じ「1m＝10単位」（身長16.2単位、ポトケ≒10cm）。背景は `"world": {"gray": false, "props": [{"id": "room", "type": "room", "at": [0, 0, 0]}]}` でゆうちゅすの部屋（[scripts/props/room.py](scripts/props/room.py)）を置く
- 舞台モードの小道具は `"at": "yu0.face", "offset": [0, -1.5, -1.5]` のように、ゆうちゅすの目印（face / head / hand_r / hand_l / seat）に置ける（たこ焼きを持たせる、など）
- 表情のしくみ: このモデルは目と口がテクスチャに描かれていて、シェイプキーも顔の骨もない。そこで、正面の顔（`assets/yuchusu/face_front.png`）の上に漫画の目と口を描き、顔の三角形の対応表（[scripts/yuchusu_facemap.py](scripts/yuchusu_facemap.py)）でテクスチャへ貼り込む（[scripts/yuchusu_faces.py](scripts/yuchusu_faces.py)）。表情を付けたコマでは、目と口のくぼみの縁の輪郭線を消す。表情を足すときは `yuchusu_faces.py` の `EXPRESSIONS` に関数を足し、`.venv/bin/python scripts/yuchusu_faces.py assets/yuchusu --preview` で見本を見てから、引数なしで作り直す（約10秒）
- 舞台モード（`stage`）では `"yuchusu": [{"on": "bench.seats.2", "pose": "sit", "face_to": ...}]` で小道具と組み合わせられる

## 漫画の効果とカメラ（name3d 共通）

コマに書き足すと、ページにまとめるときに描く（[scripts/manga_fx.py](scripts/manga_fx.py)）。

- `"fx"`: 集中線 `{"type": "focus", "cx": 50, "cy": 50, "inner": 0.6}`、ウニフラッシュ `{"type": "flash", ...}`、スピード線 `{"type": "speed", "angle": 90, "clear": 0.5}`（cx, cy はコマ内の%）
- `"sfx"`: 擬音 `{"text": "キラーン", "x": 45, "y": 58, "size": 84, "rot": 18, "fill": "#ff6fae", "grow": 1.1}`（x, y はページの%、コマ枠からはみ出してよい。`"vertical": true` で縦書き）
- カメラ: `"el"`（仰角）・`"yaw"`（方位）・`"lens"`（mm）・`"roll"`（画面の傾き、度）を数字で指定できる。`camera` の言葉に「広角」→24mm、「望遠」→85mm、「ダッチ」「傾け」→14度傾け、も効く
