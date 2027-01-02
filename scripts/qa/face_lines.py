"""face_lines.py MESH.npz --pal JOB.yaml --head x0,x1,y0,y1,z0,z1 --yaw Y [--sheet OUT.jpg] [--known "x,y,z;x,y,z"] : the face faults that passed every other check (owner 2026-12-24, eight circles on the scarf lady: "make sure from next all get catch").
Looks at the head from 10 sides round the way the face looks (--yaw as in quick_render) at 0.03 mm a pixel and lists
  RAGGED  a colour line that jumps more than --rag mm off its own smooth course (torn hairline, notched lash, white tab on the lip), where both colours lie on the same surface
  BARE    skin in a hollow beside white: mouth corner, inner eye corner, a gap at the teeth (tooth clay = white, lip = skin, NEVER black: RULES 4.3)
  MOUTH   black inside a mouth (mouth_black.py): teeth white, the rest skin, also when the approved picture is dark there.  Cannot be answered away
  DOT     a light dot in the eye with less than 0.85 mm of black to the next white: it prints as a bite out of the pupil.  Cannot be answered away: move it to the middle or leave it out
  SPILL   0.5 mm2 or more of a colour past the fold of the clay (black on the smooth lip under a moustache, on the nose, beside a brow).  The CLAY decides: repair it; "designed" is no answer
  SLIT    a narrow slit in the skin beside the hair (stubs of hair strands left skin)
Every row is looked at (--sheet draws them, biggest first), then repaired with scripts/auto/poly_paint.py or answered in writing:  --report R.json keeps the list, then  face_lines.py say R.json "1-6=inside the tooth crease, under 0.1 mm" "7=fixed" ...  check_ready.py --faces R.json FAILS while a row has no answer or the paint has changed since.  --known: how many of these places are found (test on his circles)."""
import argparse, json, sys, zlib, numpy as np, cv2; from pathlib import Path; from scipy import ndimage as ndi; from scipy.spatial import cKDTree
R_ = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(R_), str(R_ / "scripts"), str(R_ / "scripts" / "qa")]
import npz_store, review_crops as RC, spot_fix as SF  # noqa: F401
from qa_az import render as RD
def view(E, L, at, half, yaw, el, ppm):
    n = int(2 * half * ppm); d, r, u = SF.ray(yaw, el); u = u if u[2] >= 0 else -u; g = (np.arange(n) + .5) / ppm - half; X, Y = np.meshgrid(g, -g); o = np.asarray(at) + X[..., None] * r + Y[..., None] * u + 80 * d; i, t = E.cast(o.reshape(-1, 3).astype(np.float32), np.broadcast_to((-d).astype(np.float32), (n * n, 3)).copy()); i = np.asarray(i).reshape(n, n); t = np.asarray(t, float).reshape(n, n); ok = i >= 0; return np.where(ok, L[i], -1), np.where(ok, 80 - t, np.nan), lambda y, x: o[y, x] - t[y, x][..., None] * d
def ragged(lab, dep, ppm, rag, sig=.45):
    out = []
    for c in np.unique(lab[lab >= 0]):
        for k in cv2.findContours(ndi.binary_opening(lab == c, iterations=1).astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0]:
            k = k[:, 0].astype(float)
            if len(k) < 2 * ppm: continue
            s = ndi.gaussian_filter1d(k, sig * ppm, axis=0, mode="wrap"); s2 = ndi.gaussian_filter1d(k, 2, axis=0, mode="wrap"); t = np.gradient(s, axis=0); t /= np.maximum(np.linalg.norm(t, axis=1), 1e-9)[:, None]; w = ((s2 - s) * np.c_[-t[:, 1], t[:, 0]]).sum(1) / ppm; w = w - ndi.gaussian_filter1d(w, sig * 1.5 * ppm, mode="wrap")
            dt = np.gradient(s, axis=0); a = np.unwrap(np.arctan2(dt[:, 1], dt[:, 0])); bend = np.abs(np.gradient(a)) * ppm                # 1 / mm: real corners (lash tip, collar) bend the smooth line itself
            for j in np.flatnonzero((np.abs(w) > rag) & (bend < 1.6)): x, y = s2[j].astype(int); out.append((y, x, abs(w[j])))
    if not out: return []
    P = np.array(out); y, x = P[:, 0].astype(int), P[:, 1].astype(int); r = 5; f = np.where(np.isfinite(dep), dep, -1e3); st = ndi.maximum_filter(f, 2 * r + 1) - ndi.minimum_filter(f, 2 * r + 1); return P[st[np.clip(y, 0, len(f) - 1), np.clip(x, 0, len(f) - 1)] < .55]      # a jump in depth = a silhouette, not a line on the clay
