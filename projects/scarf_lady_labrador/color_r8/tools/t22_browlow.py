"""t22_browlow.py OLD.npz NEW.npz OUT.npz [KEEP=0.0] : r8f, the brow pad growth made a broken black line along the brows' LOWER edge seen from
below (zoom_all e-25).  The owner's circles were the top edge and the ends; the lower edge of r8e was clean.  Faces black in NEW, skin in OLD
(nearest old face), lying BELOW the OLD brow's lower edge in their face-frame column (minus KEEP mm) -> skin; columns past the old brow ends keep
the new black (the ends were circled)."""
import sys, os, numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import fgrid
A = np.load(sys.argv[1]); z = dict(np.load(sys.argv[2])); KEEP = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
o, eu, ev, en = fgrid.frame(); PPM = 50
V0 = A["v"]; F0 = A["f"].astype(np.int64); C0 = V0[F0].mean(1); V = z["v"]; F = z["f"].astype(np.int64); C = V[F].mean(1); L = z["l"].copy()
q0 = C0 - o; keep0 = (q0 @ ev > 0.7) & (q0 @ ev < 5.5) & (np.abs(q0 @ eu) < 13) & (np.linalg.norm(q0, axis=1) < 16)
g = fgrid.grid(V0, F0, keep0, o, eu, ev, en, -11.5, 13.5, 0.7, 5.5, PPM); fid = g["fid"]; lab = np.where(fid >= 0, A["l"][np.clip(fid, 0, None)], -1)
Bg = g["b"][:, 0]; Ag = g["a"][0]; blk = (lab == 1) & (Bg[:, None] > 1.2)
low = np.full(len(Ag), np.nan)
for j in range(len(Ag)):
    r = np.flatnonzero(blk[:, j])
    if len(r): low[j] = Bg[r].min()
ENDS = float(os.environ.get("ENDS", 0.8))                      # the brow INNER ends (circled) keep the pad paint: skip ENDS mm from each old brow's inner end
for side in (Ag < 1.0, Ag > 1.0):
    cols = np.flatnonzero(side & np.isfinite(low))
    if len(cols):
        inner = cols.max() if Ag[cols].mean() < 0 else cols.min(); low[np.abs(Ag - Ag[inner]) < ENDS] = np.nan
q = C - o; a, b = q @ eu, q @ ev; jj = np.clip(((a - Ag[0]) * PPM).round().astype(int), 0, len(Ag) - 1)
i0 = cKDTree(C0).query(C)[1]; was_skin = A["l"][i0] == 0
inband = (b > 0.9) & (b < 5.0) & (np.abs(a) < 13) & (np.linalg.norm(q, axis=1) < 16)
m = inband & (L == 1) & was_skin & np.isfinite(low[jj]) & (b < low[jj] - KEEP)
Ar = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
print("lower-edge growth back to skin:", int(m.sum()), "faces %.3f mm2" % Ar[m].sum())
L[m] = 0; z["l"] = L; np.savez(sys.argv[3], **z)
