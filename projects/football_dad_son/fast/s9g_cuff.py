"""color_r1 s9g: PROVEN C5 csmooth on the boy's sleeve-cuff blue|orange line (gate autocheck view island 0.56 mm2
orange-in-blue at (51.64,-30.0,95.33): blue wedge slivers cut into the orange band, check5/spot2.png).  Forcing
faces (s9e v1) notched the band; autocheck --fix in image space could not make the change stick (s9f, 0 faces).
Designed smooth line along the chain in a 5 mm ball round the point, sigma 0.5, protected faces never change.
Turned frame.  usage: s9g_cuff.py in.npz out.npz"""
import sys, json, time
sys.path.insert(0, "projects/couple_gown_sherwani/color_r7"); sys.path.insert(0, "scripts")
import numpy as np
import csmooth
t0 = time.time()
z = dict(np.load(sys.argv[1])); V = z["v"].astype(float); F = z["f"].astype(np.int64); nf0 = len(F)
cap0 = z["cap"].astype(bool) if "cap" in z else np.zeros(nf0, bool)
d = dict(v=V, f=F, l=z["l"].astype(np.int64), cap=cap0, protect=z["protect"].astype(bool), src=np.arange(nf0))
P0 = np.array([51.64, -30.0, 95.33])
may = np.linalg.norm(V[F].mean(1) - P0, axis=1) < 5.0
d, inf = csmooth.smooth_line(d, may, 3, 4, sigma=0.5, min_len=2.0, name="cuff", artefact=0.3, speck=0.3)
src = d["src"]
for k in list(z):
    if k not in ("v", "f", "l", "protect", "cap") and np.ndim(z[k]) >= 1 and len(z[k]) == nf0:
        z[k] = z[k][src]
z.update(v=d["v"].astype(np.float32), f=d["f"].astype(np.int32), l=d["l"].astype(np.uint8), protect=d["protect"])
if "cap" in z:
    z["cap"] = d["cap"]
np.savez(sys.argv[2], **z)
info = {k: v for k, v in inf.items() if k != "chains"} | {"faces": len(d["f"]), "seconds": round(time.time() - t0, 1)}
print(json.dumps(info, default=str)); json.dump(info, open(sys.argv[2].replace(".npz", ".json"), "w"), indent=1, default=str)
