"""t1b_despike.py BEFORE.npz AFTER.npz EDGE.npy OUT.npz : after retouch.py applied rt_r8_teeth.json, faces it turned skin -> white whose centroid
lies more than 0.02 mm BELOW the smoothed band edge (t1_band.py, picture view yaw 0 elev 7) go back to skin.  They are lip triangles cut
off at the outline that showed as white spikes hanging under the teeth (work/tz_t1.jpg)."""
import sys
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
ROOT = Path("C:/Users/tejas/Documents/figurines"); sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from qa_az import render as RD
z0 = np.load(sys.argv[1]); z = dict(np.load(sys.argv[2])); E = np.load(sys.argv[3])
V = z["v"]; F = z["f"].astype(np.int64); L = z["l"].copy(); C = V[F].mean(1)
c = np.array([-29.3, -35.2, 113.0]); d, s, u = RD.basis(RD.view_dir(0, 7.0))
box = np.flatnonzero((np.abs((C - c) @ s) < 3.2) & (np.abs((C - c) @ u) < 3.2) & (L == 2))
C0 = z0["v"][z0["f"]].mean(1); near0 = np.flatnonzero(np.linalg.norm(C0 - c, axis=1) < 6)
k = cKDTree(C0[near0]).query(C[box])[1]; was = z0["l"][near0[k]]
new = box[was == 0]; uu = (C[new] - c) @ s; vv = (C[new] - c) @ u
ok = np.isfinite(E[:, 1]); ev = np.interp(uu, E[ok, 0], E[ok, 1], left=np.nan, right=np.nan)
spike = new[np.isfinite(ev) & (vv < ev - 0.02)] if True else []
nofit = new[~np.isfinite(ev)]
A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
print(f"new white {len(new)} faces {A[new].sum():.3f} mm2; spikes below the edge -> skin {len(spike)} faces {A[spike].sum():.3f} mm2; outside the edge columns {A[nofit].sum():.3f} mm2")
L[spike] = 0; z["l"] = L; np.savez(sys.argv[4], **z)
