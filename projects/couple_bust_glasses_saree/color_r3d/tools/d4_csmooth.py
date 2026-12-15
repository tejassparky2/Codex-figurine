"""r3d item 3b: smooth the groom's beard / moustache edge (black|skin) with the proven csmooth.smooth_line (couple r7/r8)
on crops round the whole beard boundary; glasses, cap, teeth and eyes are protected.  src is composed back to bust_r1.
usage: d4_csmooth.py IN.npz FRAMES.json GLASSES.npy OUT.npz"""
import sys, os, json, time
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "projects/couple_gown_sherwani/color_r6"))
sys.path.insert(0, str(ROOT / "projects/couple_gown_sherwani/color_r8"))
import r6, crop, csmooth  # noqa: E402
E = lambda k, d: float(os.environ.get(k, d))  # noqa: E731
SIG, MDEV, MLEN = E("SIG", 0.3), E("MDEV", 0.45), E("MLEN", 1.0)
z = dict(np.load(sys.argv[1])); fr = json.load(open(sys.argv[2]))["groom"]; gl = np.load(sys.argv[3]).astype(bool)
d = {"v": z["v"].astype(np.float64), "f": z["f"].astype(np.int64), "l": z["l"].astype(np.int16),
     "cap": z["cap"].astype(bool), "src": np.arange(len(z["f"]), dtype=np.int64)}
o, R, U, N = (np.asarray(fr[k], float) for k in ("origin", "right", "up", "normal"))
C = d["v"][d["f"]].mean(1); q = C - o
eyes = (np.abs(q @ U) < 3.0) & (np.abs(q @ R) < 12) & np.isin(d["l"], [1, 2]) & ~gl
d["protect"] = d["cap"] | gl | (d["l"] == 2) | eyes
rep = {}
# crops: centres on the lower face in frame coords (right, up), radius
SPOTS = [("cheek_m", -11.5, -9.0, 7.0), ("cheek_p", 11.5, -9.0, 7.0), ("mouth", 0.0, -11.0, 7.5), ("chin", 0.0, -17.5, 7.0)]
for nm, sr, su, r in SPOTS:
    # centre on the surface: the face centroid nearest the frame point projected along the normal
    Cc = d["v"][d["f"]].mean(1); qq = Cc - o
    k = np.argmin((qq @ R - sr) ** 2 + (qq @ U - su) ** 2 - 0.01 * (qq @ N))
    c = Cc[k]
    def fn(sub, c=c, r=r, nm=nm):
        Cs = sub["v"][sub["f"]].mean(1)
        may = r6.ball(sub["v"], sub["f"], c, r) & ((Cs - o) @ U < -4.0)
        out, info = csmooth.smooth_line(sub, may, 1, 0, sigma=SIG, band=0.45, min_len=MLEN, max_dev=MDEV,
                                        artefact=0.05, name=nm, log=print)
        rep[nm] = info
        return out
    t = time.time(); d, _ = crop.on_crop(d, c, r + 2.5, fn); print(f"  {nm} at {np.round(c, 2)} {time.time() - t:.1f} s")
out = {k: z[k] for k in z if k not in ("v", "f", "l", "cap", "src")}
srcmap = d["src"]
for k, v in list(out.items()):
    if hasattr(v, "shape") and v.shape[:1] == (len(z["f"]),):
        out[k] = v[srcmap]
out.update(v=d["v"].astype(z["v"].dtype), f=d["f"].astype(z["f"].dtype), l=d["l"].astype(z["l"].dtype),
           cap=d["cap"], src=z["src"][srcmap])
np.savez(sys.argv[4], **out)
np.save(sys.argv[4].replace(".npz", "_src.npy"), srcmap)
json.dump({k: {kk: (vv if isinstance(vv, (int, float, str)) else str(vv)) for kk, vv in v.items()} for k, v in rep.items()},
          open(sys.argv[4] + ".json", "w"), indent=1)
print("faces", len(z["f"]), "->", len(d["f"]))
