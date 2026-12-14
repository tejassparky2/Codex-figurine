"""REJECTED 2026-12-14 (stage 2): a face-level opening frays EVERY black/white edge in the zone (irises and lashes
turn spiky: renders/s2_e3lash_06.jpg, s2_e3_bride.jpg) because the cut curves leave sliver faces along every boundary.
Kept for the record; not in run_v8.sh.
color_v8 e3 (stage 2, row 1c/1d): eye-corner wing tips.  The biggest sawtooth spots left after the planar lash are
thin WHITE spikes at the eye corners (kinds 2->0 / 2->1, 0.012-0.027 mm2, both people).  In each eye zone (EYE_R mm
round each eye centre of work/frames.json) a morphological OPENING of the white (and, with LASH=1, of the black lash)
on the faces: core = faces of that colour at least R mm from the colour's boundary (edge midpoints); kept = faces within
R of a core face; the rest (spikes narrower than 2R) take the label they border most.  Only the eye zones change.
usage: e3_corners.py in.npz out.npz   -> work/e3.json"""
import sys, json, os
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parents[2] / "scripts"))
import numpy as np, v8, meshops
from scipy.spatial import cKDTree

R = float(os.environ.get("E3_R", "0.05")); EYE_R = float(os.environ.get("E3_EYE_R", "2.6"))
LABS = [v8.WHITE] + ([v8.BLACK] if os.environ.get("E3_LASH", "0") == "1" else [])
if os.environ.get("E3_LABS"):                       # e.g. E3_LABS=black : open only the lash
    LABS = [v8.NAMES.index(n) for n in os.environ["E3_LABS"].split(",")]
EYES = [t.split(":") for t in os.environ.get("E3_EYES", "groom:eye_l_3d,groom:eye_r_3d,bride:eye_l_3d,bride:eye_r_3d").split(",")]
z = dict(np.load(sys.argv[1])); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
per = z["person"].astype(np.int64)
c = V[F].mean(1); _, ar = meshops.face_normals_areas(V, F)
fa, fb, ev = meshops.face_adjacency(F, len(V))
fr = json.load(open(H / "work/frames.json"))
zone = np.zeros(len(F), bool)
for who, e in EYES:
    pid = {"groom": 0, "bride": 1}[who]
    zone |= (per == pid) & (np.linalg.norm(c - np.asarray(fr[who][e]), axis=1) < EYE_R)
rep = {"R_mm": R, "eye_r_mm": EYE_R, "eyes": EYES, "labels": [v8.NAMES[k] for k in LABS], "changed": {}}
newL = L.copy()
for lab in LABS:
    W = zone & (L == lab)
    bd = (L[fa] != L[fb]) & ((L[fa] == lab) | (L[fb] == lab)) & (zone[fa] | zone[fb])
    mids = (V[ev[bd, 0]] + V[ev[bd, 1]]) / 2
    iw = np.flatnonzero(W)
    d, _ = cKDTree(mids).query(c[iw])
    core = iw[d >= R]
    if len(core) == 0:
        continue
    dk, _ = cKDTree(c[core]).query(c[iw])
    spike = iw[dk > R * 1.05]
    # each spike face takes the non-`lab` label it borders most (iterate inward)
    todo = set(spike.tolist())
    for it in range(30):
        if not todo:
            break
        arr = np.array(sorted(todo))
        m = np.isin(fa, arr) | np.isin(fb, arr)
        votes = {}
        for x, y in zip(np.r_[fa[m], fb[m]], np.r_[fb[m], fa[m]]):
            if x in todo and y not in todo and newL[y] != lab:
                votes.setdefault(x, {}).setdefault(int(newL[y]), 0)
                votes[x][int(newL[y])] += 1
        done = []
        for x, vv in votes.items():
            newL[x] = max(vv, key=vv.get); done.append(x)
        if not done:
            break
        todo -= set(done)
    ch = (newL != L) & (L == lab)
    rep["changed"][v8.NAMES[lab]] = {"faces": int(ch.sum()), "mm2": round(float(ar[ch].sum()), 4), "left": len(todo)}
print(rep)
z["l"] = newL.astype(z["l"].dtype)
np.savez(sys.argv[2], **z)
json.dump(rep, open(H / "work/e3.json", "w"), indent=1)
