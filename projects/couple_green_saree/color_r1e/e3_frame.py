"""r1e E3: glasses frame outline smoothed (BRIEF fault 2): csmooth (couple r7 smooth_line via r1c c4_spot) on every
black|skin chain of the FRAME object (frame mask from e2), sigma SIG, in balls along the frame outline (farthest-point
samples every STEP mm, radius RB).  Everything that is not frame or skin is locked: eyes/lash/iris (e2 protect), brows,
hair, eye whites and the side fill geometry (src == -1, stays black).
usage: e3_frame.py in.npz in_prot.npy in_frame.npy out.npz [teeth.npy]"""
import sys, os, json, time
import numpy as np
from scipy.spatial import cKDTree
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, "..", "color_r1c"))
import c4_spot as C4  # noqa
import r6  # noqa
SIG = float(os.environ.get("SIG", 0.45)); RB = float(os.environ.get("RB", 3.0)); STEP = float(os.environ.get("STEP", 3.0))
BAND = float(os.environ.get("BAND", 0.45)); MAXDEV = float(os.environ.get("MAXDEV", 0.5))
t0 = time.time()
d = C4.load(sys.argv[1], sys.argv[2]); frame = np.load(sys.argv[3]).astype(bool)
V, F, L = d["v"], d["f"], d["l"].astype(np.int64)
fill = (d["src"] == -1) & ~d["cap"]
# black specks on the face next to the frame (not frame, not designed): small components touching the frame -> skin
if len(sys.argv) > 5:
    teeth = np.load(sys.argv[5]).astype(bool) & ~frame & ~d["protect"] & (L == 1)
    A_ = r6.normals(V, F)[1]
    L[teeth] = 0; d["l"] = L.astype(np.int16)
    print("teeth black -> skin mm2", round(float(A_[teeth].sum()), 3))
lock = d["protect"] | ~(frame | (L == 0)) | fill | d["cap"]
prot0 = d["protect"].copy(); V0, F0 = V.copy(), F.copy()
d["protect"] = d["protect"] | lock
fa, fb = r6.adjacency(F)
bd = (frame[fa] & ~fill[fa] & (L[fb] == 0) & ~frame[fb]) | (frame[fb] & ~fill[fb] & (L[fa] == 0) & ~frame[fa])
C = V[F].mean(1)
P = (C[fa[bd]] + C[fb[bd]]) / 2
pts = [P[0]]; dist = np.linalg.norm(P - P[0], axis=1)
while dist.max() > STEP:
    i = int(np.argmax(dist)); pts.append(P[i]); dist = np.minimum(dist, np.linalg.norm(P - P[i], axis=1))
spots = [{"id": f"frame_{k}", "p": [float(x) for x in p], "r": RB,
          "ops": [{"op": "csmooth", "a": 1, "b": 0, "sigma": SIG, "band": BAND, "min_len": 0.8, "max_dev": MAXDEV}]}
         for k, p in enumerate(pts)]
n0 = len(F)
d, rep = (d, {}) if os.environ.get("NOCS") == "1" else C4.run(d, spots, log=lambda *a: None)
info = {"spots": len(spots), "boundary_edges": int(bd.sum()), "faces_in": n0, "faces_out": len(d["f"]),
        "seconds": round(time.time() - t0, 1)}
skipped = [k for k, v in rep.items() if isinstance(v, dict) and any(isinstance(x, dict) and x.get("skipped") for x in v.values())]
info["skipped_spots"] = skipped
print(json.dumps(info))
sys.path.insert(0, H); import r1e  # noqa
fr2 = r1e.transfer(V0, F0, frame, d["v"], d["f"]); pr2 = r1e.transfer(V0, F0, prot0, d["v"], d["f"])
np.save(sys.argv[4].replace(".npz", "_frame.npy"), fr2); np.save(sys.argv[4].replace(".npz", "_prot.npy"), pr2)
np.savez(sys.argv[4], v=d["v"], f=d["f"].astype(np.int32), l=d["l"].astype(np.int16), cap=d["cap"], src=d["src"])
json.dump({"info": info, "spots": rep}, open(sys.argv[4] + ".json", "w"), indent=1, default=str)
