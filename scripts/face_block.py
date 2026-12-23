"""face_block.py IN.3mf MODEL.npz OUT.3mf --box x0,x1,y0,y1,z0,z1 [--box ...] [--front .25] : no tree support on a face, whatever the slicer decides: support BLOCKER on every triangle in the boxes (model mm, upright)
that looks to the front (normal y <= --front) or is an eye / lip / nose side; undersides that need a support (chin, ear lobe) stay outside the boxes.  MODEL = same triangle order as the 3MF.
(owner 2026-12-23: his Orca grew two branches into the dog's mouth that our slice did not have.)"""
import argparse, sys, zipfile; from pathlib import Path; import numpy as np; sys.path.insert(0, str(Path(__file__).resolve().parent)); import fast3mf
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("src"); ap.add_argument("model"); ap.add_argument("out"); ap.add_argument("--box", action="append", required=True); ap.add_argument("--front", type=float, default=.25); ap.add_argument("--under", action="append", default=[], help="boxes where every UNDERSIDE is blocked too: a gap between fingers where a support could not be pulled out"); a = ap.parse_args()
z = np.load(a.model); V, F = z["v"].astype(float), z["f"]; C = V[F].mean(1); N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); A = np.linalg.norm(N, axis=1); N /= A[:, None] + 1e-15; sel = np.zeros(len(F), bool)
for b in a.box: q = [float(x) for x in b.split(",")]; sel |= (C[:, 0] > q[0]) & (C[:, 0] < q[1]) & (C[:, 1] > q[2]) & (C[:, 1] < q[3]) & (C[:, 2] > q[4]) & (C[:, 2] < q[5]) & (N[:, 1] <= a.front)
for b in a.under: q = [float(x) for x in b.split(",")]; sel |= (C[:, 0] > q[0]) & (C[:, 0] < q[1]) & (C[:, 1] > q[2]) & (C[:, 1] < q[3]) & (C[:, 2] > q[4]) & (C[:, 2] < q[5]) & (N[:, 2] < .1)
s = zipfile.ZipFile(a.src); w = zipfile.ZipFile(a.out, "w", zipfile.ZIP_DEFLATED, compresslevel=6)
for i in s.infolist():
    x = s.read(i.filename)
    if "Objects/" in i.filename and i.filename.endswith(".model"):
        extra = x.count(b"<triangle ") - len(sel); assert 0 <= extra < 1000, "the model does not belong to this file"      # an infill box is a second small object behind the figure
        x = fast3mf.set_support_paint(x, np.r_[sel, np.zeros(extra, bool)], "8")
    w.writestr(i, x)
w.close(); print(f"face blocked: {A[sel].sum() / 2:.0f} mm2, {sel.sum()} triangles")
