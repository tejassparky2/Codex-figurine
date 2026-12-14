"""REJECTED 2026-12-14 (stage 3): the frame clay is already all black (notches 0); the spill rule turned the hinge
blocks to skin (the thickness ray calls them not thin): renders/s3_f2_frame.jpg.  Not in run_v8.sh.
color_v8 f2 (stage 3, row 4): his glasses frame edge, decided by the CLAY on the current mesh (h1 was rejected: its
frame mask was mapped from an old mesh by nearest centroid, missed the re-cut temple-arm faces and erased real arm black).
  frame clay  = s4's thickness test redone here: a ray from just inside a face along its inward normal leaves the solid
                within THIN = 2.2 mm (rims, bridge, temple arms ~1-1.5 mm; the head > 10 mm), in s4's box round his eyes;
                pieces of thin faces >= 8 mm2 (s4's rule) = FRAME.
  band        = faces within BAND = 0.3 mm of the frame-clay boundary (edge midpoints between FRAME and not FRAME).
  notches/specks: skin faces in the band ON frame clay (in FRAME)            -> black;
  spill       : black faces in the band NOT on frame clay, in a black-not-frame piece < PIECE = 3 mm2 (never the hair
                mass, never the lash: > 3.2 mm from both irises), along the temple arms only (|u| > 0.75 D) -> skin.
Every black face on frame clay stays black (the temple arms).  Nothing outside the band changes.
usage: f2_frame.py in.npz out.npz   -> work/f2.json"""
import sys, json
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parents[2] / "scripts")); sys.path.insert(0, str(H / "xlib/lib"))
import numpy as np, v8, meshops
import common as C
import trimesh
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

THIN, BAND, PIECE = 2.2, 0.3, 3.0
z = dict(np.load(sys.argv[1])); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
per = z["person"].astype(np.int64)
fr = json.load(open(H / "work/frames.json"))["groom"]
o, R, U, N = (np.asarray(fr[k], float) for k in ("origin", "right", "up", "normal")); D = fr["interocular_mm"]
c = V[F].mean(1); rel = c - o
u, v, n = rel @ R / D, rel @ U / D, rel @ N
box = (per == 0) & (np.abs(u) < 1.35) & (v > -0.75) & (v < 0.6) & (n > -1.2 * D)
idx = np.flatnonzero(box)
m = trimesh.Trimesh(V, F, process=False)
fn = m.face_normals[idx]
org = c[idx] - fn * 1e-3
loc, ri, ti = m.ray.intersects_location(org, -fn, multiple_hits=False)
t = np.full(len(idx), np.inf); t[ri] = np.linalg.norm(loc - org[ri], axis=1)
thin = np.zeros(len(F), bool); thin[idx[t < THIN]] = True
fa, fb, ev = meshops.face_adjacency(F, len(V)); _, ar = meshops.face_normals_areas(V, F)


def comps(mask):
    k = mask[fa] & mask[fb]
    nn, cl = connected_components(coo_matrix((np.ones(k.sum()), (fa[k], fb[k])), shape=(len(F),) * 2), directed=False)
    a = np.bincount(cl[mask], ar[mask], nn)
    return cl, a


cl, a = comps(thin)
FRAME = thin & (a[cl] >= 8.0)
print("frame clay", round(float(ar[FRAME].sum()), 1), "mm2;", "black on it", round(float(ar[FRAME & (L == v8.BLACK)].sum()), 1),
      "skin on it", round(float(ar[FRAME & (L == v8.SKIN)].sum()), 2), "white on it", round(float(ar[FRAME & (L == v8.WHITE)].sum()), 2))
bd = FRAME[fa] != FRAME[fb]
mids = (V[ev[bd, 0]] + V[ev[bd, 1]]) / 2
dband, _ = cKDTree(mids).query(c[idx], distance_upper_bound=BAND)
band = np.zeros(len(F), bool); band[idx[np.isfinite(dband)]] = True
il, ir = C.iris_centres("groom")
far = (np.linalg.norm(c - il, axis=1) > 3.2) & (np.linalg.norm(c - ir, axis=1) > 3.2)
# notches / specks: skin on frame clay inside the band
notch = band & FRAME & (L == v8.SKIN)
# spill: black not on frame clay, small black-not-frame piece (whole box), in the band, away from the eyes
bnf = box & (L == v8.BLACK) & ~FRAME
clb, ab = comps(bnf)
# only along the TEMPLE ARMS (|u| > 0.75 D, as h1): over the eyes the black next to the bar is his brows (paint nothing
# there: owner's call) and the lash; a first run without this would have turned 6.1 mm2 of brow to skin
spill = band & bnf & (ab[clb] < PIECE) & far & (np.abs(u) > 0.75)
rep = dict(THIN=THIN, BAND=BAND, PIECE=PIECE, frame_mm2=round(float(ar[FRAME].sum()), 2),
           notch_skin_to_black_mm2=round(float(ar[notch].sum()), 4), notch_faces=int(notch.sum()),
           spill_black_to_skin_mm2=round(float(ar[spill].sum()), 4), spill_faces=int(spill.sum()),
           spill_at=np.round(c[spill].mean(0), 2).tolist() if spill.any() else None)
print(rep)
L[notch] = v8.BLACK; L[spill] = v8.SKIN
z["l"] = L.astype(np.uint8)
np.savez(sys.argv[2], **z)
np.save(H / "work/f2_frame_mask.npy", FRAME)
json.dump(rep, open(H / "work/f2.json", "w"), indent=1)
