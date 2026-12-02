"""TripoのUSDZ（ゆうちゅす）から、骨の初期姿勢とスキンの重みを取り出して .npz にする。
手元の Blender 3.6 は USD の骨（UsdSkel）を読めないので、ここで pxr を使って抜き出し、
yuchusu_build.py が Blender 側で骨と重みを組み直す。

必要: pip install usd-core numpy（作業用の venv で）
使い方: python3 scripts/yuchusu_extract.py <model.usdz> <out.npz>
"""
import sys
import numpy as np
from pxr import Usd, UsdGeom, UsdSkel

src, out = sys.argv[1], sys.argv[2]
st = Usd.Stage.Open(src)
skel = next(UsdSkel.Skeleton(p) for p in st.Traverse() if p.IsA(UsdSkel.Skeleton))
mesh = next(p for p in st.Traverse() if p.IsA(UsdGeom.Mesh))

joints = [str(j) for j in skel.GetJointsAttr().Get()]
# USD の行列は行ベクトル式（平行移動は4行目）。各関節のワールドでの初期姿勢
bind = np.array([np.array(m) for m in skel.GetBindTransformsAttr().Get()])
b = UsdSkel.BindingAPI(mesh)
n = b.GetJointIndicesPrimvar().GetElementSize()
ji = np.array(b.GetJointIndicesPrimvar().Get()).reshape(-1, n)
jw = np.array(b.GetJointWeightsPrimvar().Get(), dtype=np.float32).reshape(-1, n)
pts = np.array(UsdGeom.Mesh(mesh).GetPointsAttr().Get(), dtype=np.float32)
np.savez(out, joints=np.array(joints), bind=bind, ji=ji.astype(np.int16), jw=jw, pts_head=pts[:16],
         n_points=len(pts))
print(f"joints={len(joints)} points={len(pts)} influences={n} -> {out}")
