# 3d-manga-pipeline

3Dで決めた構図とポーズから、漫画のページと短い動画を作るパイプライン。

AIに一気に描かせるのではなく、**ポーズ・カメラ・コマ割りを3D（Blender）で決めてから**作画に進みます。手や指、構図、表情を工程ごとに直せるので、作り手がこだわりたい所に手を入れられます。

| 3Dで描いたネーム（このリポジトリで自動生成） | それをリファレンスに描き直したページ |
|---|---|
| ![3Dネーム](docs/images/name3d-page.jpg) | ![描き直したページ](docs/images/art-page.jpg) |

## 流れ

```
ネーム（Claude が JSON で書く：コマ割り・セリフ・ポーズ・表情・カメラ）
  ↓
3Dキャラ（Tripo で生成 → USDZ / VRM を Blender 用に変換）
  ↓
ポーズとカメラ（Blender Python API。Blender MCP のソケット、またはヘッドレス実行）
  ↓
セルルックで描画 → ページ組み（枠線・縦書きのフキダシ・集中線・擬音）
  ↓
確認シート（顔と手）を見て、直して描き直す ← Claude Code のスキルで回す
  ↓
作画（3Dのコマをリファレンスに画像生成）／動画（フキダシと擬音を喋りに合わせて合成）
```

作画と動画生成の工程は、いまは画像生成・動画生成のサービスを手で使っています。それ以外（ネームJSON → 3Dネームのページ、確認シート、動画への合成）はスクリプトで動きます。

## 出力の例

### 確認シート
描くたびに、各コマの顔と両手を切り抜いて並べます。指が溶けている、顔がコマで切れている、などをここで見つけて直します。

![確認シート](docs/images/check-sheet.jpg)

### 表情
このモデルは目と口がテクスチャに描かれていて、シェイプキーも顔の骨もありません。そこで、正面の顔の絵と UV の対応表を作り、漫画の目と口をテクスチャに描き込んで切り替えます（13種類）。

![表情の一覧](docs/images/faces.jpg)

### 小道具と背景（舞台モード）
小道具（盆・縁台・茶屋・鹿・五重塔の遠景）を Python で組み立て、置き場所の目印に人物を座らせたり物を持たせたりできます。

![茶屋のページ](docs/images/potoke-chaya.jpg)

### 動画
生成した動画に、ネームと同じフキダシと擬音を、喋り出しの時刻（音の大きさを0.1秒ごとに見て決める）に合わせて FFmpeg で重ねます。

<img src="docs/images/video.gif" width="300" alt="動画"> <img src="docs/images/video-frames.jpg" width="500" alt="動画のコマ">

## しくみ

| やること | 中身 | ファイル |
|---|---|---|
| 3Dネーム | ネームJSONのコマごとに、人物のポーズ・表情・カメラ（仰角・方位・焦点距離・傾き）・小道具を置いて描画し、ページにまとめる | [name3d.py](scripts/name3d.py)、[name3d_blender.py](scripts/name3d_blender.py) |
| モデルの変換 | Tripo の USDZ（約460万面）から骨78本とスキンの重みを取り出して組み直し、手と指の細かさを残して約26万面に減らした、ポーズを付けられる .blend にする | [yuchusu_setup.sh](scripts/yuchusu_setup.sh)、[yuchusu_extract.py](scripts/yuchusu_extract.py)、[yuchusu_build.py](scripts/yuchusu_build.py) |
| VRM の読み込み | VRM を glTF として読み込み、同じ仕組みに載せる | [charakuru_build.py](scripts/charakuru_build.py) |
| セルルック | 1段の影（面と光の向きで決める）、背面の殻による輪郭線、Freestyle の内側の線。見た目を切り替えられる | [charakuru_cel.py](scripts/charakuru_cel.py)、[yuchusu_celtex.py](scripts/yuchusu_celtex.py) |
| ポーズ | 骨の回転・向き・手首のひねり・指の曲げと開きを JSON で指定 | [yuchusu_pose.py](scripts/yuchusu_pose.py) |
| 表情 | 顔の対応表を作り、テクスチャに目と口を描き込む | [yuchusu_facemap.py](scripts/yuchusu_facemap.py)、[yuchusu_faces.py](scripts/yuchusu_faces.py) |
| 漫画の効果 | 集中線・ウニフラッシュ・スピード線・擬音 | [manga_fx.py](scripts/manga_fx.py) |
| 動画への合成 | フキダシと擬音を、決めた時刻にぽんっと出して FFmpeg で重ねる | [name3d_video.py](scripts/name3d_video.py) |
| 小道具 | 盆・縁台・茶屋・鹿・遠景・部屋を Python で組み立てる | [scripts/props/](scripts/props/README.md) |
| 確認と直し | ネタからネームを作り、ページと確認シートを見て直すまでの手順 | [.claude/skills/name3d-manga](.claude/skills/name3d-manga/SKILL.md) |

