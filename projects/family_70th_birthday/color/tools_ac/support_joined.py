"""Where a slicer support touches a part's glasses, is the frame there JOINED to the head?  (owner 2026-12-02: "is
grandpa specs very strong to survive support and shipping?"; a free-standing rim with a support under it snaps when
the support is pulled off.)

Reads <slice_dir>/contacts_model.npy written by support_contacts.py (G-code support-interface points in model
coordinates + the colour above them).  For each contact on the frame colour above z_min: the frame face right above
it, then from 0.15 / 0.4 / 0.8 mm inside the frame, horizontal rays towards the face (back) and towards the head axis
(in).  Joined = some ray stays inside material for more than JOIN mm (it runs through the join into the head); free =
every ray leaves the frame within JOIN mm (air between frame and head there).
usage: python support_joined.py <name> <slice_dir> <frame_label> [z_min]
"""
import sys
from pathlib import Path

import numpy as np
from scipy.cluster.hierarchy import fcluster, linkage

H = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(H / "glasses_fuse"))
import raycam  # noqa: E402

JOIN = 5.0
name, sd, FL = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3])
zmin = float(sys.argv[4]) if len(sys.argv) > 4 else 105.0
P = np.load(__import__("os").environ.get("PART", str(H / "parts" / f"{name}.npz")))   # PART=... for an older part
V, F, L = P["v"].astype(float), P["f"].astype(np.int64), P["l"].astype(int)
sc = raycam.scene_of(V, F)
C = np.load(sd / "contacts_model.npy")
g = C[(C[:, 3] == FL) & (C[:, 2] > zmin)][:, :3]
fz = np.load(H / "glasses_fuse" / f"fill_{name}.npz")
back = -fz["fwd"].astype(float)
back[2] = 0
back /= np.linalg.norm(back)
c = V[F].mean(1)
band = (np.abs(c[:, 2] - (g[:, 2].mean() if len(g) else 0)) < 8) & np.isin(L, [0, 4])
axis = c[band].mean(0) if band.any() else c.mean(0)


def run(org, d):
    org = np.asarray(org, np.float32)
    d = np.asarray(d, np.float32)
    if d.ndim == 1:
        d = np.repeat(d[None], len(org), 0)
    res = sc.run(org, d, output=1)
    return np.where(res["geomID"] >= 0, res["tfar"], np.inf).astype(float)


if not len(g):
    print(f"{name}: no support touches the frame above z {zmin}")
    sys.exit(0)
t_up = run(g + [0, 0, 0.01], np.array([0, 0, 1.0]))
surf = g + np.c_[np.zeros(len(g)), np.zeros(len(g)), np.where(np.isfinite(t_up), t_up + 0.01, 0)]
inn = np.c_[axis[:2] - surf[:, :2], np.zeros(len(g))]
inn /= np.linalg.norm(inn, axis=1, keepdims=True) + 1e-12
best = np.zeros(len(g))
for h in (0.15, 0.4, 0.8):
    o = surf + [0, 0, h]
    for d in (back, inn):
        best = np.maximum(best, run(o, d))
joined = best > JOIN
print(f"{name}: {len(g)} support-interface moves touch the frame above z {zmin}: {joined.sum()} where it is joined "
      f"to the head ({joined.mean() * 100:.0f} %), {(~joined).sum()} where it stands free")
if len(g) > 1:
    cl = fcluster(linkage(g, "single"), 1.5, "distance")
    for k in np.unique(cl):
        m = cl == k
        p = g[m]
        print(f"   {m.sum():4d} moves at x {p[:, 0].min():.1f}..{p[:, 0].max():.1f} y {p[:, 1].min():.1f}..{p[:, 1].max():.1f} "
              f"z {p[:, 2].min():.1f}..{p[:, 2].max():.1f}: joined {joined[m].mean() * 100:.0f} %")
