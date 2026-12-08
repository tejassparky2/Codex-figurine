"""color_r1 s8: PROVEN C5 after hair_edge_score WARN (dad hairline wiggle 0.37, dad goatee 0.47 + 4 notches, boy
hairline 0.48): a DESIGNED smooth line along every black|skin chain of the hairlines and the goatee (couple r7
csmooth.smooth_line: chain Gaussian along arc length, put back on the surface, conforming watertight cut along the
smoothed curve).  Protected faces (designed eyes, brows, teeth, ball, watches) never change.  Intake frame.
Pass 2 (zone set "boy2", after hair_edge_score still flagged the boy at wiggle 0.365 + 2 slivers + 2 specks): the
boy's forehead hairline again at sigma 0.7, on the turned mesh (boxes are tested in the intake frame).
usage: s8_csmooth.py in.npz out.npz [turn_deg=0] [zones=all|boy2]"""
import sys, json, time
sys.path.insert(0, "projects/couple_gown_sherwani/color_r7"); sys.path.insert(0, "scripts")
sys.path.insert(0, "projects/football_dad_son/color_r1")
import numpy as np, job
import csmooth

t0 = time.time()
z = dict(np.load(sys.argv[1]))
turn = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
zset = sys.argv[4] if len(sys.argv) > 4 else "all"
c_, s_ = np.cos(np.radians(turn)), np.sin(np.radians(turn))
Rz = np.array([[c_, s_, 0], [-s_, c_, 0], [0, 0, 1]])
V = z["v"].astype(float); F = z["f"].astype(np.int64); nf0 = len(F)
cap0 = z["cap"].astype(bool) if "cap" in z else np.zeros(len(F), bool)
d = dict(v=V, f=F, l=z["l"].astype(np.int64), cap=cap0, protect=z["protect"].astype(bool),
         src=np.arange(len(F), dtype=np.int64))
per0 = z["person"].astype(np.int64)
info = {}
log = print
B, S = job.BLACK, job.SKIN


def box(c, x0, x1, y0, y1, z0, z1):
    return (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 1] > y0) & (c[:, 1] < y1) & (c[:, 2] > z0) & (c[:, 2] < z1)


ZONES = [  # name, person, box (intake frame), sigma
    ("dad_hairline", 0, (-40, 6, -52, 12, 158.5, 182), 0.5),
    ("dad_goatee", 0, (-36, -2, -50, -20, 124, 142), 0.4),
    ("boy_hairline", 1, (2, 52, -45, 14, 143.8, 172), 0.5),
] if zset == "all" else [("boy_hairline2", 1, (2, 52, -45, 14, 143.8, 165), 0.7)]
SPECK = 0.02 if zset == "all" else 0.45            # pass 2 also merges the flagged 0.3-0.43 mm2 slivers / specks
for name, per, bx, sig in ZONES:
    c = d["v"][d["f"]].mean(1) @ Rz.T; P = per0[d["src"]]
    may = box(c, *bx) & (P == per)
    d, inf = csmooth.smooth_line(d, may, B, S, sigma=sig, min_len=2.0, name=name, log=log, artefact=0.3,
                                 speck=SPECK)
    info[name] = {k: v for k, v in inf.items() if k != "chains"} | {"n_chains": len(inf.get("chains", []) or [])}
src = d["src"]
for k in list(z):
    if k not in ("v", "f", "l", "protect", "cap") and np.ndim(z[k]) >= 1 and len(z[k]) == nf0:
        z[k] = z[k][src]
z.update(v=d["v"].astype(np.float32), f=d["f"].astype(np.int32), l=d["l"].astype(np.uint8),
         protect=d["protect"].astype(bool))
if "cap" in z:
    z["cap"] = d["cap"].astype(bool)
np.savez(sys.argv[2], **z)
info["faces"] = int(len(d["f"])); info["seconds"] = round(time.time() - t0, 1)
print(json.dumps(info, indent=1))
json.dump(info, open(sys.argv[2].replace(".npz", ".json"), "w"), indent=1)