## 使い方

### 必要なもの
- Blender 3.6（ネームの描画。VRM は拡張子を .glb にして glTF として読み込むので、VRM アドオンは不要）
- Python 3、[uv](https://docs.astral.sh/uv/)、FFmpeg
- Blender MCP（`uvx mcp-for-blender`）。設定は [.mcp.json](.mcp.json)、手順は [docs/setup.md](docs/setup.md)

キャラの3Dモデルと描画結果（`assets/`、`renders/`）はリポジトリに入れていません。

### ゆうちゅす（AIギャル）の3Dネーム

```bash
# 1回だけ: Tripo の USDZ → assets/yuchusu/（リグ付き .blend、平塗りテクスチャ、表情のテクスチャ。約4分）
sh scripts/yuchusu_setup.sh <model.usdz>

# ネームを描く（Blender をアドオンのソケット付きで起動しておく。コマは2倍の大きさで描いて縮める）
python3 scripts/name3d.py names/yuchusu-karada.json

# フキダシと擬音だけ直したときは、描き直さずにまとめ直す（数秒）
python3 scripts/name3d.py names/yuchusu-karada.json --compose-only

# 動画にフキダシと擬音を重ねる
python3 scripts/name3d_video.py names/yuchusu-karada.json <動画.mp4> names/yuchusu-karada-video-cues.json <出力.mp4>
```

出力は `renders/name3d/` に入ります。`<stem>-p<N>-name3d.png` がページ、`<stem>-p<N>-check.png` が確認シートです。

### ネームJSONの書き方

人物は `figures` に `{"who": "ゆうちゅす", "pose": "peace", "focus": "bust", "fx": 50, "fy": 50, "scale": 90}` のように書きます。

- `pose`: stand / wave / peace / point / handshake / hips / think / surprise / shy / sit / lean / dive（飛びつく） / hold（両手で口もとに持つ） / back / tpose（[scripts/yuchusu_pose.py](scripts/yuchusu_pose.py)）
- `face`: smile / happy / sparkle / heart / wink / shy / jito / side / angry / shock / dizzy / cry / deadpan
- `focus`: face / bust / waist / full（写す範囲。`scale` はその範囲がコマの高さに占める%）
- `extra`: 細かい調整
  - `["Head", "X", 10]`：骨を軸まわりに回す
  - `["aim", "R_Forearm", [x, y, z]]`：骨をその向きに向ける
  - `["twist", "R_Forearm", 90]`：骨をそれ自体の向きを軸にひねる（手首を返す）
  - `["curl", "R", ["Ring", "Pinky"], 70]`：指を手のひら側に曲げる
  - `["spread", "R", 14]`：人差し指と中指を開く
- 大きさは「1m＝10単位」（身長16.2単位）。背景は `"world": {"gray": false, "props": [{"id": "room", "type": "room", "at": [0, 0, 0]}]}` で部屋（[scripts/props/room.py](scripts/props/room.py)）を置きます
- 舞台モード（`stage`）では `"yuchusu": [{"on": "bench.seats.2", "pose": "sit", "face_to": ...}]` のように小道具と組み合わせられます。小道具は `"at": "yu0.face", "offset": [0, -1.5, -1.5]` のように、人物の目印（face / head / hand_r / hand_l / seat）にも置けます

### 漫画の効果とカメラ

コマに書き足すと、ページにまとめるときに描きます（[scripts/manga_fx.py](scripts/manga_fx.py)）。

- `"fx"`: 集中線 `{"type": "focus", "cx": 50, "cy": 50, "inner": 0.6}`、ウニフラッシュ `{"type": "flash", ...}`、スピード線 `{"type": "speed", "angle": 90, "clear": 0.5}`（cx, cy はコマ内の%）
- `"sfx"`: 擬音 `{"text": "キラーン", "x": 45, "y": 58, "size": 84, "rot": 18, "fill": "#ff6fae", "grow": 1.1}`（x, y はページの%。コマ枠からはみ出してよい。`"vertical": true` で縦書き）
- カメラ: `"el"`（仰角）・`"yaw"`（方位）・`"lens"`（mm）・`"roll"`（傾き、度）を数字で指定。`camera` に「広角」→24mm、「望遠」→85mm、「ダッチ」「傾け」→14度、と言葉で書いても効きます

## ファイル

```
names/            ネームJSON（ゆうちゅす、ポトケ）と動画のキュー
scripts/          Blender 側と Python 側のスクリプト
scripts/props/    小道具の組み立て
docs/setup.md     Blender MCP のセットアップと、ハマったこと
docs/images/      この README の画像
.claude/skills/   Claude Code のスキル（ネタ → ネーム → 確認と直し）
```

キャラクター（ゆうちゅす、ポトケ）は作者のオリジナルです。画像とモデルの再利用はご遠慮ください。
