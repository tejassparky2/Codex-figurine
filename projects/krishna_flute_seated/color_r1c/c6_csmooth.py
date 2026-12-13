"""r1c c6 (copy of color_r1b/k2_csmooth.py, c5.npz -> c6.npz; then c5_clean.py IN=c6.npz OUT=krishna_r1c.npz). r1b k2 (C5 finish): csmooth (couple_gown_sherwani/color_r7/csmooth.py, read-only) on the skin|black chains of the
HEAD (z > 70) after the r1b brow / beard / hairline cuts: sigma 0.4 mm, band 0.45, min chain 1.0 mm, specks 0.05.
Eye windows (iris / lash / white designs) and the base cap do not change.  in/out work/krishna_r1b.npz
(copy krishna_r1b_pre_k2.npz)"""
import sys, json, time, shutil
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, r
R6 = r.job.ROOT / "projects/couple_gown_sherwani/color_r6"; R7 = r.job.ROOT / "projects/couple_gown_sherwani/color_r7"
sys.path.insert(0, str(R6)); sys.path.insert(0, str(R7))
import r6, csmooth  # noqa: E402
src = r.WB / "c6.npz"; pre = r.WB / "c5.npz"

z = dict(np.load(pre)); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64)
c = V[F].mean(1); a, b, hh = r.abh(c)
s4 = json.load(open(r.R1 / "work/s4.json"))
eyez = np.zeros(len(F), bool)
for e in ("eye_l", "eye_r"):
    ia, ib = s4["eyes"][e]["iris_centre_ab"]; eyez |= (np.abs(a - ia) < 3.4) & (np.abs(b - ib) < 1.7) & (hh > -4)
par = z["parent"].astype(np.int64) if "parent" in z else np.arange(len(F))
d = {"v": V, "f": F, "l": z["l"].astype(np.int16), "cap": c[:, 2] < 0.3, "src": np.arange(len(F)), "protect": eyez}
t = time.time()
may = ~d["protect"] & ~d["cap"] & (c[:, 2] > 70)
d, info = csmooth.smooth_line(d, may, 0, 1, sigma=0.4, band=0.45, min_len=1.0, speck=0.05, name="0-1 head", artefact=0.05)
idx = d["src"]
out = {"v": d["v"].astype(np.float32), "f": d["f"].astype(np.int32), "l": d["l"].astype(np.uint8)}
for k in ("parent", "protect"):
    if k in z: out[k] = z[k][idx]
oe, nm = r6.edge_stats(d["f"])
ch = info.get("chains", [])
rep = {"chains": len(ch) if isinstance(ch, list) else ch, "max_dev": max([x["max_dev"] for x in ch], default=0) if isinstance(ch, list) else None,
       "to_skin_mm2": info.get("to_a_mm2"), "to_black_mm2": info.get("to_b_mm2"), "faces": int(len(d["f"])), "open": int(oe), "nonmanifold": int(nm),
       "s": round(time.time() - t, 1)}
np.savez(src, **out); json.dump(rep, open(r.WB / "c6.json", "w"), indent=1, default=str); print(rep)
