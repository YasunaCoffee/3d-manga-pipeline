# ポトケ漫画の小道具（Blender 3.6 組み立て台本）

| 部品 | 台本 | 関数 | 確認レンダー |
|---|---|---|---|
| 木の盆 | `tray.py` | `build_tray(location, rotation_z, slots=3, shape="rect"/"round", scale=1)` | `renders/props/tray*.png` |
| 縁台 | `bench.py` | `build_bench(location, rotation_z, cloth=True, umbrella=False, scale=1)` | `renders/props/bench*.png` |
| 茶屋の店先 | `teahouse.py` | `build_teahouse(location, rotation_z, bench=True, scale=1)`／単品 `build_barrel`・`build_potted_plant` | `renders/props/teahouse*.png` |
| 鹿 | `deer.py` | `build_deer(location, rotation_z, head_down=0〜1, antlers=False, scale=1)` | `renders/props/deer*.png` |
| たこ焼きクッション | `room.py` | `build_takoyaki(location, rotation_z, scale=1)`（直径約32cm。location は中心） | — |
| ゆうちゅすの部屋 | `room.py` | `build_room(location, rotation_z, scale=1)`（奥と左に壁、窓・ベッド・机・ラズパイ・ラグ・電飾。天井は影を落とさない） | — |
| 池と五重塔の遠景 | `distant.py` | `build_distant_view(location, rotation_z, haze=0.35, trees=14)`／塔だけ `build_pagoda` | `renders/props/distant*.png` |

どの関数も親の Empty を返します。部品はその子です。共通の部品は `common.py` にあります。

## 大きさ
- ポトケは高さ約1.05単位で、実物ならおよそ10cmと考えます（手でつまめる大きさ）。
- ひとやお店の世界の 1m を `HUMAN_SCALE = 10` 単位にしています。台本の中は実物のメートルで組み、親の scale を10にしています。
  - 例：盆 3.6×2.0、縁台の座面の高さ 4.2、茶屋の軒 約24、鹿の肩 約8.5、五重塔 約320。
- 遠景を使うときは、カメラの `clip_end` を 5000 くらいまで伸ばしてください（親の `root["clip_end_hint"]` に入っています）。

## 置き場所の目印（親のカスタムプロパティ）
`prop_point(root, key)` か `prop_points(root, key)` で、ワールド座標に直して取り出せます。

| 部品 | key | 中身 |
|---|---|---|
| 盆 | `slots` | ポトケを立たせる位置（slots 匹ぶん） |
| 縁台 | `seats` | 座面の上の5か所 |
| 茶屋 | `table_top`、`bench_seats`、`door` | 商品台の上、縁台の座面、のれんの前の地面 |
| 鹿 | `nose` | 鼻先 |
| 部屋 | `rug`、`bed_seats`、`desk_top`、`pi` | ラグの中心、ベッドの縁の3か所、机の上、ラズパイの上 |
| 遠景 | `pond_edge`、`pond_center`、`pagoda_top` | 池の手前のほとり、池の中心、塔のてっぺん |

## 読み込み方（Blender 内）
```python
exec(open("/Users/yasunamiura/dev/3d-manga-pipeline/scripts/props/teahouse.py", encoding="utf-8").read(), globals())
th = build_teahouse(location=(0, 0, 0))
load_prop("tray")
tray = build_tray(location=prop_point(th, "table_top"))
```

## 確認レンダー
```bash
sh scripts/props/check.sh tray      # tray / bench / teahouse / deer / distant
```
`render_check.py` は、`potoke.py` を「組み立てだけ」で流してから小道具を並べ、`renders/props/` に描画します。

## 見た目
- 材質は `potoke.py` と同じセルルックの2階調です（Diffuse → Shader to RGB → ColorRamp、Emission で出力）。
- 線は裏返しの殻（Solidify と裏面カリング）で描きます。
- 色は `prop_mat(name, lit, shade)` に、画面に出したい色（sRGB）で渡します。
- 白黒のネームにしたいときは、先に `PROPS_GRAY = True` を定義してから読み込みます。
