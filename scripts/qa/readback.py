"""readback.py READY.3mf MESH.npz --tilt T --heads "0;1>75.22>2;3" [--as 6=4] : the colours that will really PRINT (paint codes + pause changes at the tilted height) against the mesh we meant to print.
--heads: one entry per toolhead in file order, label number(s) of the npz; "a>Z>b" = label a, changed to b from height Z mm. --as 6=4: label 6 prints as 4 (gold brushed on purple).  PASS = < 2 mm2 wrong."""
import argparse, re, sys, zipfile, numpy as np
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("file"); ap.add_argument("mesh"); ap.add_argument("--tilt", type=float, default=0); ap.add_argument("--heads", required=True); ap.add_argument("--as", dest="al", default=""); a = ap.parse_args()
code = {b"": 0, b"4": 0, b"8": 1, b"0C": 2, b"1C": 3, b"2C": 4}; z = zipfile.ZipFile(a.file); m = [k for k in z.namelist() if k.endswith(".model") and "Objects" in k][0]; b = z.read(m); b = b[:b.index(b"</object>")]
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0]); import fast3mf
r_ = fast3mf.parse_mesh(b)
if r_ is None:      # old reader
    T = re.findall(rb"<triangle ([^>]*)/>", b); F = np.empty((len(T), 3), int); S = np.zeros(len(T), int)
    for i, t in enumerate(T): q = dict(re.findall(rb'(\w+)="([^"]*)"', t)); F[i] = int(q[b"v1"]), int(q[b"v2"]), int(q[b"v3"]); S[i] = code.get(q.get(b"paint_color", b""), -1)
else:
    F = r_[1]; pc = r_[3] or [""] * len(F); u, k = np.unique(np.array(pc, object).astype(str), return_inverse=True); S = np.array([code.get(x.encode(), -1) for x in u])[k]
w = np.load(a.mesh); W, G, l = w["v"].astype(float), w["f"], w["l"].astype(int).copy()
for q in filter(None, a.al.split(",")): x, y = map(int, q.split("=")); l[l == x] = y
r = np.radians(-a.tilt); zz = -np.sin(r) * W[:, 1] + np.cos(r) * W[:, 2]; zz -= zz.min(); H = zz[G].mean(1); ar = np.linalg.norm(np.cross(W[G[:, 1]] - W[G[:, 0]], W[G[:, 2]] - W[G[:, 0]]), axis=1) / 2; o = np.full(len(S), -1)
if len(F) != len(G) or not (F == G).all(): sys.exit("FAIL: the file holds a different mesh than %s (%d / %d faces)" % (a.mesh, len(F), len(G)))
for k, q in enumerate(a.heads.split(";")):
    p = q.split(">"); s = S == k; o[s] = int(p[0])
    for j in range(1, len(p), 2): o[s & (H >= float(p[j]))] = int(p[j + 1])
bad = o != l; mm = ar[bad].sum(); print("faces", len(F), "top %.2f mm" % zz.max(), "unknown codes", (S < 0).sum(), "wrong colour mm2 %.2f" % mm, {(int(x), int(y)): round(float(ar[bad & (l == x) & (o == y)].sum()), 2) for x, y in set(zip(l[bad], o[bad]))}); print("PASS" if mm < 2 else "FAIL"); sys.exit(int(mm >= 2))
