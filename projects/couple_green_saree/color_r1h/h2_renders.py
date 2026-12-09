"""r1h renders + outside check (Apricot skin #E6BAA8 only, customer's choice 2026-12-09).
  renders/r1h_<who>_brows.png : art crop | then per view (yaw 0, +-35, +-60, +-90) grey | BEFORE (r1e / r1g) | AFTER (r1h)
  work/outside.json            : mm2 per colour outside the brow boxes (face frame |a| < 7.6, 0.3 < b < 4.2, h > -4)
usage: h2_renders.py"""
import json
import numpy as np
from PIL import Image
import h_common as hc
from h_common import r1e, rv, r6

VIEWS = [(0, 0), (35, 0), (-35, 0), (60, 0), (-60, 0), (90, 0), (-90, 0)]
ARTBOX = {"groom": (228, 55, 335, 105), "bride": (355, 85, 440, 135)}
out = {}
for who in ("groom", "bride"):
    zb = hc.load(who); za = hc.load(who, hc.WORK / f"{who}_h1.npz")
    for tag, z in (("before", zb), ("after", za)):
        V, F, L = z["V"], z["f"].astype(np.int64), z["l"].astype(np.int64)
        a, b, h = hc.abh(who, V[F].mean(1)); A = r6.normals(V, F)[1]
        box = (np.abs(a) < 7.6) & (b > 0.3) & (b < 4.2) & (h > -4.0)
        out.setdefault(who, {})[tag] = dict(outside=np.round(np.bincount(L[~box], A[~box], 6), 4).tolist(),
                                            inside=np.round(np.bincount(L[box], A[box], 6), 4).tolist())
    o_ = out[who]
    o_["max_outside_diff_mm2"] = float(np.max(np.abs(np.subtract(o_["before"]["outside"], o_["after"]["outside"]))))
    lkb, lka = hc.look(zb), hc.look(za)
    sheet = r1e.ba_face(lkb, lka, who, VIEWS, half=5.5, W=380, ab=(0.0, 1.4))
    art = Image.open(hc.ART).convert("RGB").crop(ARTBOX[who])
    art = rv.label(art.resize((sheet.width, int(art.height * sheet.width / art.width)), Image.LANCZOS), f"art ({who})")
    r1e.col([art, sheet]).save(hc.H / "renders" / f"r1h_{who}_brows.png")
    del lkb, lka
json.dump(out, open(hc.WORK / "outside.json", "w"), indent=1)
print(json.dumps({k: v["max_outside_diff_mm2"] for k, v in out.items()}))
