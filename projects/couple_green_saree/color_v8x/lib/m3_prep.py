"""m3 step 1 (e3d): fixed-geometry 'differentiable render' inputs: visible face id per front pixel (44 px/mm), the warped
art class per pixel, the pixel weight (visibility x ramp(n.v)^2 x registration), face graph + crease, baseline labels.
usage: m3_prep.py WHO [--inp npz]"""
import sys, json, argparse
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C
ap = argparse.ArgumentParser(); ap.add_argument("who"); ap.add_argument("--inp"); a = ap.parse_args()
who = a.who
d = C.load(a.inp or C.X / f"base/{who}.npz")
V, F, L = d["v"], d["f"], d["l"].astype(np.int64)
fx = C.fixed_mask(d, who); ez = C.eye_zone(d, who, 2.4)
vt = C.face_votes(d, who)
ids = vt["ids"]; cls = vt["cls"]; w = vt["w"]
ok = (ids >= 0) & (w > 0) & np.isin(cls, [C.SKIN, C.BLACK, C.WHITE, C.RED])
c3 = np.where(cls == C.BLACK, 1, np.where(cls == C.WHITE, 2, 0))
fa, fb, e = C.face_adj(F, len(V))
elen = np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1)
valley, ridge, Hs = C.valley_strength(d)
vn = np.clip(valley / max(np.percentile(valley[valley > 0], 90), 1e-6), 0, 1)
crease = (vn[e[:, 0]] + vn[e[:, 1]]) / 2
edit = ~fx & ~ez & np.isin(L, [0, 1, 2])
np.savez(C.X / f"m3_diffrender/{who}_in.npz", pf=ids[ok].astype(np.int64), pc=c3[ok].astype(np.int64),
         pw=w[ok].astype(np.float32), fa=fa, fb=fb, elen=elen.astype(np.float32), crease=crease.astype(np.float32),
         L=L, edit=edit, conf=vt["conf"].astype(np.float32), area=C.face_areas(V, F).astype(np.float32))
print(who, "pixels", int(ok.sum()), "edit faces", int(edit.sum()))