def small_white(V, F, L, wh, big=30.):
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as CC
    k = np.flatnonzero(L == wh); out = np.zeros(len(F), int)
    if not len(k): return out
    f = F[k]; n, c = CC(coo_matrix((np.ones(3 * len(f)), (np.repeat(np.arange(len(f)), 3), f.ravel())), shape=(len(f), len(V))) @ coo_matrix((np.ones(3 * len(f)), (np.repeat(np.arange(len(f)), 3), f.ravel())), shape=(len(f), len(V))).T, directed=False); ar = np.linalg.norm(np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, 2]] - V[f[:, 0]]), axis=1) / 2; out[k[np.bincount(c, ar, n)[c] < big]] = 1; return out
def stamp(L): return [int(len(L)), int(zlib.crc32(np.bincount(np.asarray(L).astype(int), minlength=16).astype(np.int64).tobytes()))]      # which paint the report was made on
def open_rows(R): return [r["no"] for r in R["rows"] if not r.get("answer")]
def say(f, items):
    R = json.loads(Path(f).read_text(encoding="utf-8"))
    for q in items:
        a, w = q.split("=", 1); ks = [k for p in a.split(",") for k in (range(int(p.split("-")[0]), int(p.split("-")[-1]) + 1))]
        for r in R["rows"]: r["answer"] = w if r["no"] in ks and r["kind"] not in ("DOT", "MOUTH") else r.get("answer")      # a DOT and black in a mouth are repaired, never answered away
    Path(f).write_text(json.dumps(R, indent=1), encoding="utf-8"); print(len(R["rows"]), "rows, still open:", open_rows(R) or "none")
