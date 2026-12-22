"""patch3mf.py READY.3mf OLD.npz NEW.npz OUT.3mf : same file, same settings/supports/pause/placement; only the triangles on colour edges are cut and repainted.
NEW.parent = row of OLD the triangle came from (OLD rows = triangle order of the 3MF).
A colour that moves to another head at a pause has a different code above and below it: the code comes from the same colour at the same HEIGHT
(2026-12-22; before, the most common code was used: black hair repainted high up could have gone to the head of the low black)."""
import sys, re, zipfile, numpy as np
src, old, new, out = sys.argv[1:5]; o = np.load(old); n = np.load(new); V0, F0, L0 = o["v"].astype(float), o["f"].astype(np.int64), o["l"].astype(int); V, F, L, par = n["v"].astype(float), n["f"].astype(np.int64), n["l"].astype(int), n["parent"]
z = zipfile.ZipFile(src); name = [i for i in z.namelist() if "Objects/" in i and i.endswith(".model")][0]; s = z.read(name).decode()
a, b = s.index("<vertices>") + 10, s.index("</vertices>"); c, d = s.index("<triangles>") + 11, s.index("</triangles>")
P = np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"/>', s[a:b]), float); tri = re.findall(r"<triangle ([^>]*)/>", s[c:d]); assert len(P) == len(V0) and len(tri) == len(F0)
at = [dict(re.findall(r'(\w+)="([^"]*)"', t)) for t in tri]; T = np.array([[int(t["v1"]), int(t["v2"]), int(t["v3"])] for t in at]); assert (T == F0).all(), "triangle order differs"
A = np.c_[V0, np.ones(len(V0))]; M = np.linalg.lstsq(A, P, rcond=None)[0]; print("fit error max mm", abs(A @ M - P).max().round(6)); R = M[:3]; print("rigid", abs(R @ R.T - np.eye(3)).max().round(7))
assert np.allclose(V[:len(V0)], V0, atol=1e-9); Q = np.r_[P, np.c_[V[len(V0):], np.ones(len(V) - len(V0))] @ M]
col = np.array([t.get("paint_color", "") for t in at]); mp = {}; zf = lambda f: Q[f][:, :, 2].mean(1); z0 = zf(F0)
for k in np.unique(L0): u, ct = np.unique(col[L0 == k], return_counts=True); mp[k] = u[ct.argmax()]; print("label", k, "code", repr(mp[k]), "share", (ct.max() / ct.sum()).round(4))
newc = col[par].copy(); chg = np.flatnonzero(L != L0[par]); zn = zf(F[chg])
for k in np.unique(L[chg]):
    old = np.flatnonzero(L0 == k); me = chg[L[chg] == k]
    if not len(old): sys.exit(f"colour {k} is not in the print file yet: no head is planned for it, so it cannot be patched in (export the file again)")
    old = old[np.argsort(z0[old])]; zo = z0[old]; zm = zn[L[chg] == k]; i = np.clip(np.searchsorted(zo, zm), 1, len(zo) - 1) if len(zo) > 1 else np.zeros(len(zm), int); i = np.where(np.abs(zo[i - 1] - zm) < np.abs(zo[i] - zm), i - 1, i) if len(zo) > 1 else i
    newc[me] = col[old[i]]; far = np.abs(zo[i] - zm) > .5
    if far.any(): print(f"LOOK: {far.sum()} repainted faces of colour {k} lie more than 0.5 mm above or below any old {k}: check their head against the pauses")
    print("repainted to", k, {c: int((newc[me] == c).sum()) for c in np.unique(newc[me])})
sup = [" ".join(f'{k}="{v}"' for k, v in t.items() if k not in ("v1", "v2", "v3", "paint_color")) for t in at]
vs = "".join(f'<vertex x="{x:.6f}" y="{y:.6f}" z="{w:.6f}"/>' for x, y, w in Q)
ts = "".join(f'<triangle {sup[p] + " " if sup[p] else ""}v1="{i}" v2="{j}" v3="{k}"{f" paint_color={chr(34)}{q}{chr(34)}" if q else ""}/>' for (i, j, k), p, q in zip(F.tolist(), par.tolist(), newc.tolist()))
t = s[:a] + vs + s[b:c] + ts + s[d:]
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as w:
    for i in z.infolist():
        x = z.read(i.filename)
        if i.filename == name: x = t.encode()
        elif i.filename.endswith("model_settings.config"): x = re.sub(rb'face_count="%d"' % len(F0), b'face_count="%d"' % len(F), x)
        w.writestr(i.filename, x)
e = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); u, ct = np.unique(np.round(Q, 6), axis=0, return_counts=True); _, ec = np.unique(e, axis=0, return_counts=True)
ar = np.linalg.norm(np.cross(Q[F[:, 1]] - Q[F[:, 0]], Q[F[:, 2]] - Q[F[:, 0]]), axis=1) / 2
e0 = np.sort(np.r_[F0[:, [0, 1]], F0[:, [1, 2]], F0[:, [2, 0]]], 1); _, ec0 = np.unique(e0, axis=0, return_counts=True)
print(out, "faces", len(F0), "->", len(F), "| open edges", (ec0 == 1).sum(), "->", (ec == 1).sum(), "| >2", (ec0 > 2).sum(), "->", (ec > 2).sum(), "| twin verts", (ct > 1).sum(), "| zero area", (ar < 1e-9).sum())
for k in sorted(mp): q = L == k; print("label", k, "area mm2", (np.linalg.norm(np.cross(P[F0[L0 == k][:, 1]] - P[F0[L0 == k][:, 0]], P[F0[L0 == k][:, 2]] - P[F0[L0 == k][:, 0]]), axis=1).sum() / 2).round(1), "->", ar[q].sum().round(1), "print z", P[F0[L0 == k]][..., 2].min().round(2), P[F0[L0 == k]][..., 2].max().round(2), "->", Q[F[q]][..., 2].min().round(2), Q[F[q]][..., 2].max().round(2))
