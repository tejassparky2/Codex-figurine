import zipfile, re, sys, numpy as np, os
a, b = sys.argv[1:3]; z = zipfile.ZipFile(a); w = zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED, compresslevel=9)
for i in z.infolist():
    x = z.read(i.filename)
    if "Objects/" in i.filename and i.filename.endswith(".model"):
        s = x.decode(); c, e = s.index("<vertices>") + 10, s.index("</vertices>"); P = np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', s[c:e]), float); Q = np.round(P, 5)
        F = np.load(sys.argv[3])["f"]; ar = lambda V: np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
        k = lambda V: len(np.unique(V, axis=0)); print("max move mm", abs(P - Q).max(), "| different points", k(P), "->", k(Q), "| zero-area faces", (ar(P) < 1e-10).sum(), "->", (ar(Q) < 1e-10).sum())
        x = (s[:c] + "".join(f'<vertex x="{p:.5f}" y="{q:.5f}" z="{r:.5f}"/>' for p, q, r in Q.tolist()) + s[e:]).encode()
    w.writestr(i.filename, x)
w.close(); print(os.path.getsize(b) / 2**20, "MiB")
