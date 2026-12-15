"""r3e: the shared DESIGNED eye-corner fill (face_features.eye_corners, fill only: length 0, no black join) on the groom,
without face_features' whole-face edge_cut (it repainted 110 k faces: not asked).  Same landmark path as face_gate.
usage: e4_corners.py TEX.npz (groom part + frgb) OUT.npz"""
import sys, json
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[4]
for s in ("scripts", "scripts/qa", "scripts/auto"):
    sys.path.insert(0, str(ROOT / s))
import face_gate as FG  # noqa: E402
import clay_parts as CP, face_features as FF  # noqa: E402,E401
from qa_az import render as RD  # noqa: E402
from qa_az.core import Palette  # noqa: E402
PAL = "skin=#E6BAA8,black=#0E0E10,white=#FFFFFF,brown=#8D4931,purple=#854C83,orange=#D67842,gold=#EFC13A,red=#BB1D11"
pl = Palette.parse(PAL); names = list(pl.names); K = {n: names.index(n) for n in ("skin", "black", "white")}
P = CP.load_part(sys.argv[1]); z = dict(np.load(sys.argv[1])); L = P.L.astype(np.int64)
rgb = z["frgb"].astype(np.float64)
det, mp = FF._detector(); E = RD.EmbreeIds(P.V, P.F)
found = FF.find_faces(RD, E, P, rgb, det, mp, log=print)
img, ids, fr, Lm, yaw = FF.face_view(RD, E, P, rgb, det, mp, found[0], 50.0)
ok = ids >= 0; lab_img = np.where(ok, L[np.clip(ids, 0, None)], -1)
hb = FG.hair_label(img, lab_img, ok, K["skin"], K["white"], K["black"])
fd = dict(at=[float(x) for x in found[0]["p"]], iod_mm=float(found[0]["iod"]), up=fr["u"].tolist(), view_d=fr["d"].tolist(),
          hair_lab=hb, skin_lab=K["skin"], landmarks_3d=FF._landmarks_3d(P, ids, Lm))
Kc = dict(K); Kc["black"] = hb
L2, rep = FF.eye_corners(P, L, [fd], Kc, length=0.0, fill=True, detect_only=False, log=print)
ch = np.flatnonzero(L2 != L)
A = 0.5 * np.linalg.norm(np.cross(P.V[P.F[:, 1]] - P.V[P.F[:, 0]], P.V[P.F[:, 2]] - P.V[P.F[:, 0]]), axis=1)
print("changed", len(ch), "faces", round(float(A[ch].sum()), 3), "mm2", {int(k): int(v) for k, v in zip(*np.unique(L[ch] * 10 + L2[ch], return_counts=True))})
out = {k: z[k] for k in ("v", "f", "l", "cap", "src")}; out["l"] = L2.astype(z["l"].dtype)
np.savez(sys.argv[2], **out)
json.dump([{k: (v if not isinstance(v, np.generic) else float(v)) for k, v in r.items() if k != "debug"} for r in rep],
          open(sys.argv[2] + ".json", "w"), default=float)