def dots(V, F, L, wh, bk, least=.85):
    """light dots whose black rim to the next white is thinner than two nozzle lines: painted round, printed as a bite out of the pupil (owner's photo 2026-12-25, hugging couple: gaps 0.03-0.1 mm; coder v8 0.65 leaked too, v9 0.97 printed clean)"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as CC
    w = F[L == wh]; out = []
    if not len(w): return out
    c = CC(coo_matrix((np.ones(2 * len(w)), (np.r_[w[:, 0], w[:, 1]], np.r_[w[:, 1], w[:, 2]])), shape=(len(V),) * 2), directed=False)[1][w[:, 0]]; ar = np.linalg.norm(np.cross(V[w[:, 1]] - V[w[:, 0]], V[w[:, 2]] - V[w[:, 0]]), axis=1) / 2; K = V[F[L == bk]].mean(1); T = cKDTree(K) if len(K) else None
    for k in np.unique(c):
        m = c == k; area = ar[m].sum(); p = V[np.unique(w[m])]
        if not .1 < area < 1.6 or T is None or np.ptp(p, axis=0).max() > 1.4 or np.mean(T.query(p)[0] < .3) < .5 or not (~m).any(): continue      # a dot = small, round, black round it
        d = cKDTree(V[np.unique(w[~m])]).query(p)[0].min()
        if d < least: out.append((*p.mean(0), float(d)))
    return out
def spills(V, F, L, names, b, least=.5):
    """strips of 0.5 mm2 and more where a colour runs past the fold of the clay (scripts/qa/bare_edge.py, head box only).  Owner 2026-12-25, coder man: he took 9.3 mm2 of black off the smooth lip under the moustache in Orca himself
    ("there were leaks in here i fixed them"); bare_edge had them at the top of its list and I had called them designed."""
    import subprocess, tempfile; t = Path(tempfile.mkdtemp()); np.savez(t / "h.npz", v=V, f=F, l=L); z = ",".join(f"{q:.2f}" for q in b.ravel())
    subprocess.run([sys.executable, str(R_ / "scripts/qa/bare_edge.py"), str(t / "h.npz"), str(t / "o.json"), "--names", ",".join(names), f"--zone={z}"], capture_output=True, timeout=150)
    J = json.loads((t / "o.json").read_text()) if (t / "o.json").is_file() else sys.exit("bare_edge.py gave no answer: the face is not checked"); return [(*[float(v) for v in q["at"]], float(q["area_mm2"])) for q in J["list"] if q["area_mm2"] >= least]
def main():
    if sys.argv[1:2] == ["say"]: return say(sys.argv[2], sys.argv[3:])
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("mesh"); [ap.add_argument(k, required=True) for k in ("--pal", "--head")]; ap.add_argument("--yaw", type=float, default=0); ap.add_argument("--rag", type=float, default=.075); ap.add_argument("--ppm", type=float, default=33); ap.add_argument("--sheet"); ap.add_argument("--report"); ap.add_argument("--name", default="face"); ap.add_argument("--known", default=""); ap.add_argument("--top", type=int, default=24); a = ap.parse_args()
    z, names, hx, C = SF.load(a.mesh, a.pal); names = list(names); V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(int); sk, wh, bk = (names.index(q) if q in names else -9 for q in ("skin", "white", "black")); b = np.array([float(q) for q in a.head.split(",")]).reshape(3, 2); at = b.mean(1); half = max(np.ptp(b[2]), np.ptp(b[0])) / 2 + 1; m = ((V[F].mean(1) >= b[:, 0] - 6) & (V[F].mean(1) <= b[:, 1] + 6)).all(1); F2, L2 = F[m], L[m]; E = RD.EmbreeIds(V, F2); rows = []; eye = small_white(V, F2, L2, wh)      # teeth and eyes, not a white mug or shirt
    for yaw, el in [(a.yaw + q, 7) for q in (-60, -35, -15, 0, 15, 35, 60)] + [(a.yaw, -28), (a.yaw - 25, -22), (a.yaw + 25, -22)]:
        lab, dep, pt = view(E, L2, at, half, yaw, el, a.ppm); tw = view(E, eye, at, half, yaw, el, a.ppm)[0] == 1; q = ragged(lab, dep, a.ppm, a.rag)
        if len(q): p = pt(q[:, 0].astype(int), q[:, 1].astype(int)); rows += [("RAGGED", *p_, s, yaw, el) for p_, s in zip(p, q[:, 2])]
        f = np.where(np.isfinite(dep), dep, np.nanmin(dep) - 1).astype(np.float32); K = lambda mm: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(mm * a.ppm) * 2 + 1,) * 2); S = lab == sk
        for kind, mm, deep, side, far, small in (("BARE", .5, .16, wh, 5, .04), ("SLIT", .13, .07, bk, 36, .012)):
            hole = S & (cv2.morphologyEx(f, cv2.MORPH_CLOSE, K(mm)) - f > deep) & ndi.binary_dilation(tw if kind == 'BARE' else lab == side, iterations=far); g, n = ndi.label(hole)
            for j in range(1, n + 1):
                yy, xx = np.nonzero(g == j)
                if len(yy) / a.ppm ** 2 < small: continue
                e = np.argmin(np.hypot(yy - yy.mean(), xx - xx.mean())); rows.append((kind, *pt(yy[e], xx[e]), len(yy) / a.ppm ** 2, yaw, el))
    P = np.array([r[1:4] for r in rows]); ins = ((P >= b[:, 0]) & (P <= b[:, 1])).all(1); rows = [r for r, k in zip(rows, ins) if k]; out = []
    for kind in ("RAGGED", "BARE", "SLIT"):      # one row per place: what lies closer than 0.8 mm belongs together
        R = sorted([r for r in rows if r[0] == kind], key=lambda r: -r[4]); used = np.zeros(len(R), bool); X = np.array([r[1:4] for r in R]).reshape(-1, 3)
        for i in range(len(R)):
            if used[i]: continue
            k = np.linalg.norm(X - X[i], axis=1) < .8; used |= k; out.append((*R[i], int(k.sum()), len({r[5:] for r, q in zip(R, k) if q})))
    out.sort(key=lambda r: ({"BARE": 0, "SLIT": 1, "RAGGED": 2}[r[0]], -r[4] * (1 + .3 * r[8])))
    out = [("SPILL", *q, a.yaw, 0, 1, 8) for q in spills(V, F2, L2, names, b)] + out
    out = [("DOT", *q, a.yaw, 0, 1, 9) for q in dots(V, F2, L2, wh, bk) if ((np.array(q[:3]) >= b[:, 0]) & (np.array(q[:3]) <= b[:, 1])).all()] + out
    import mouth_black as MB; out = [("MOUTH", *q[:4], a.yaw, 0, 1, 9) for q in MB.find(V, F, L, sk, wh, bk) if ((np.array(q[:3]) >= b[:, 0]) & (np.array(q[:3]) <= b[:, 1])).all()] + out                    # owner 2 Jan 2027: "how many time I have said no black in mouth"
    for i, r in enumerate(out, 1): print(f"{i:3d} {r[0]:7s} at {r[1]:.2f},{r[2]:.2f},{r[3]:.2f}  {r[4]:.3f} {'mm black between the light dot and the white: under 0.85 prints as one, REPAIR' if r[0] == 'DOT' else 'mm off' if r[0] == 'RAGGED' else 'mm2'}  seen from {r[8]} sides, best {r[5]:.0f},{r[6]:.0f}")
    cnt = {k: sum(r[0] == k for r in out) for k in ("MOUTH", "DOT", "SPILL", "BARE", "SLIT", "RAGGED")}; print("TOTAL", cnt)
    if a.known: Q = np.array([[float(v) for v in q.split(",")] for q in a.known.split(";")]); X = np.array([r[1:4] for r in out]).reshape(-1, 3); D = [np.linalg.norm(X - q, axis=1).min() if len(X) else 99 for q in Q]; print("known places found (within 2.5 mm):", sum(d < 2.5 for d in D), "of", len(Q), [round(d, 1) for d in D])
    if a.report:      # several faces in one file: each face adds its rows
        f = Path(a.report); R = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}; R = R if R.get("stamp") == stamp(L) else {"stamp": stamp(L), "rows": []}; keep = [r for r in R["rows"] if r["face"] != a.name]; old = {(r["kind"], *np.round(r["at"], 1)): r.get("answer") for r in R["rows"] if r["face"] == a.name}
        R["rows"] = keep + [dict(no=len(keep) + i, face=a.name, kind=r[0], at=[round(float(q), 2) for q in r[1:4]], size=round(float(r[4]), 3), answer=old.get((r[0], *np.round(r[1:4], 1)))) for i, r in enumerate(out, 1)]; f.write_text(json.dumps(R, indent=1), encoding="utf-8"); print("report", f, "open rows:", len(open_rows(R)))
    if a.sheet:
        SF.PX = 400; T = [SF.panel(C, r[1:4], 1.8, r[5], r[6], hx)[0] for r in out[:a.top]]; w = 6; from PIL import Image, ImageDraw; I = Image.new("RGB", (w * 400, -(-len(T) // w) * 400), "white")
        for i, t in enumerate(T): d = ImageDraw.Draw(t); d.rectangle([0, 0, 150, 18], fill="white"); d.text((3, 3), f"{i + 1} {out[i][0]} {out[i][4]:.2f}", fill="red"); I.paste(t, (i % w * 400, i // w * 400))
        I.save(a.sheet, quality=90)
    sys.exit(int(bool(out)))
if __name__ == "__main__": main()
