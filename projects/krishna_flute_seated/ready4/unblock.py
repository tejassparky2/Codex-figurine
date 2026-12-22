"""open the support blocker on the hidden underside of the beard at z 67.7 (5 mm2 started in the air); face front stays blocked"""
import sys, zipfile, re, numpy as np
src, out, npz, sup = sys.argv[1:5]; d = np.load(npz); V, F, l = d["v"], d["f"], d["l"]; s = np.load(sup); C = V[F].mean(1); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); a = np.linalg.norm(n, axis=1); nz = n[:, 2] / np.maximum(a, 1e-12); a /= 2
p = np.array([131.5, 127., 67.7]); q = (l == 3) & (s == "8") & (np.linalg.norm(C - p, axis=1) < 5) & (nz < -.35) & (C[:, 2] < 69.2); print("opened", q.sum(), "faces", a[q].sum().round(1), "mm2, y", C[q][:, 1].min().round(1), C[q][:, 1].max().round(1), "z", C[q][:, 2].min().round(2), C[q][:, 2].max().round(2))
z = zipfile.ZipFile(src); w = zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9)
for i in z.infolist():
    x = z.read(i.filename)
    if "Objects/" in i.filename and i.filename.endswith(".model"):
        t = x.decode(); c, e = t.index("<triangles>") + 11, t.index("</triangles>"); L = t[c:e].split("/>"); assert len(L) - 1 == len(F), (len(L), len(F))
        for k in np.flatnonzero(q): L[k] = L[k].replace(' paint_supports="8"', "").replace('paint_supports="8" ', "")
        x = (t[:c] + "/>".join(L) + t[e:]).encode()
    w.writestr(i.filename, x)
w.close()
