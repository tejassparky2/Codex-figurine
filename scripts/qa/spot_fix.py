"""spot_fix.py : from "this spot is wrong" to a repaired spot in two commands (2026-12-22, built with Opus 5.6's eyes in the loop).

  1  python scripts/qa/spot_fix.py sheet MESH.npz DIR --pal JOB.yaml --candidates candidates.json --answers answers.json     (auto_review.py's files)
                                        or  --at name:x,y,z[:half mm] ...                                                    (owner circles)
     finds for every spot the direction a person really sees it from (elev -20..40, rays), leaves out what nobody can see, and draws paint | clay
     close-ups with a pixel ruler -> DIR/spots_N.jpg (never larger than the model sees 1:1), DIR/points.npz, DIR/picks_example.json
  2  look at the sheets, write DIR/picks.json: {"<name>": {"skin": [[x, y], ...], "black": [[x, y], ...]}}   = this pixel IS this colour (3-6 points a spot,
     at least one on the wrong patch and one on each side of the wanted edge)
  3  python scripts/qa/spot_fix.py apply MESH.npz DIR OUT.npz --pal JOB.yaml
     scripts/auto/fix_spot.py puts the border into the sculpted fold between the points.  Prints mm2 per spot, checks that the clay is untouched and that
     no new crumbs appeared -> DIR/after_N.jpg (before | after).  Look at every spot; the print file changes only after the owner's OK.
Why points and not fully automatic: measured on 109 owner circles, the clay alone does not know WHICH side is right (wrong paint 149 -> 151 mm2); with the right
colour named at 1 / 2 / 3 points it fell 147 -> 105 / 75 / 62 mm2 (scripts/qa/circle_recall/fix_score.py, docs/OPUS_5_6.md)."""
from __future__ import annotations
import argparse, json, sys, time
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts" / "qa"), str(ROOT / "scripts" / "auto"), str(ROOT / "scripts"), str(ROOT)]
import npz_store  # noqa: F401,E402
import review_crops as RC  # noqa: E402
PX, COLS, ROWS = 540, 2, 3                                    # 2160 x 1620 a sheet = seen 1:1 (limit 2576 px and 4784 tiles of 28 px)


def ray(yaw, elev):
    y, e = np.radians([yaw, elev]); d = np.array([-np.sin(y) * np.cos(e), -np.cos(y) * np.cos(e), np.sin(e)]); r = np.array([np.cos(y), -np.sin(y), 0.]); return d, r, np.cross(d, r) * 1.   # to the camera, right, up


def panel(C, at, half, yaw, elev, hexes, clay=False):
    """flat picture + face id + 3D point of every pixel, cast from outside the figure (what hides the spot in life hides it here)"""
    C.seen(at, yaw, elev); d, r, u = ray(yaw, elev); u = u if u[2] >= 0 else -u; g = (np.arange(PX) + .5) / PX * 2 - 1; X, Y = np.meshgrid(g * half, -g * half); o = np.asarray(at, float) + X[..., None] * r + Y[..., None] * u + 60 * d
    i = C.rays[0].run(o.reshape(-1, 3).astype(np.float32), np.repeat(-d[None], PX * PX, 0).astype(np.float32), query="INTERSECT").reshape(PX, PX); ok = i >= 0
    n = C.n[i]; c = C.cen[i]; t = ((c - o) * n).sum(-1) / np.where(np.abs(n @ -d) < 1e-6, 1e-6, n @ -d); p = o + t[..., None] * -d; sh = np.clip(np.abs(n @ d), 0, 1)[..., None] * .55 + .45
    base = np.array([[int(h[k:k + 2], 16) for k in (1, 3, 5)] for h in hexes], float); base[base.sum(1) < 90] += 38                                 # black lifted a little so its shape shows
    im = np.where(ok[..., None], base[C.L[i]] * sh, 255.); cl = np.where(ok[..., None], 215. * np.clip(n @ (d + .5 * u - .4 * r), 0, 1.35)[..., None] * .72 + 18, 255.) * np.ones(3)
    return Image.fromarray(np.clip(cl if clay else im, 0, 255).astype(np.uint8)), i, p


def ruler(im, name):
    d = ImageDraw.Draw(im)
    for k in range(60, PX, 60):
        d.line([k, 0, k, 7 if k % 120 else 13], fill="red"); d.line([0, k, 7 if k % 120 else 13, k], fill="red")
        if not k % 120: d.text((k + 3, 2), str(k), fill="red"); d.text((2, k + 2), str(k), fill="red")
    d.rectangle([PX - 9 * len(name) - 8, PX - 18, PX, PX], fill="white"); d.text((PX - 9 * len(name) - 2, PX - 16), name, fill="red"); return im


def spots(a):
    S = []
    for q in a.at: n, p, *h = q.split(":"); S.append((n, [float(v) for v in p.split(",")], float(h[0]) if h else 4., *([tuple(float(v) for v in h[1].split(","))] if len(h) > 1 else [])))   # name:x,y,z[:half[:yaw,elev]]
    if a.candidates:
        C = json.loads(Path(a.candidates).read_text()); C = C if isinstance(C, list) else C.get("spots", C.get("list")); A = json.loads(Path(a.answers).read_text()) if a.answers else None
        S += [(str(c["no"]), c["at"], 4.) for c in C if "no" in c and (A is None or (A.get(str(c["no"]), {}).get("fault") and A[str(c["no"])].get("sure", 2) >= a.sure))]
    return S


def load(mesh, pal):
    z = np.load(mesh); names, hx = RC.hexes(pal); return z, names, hx, RC.Crops(z["v"], z["f"], z["l"], hx, -1)


def sheets(P, out, stem):
    k = COLS * ROWS; files = []
    for j in range(0, len(P), k):
        rows = -(-len(P[j:j + k]) // COLS); o = Image.new("RGB", (2 * COLS * PX, rows * PX), "white")
        for q, (l, r) in enumerate(P[j:j + k]): o.paste(l, (q % COLS * 2 * PX, q // COLS * PX)); o.paste(r, (q % COLS * 2 * PX + PX, q // COLS * PX))
        f = out / f"{stem}_{j // k + 1}.jpg"; o.save(f, quality=93); files.append(str(f))
    return files


def sheet(a):
    z, names, hx, C = load(a.mesh, a.pal); out = Path(a.dir); out.mkdir(parents=True, exist_ok=True); K, P, meta = {}, [], {}
    for n, at, half, *ye in spots(a):
        s, y, e = (1., *ye[0]) if ye else max((C.seen(at, y, e) * (1 - .002 * abs(e)), y, e) for y in ([a.yaw] if a.yaw is not None else range(-180, 180, 15)) for e in ([a.elev] if a.elev is not None else (-20, 0, 20, 40)))
        if s < a.min_seen: print(f"{n:12s} hidden (seen {s:.2f}): left out"); continue
        im, i, p = panel(C, at, half, y, e, hx); cl, *_ = panel(C, at, half, y, e, hx, True); here = np.unique(C.L[i[i >= 0]])
        P.append((ruler(im, f"{n}  yaw {y} elev {e}"), ruler(cl, f"{2 * half:.0f} mm"))); K[n + "_p"] = p.astype(np.float32); K[n + "_i"] = i.astype(np.int32); meta[n] = dict(at=list(map(float, at)), half=half, yaw=y, elev=e)
        print(f"{n:12s} yaw {y:4.0f} elev {e:3.0f} seen {s:.2f}  colours: {', '.join(names[k] for k in here)}")
    np.savez_compressed(out / "points.npz", **K); (out / "views.json").write_text(json.dumps(meta, indent=1)); (out / "picks_example.json").write_text(json.dumps({n: {"skin": [[270, 270]]} for n in list(meta)[:1]}))
    print("\n".join(sheets(P, out, "spots")))


def pieces(F, L, n):
    """number of the one-colour piece every face lies on"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    e = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); k = e[:, 0].astype(np.int64) * n + e[:, 1]; o = np.argsort(k, kind="stable"); f = np.tile(np.arange(len(F)), 3)[o]; k = k[o]; m = np.flatnonzero(k[1:] == k[:-1]); x, y = f[m], f[m + 1]; s = L[x] == L[y]
    return connected_components(coo_matrix((np.ones(s.sum()), (x[s], y[s])), shape=(len(F),) * 2), directed=False)[1]


def crumbs(F, L, area, n):
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    e = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); k = e[:, 0].astype(np.int64) * n + e[:, 1]; o = np.argsort(k, kind="stable"); f = np.tile(np.arange(len(F)), 3)[o]; k = k[o]; m = np.flatnonzero(k[1:] == k[:-1]); x, y = f[m], f[m + 1]; s = L[x] == L[y]
    _, c = connected_components(coo_matrix((np.ones(s.sum()), (x[s], y[s])), shape=(len(F),) * 2), directed=False); q = np.bincount(c, area); return int(((q > .02) & (q < .5)).sum())


def apply(a):
    from fix_spot import Fixer
    t = time.time(); z, names, hx, C = load(a.mesh, a.pal); D = Path(a.dir); K = np.load(D / "points.npz"); M = json.loads((D / "views.json").read_text()); Q = json.loads(Path(a.picks or D / "picks.json").read_text())
    X = Fixer(z["v"], z["f"], z["l"]); L0 = X.L.copy(); pr = z["protect"].astype(bool) if "protect" in z.files and not a.free else None; PR0 = z["protect"].astype(bool) if "protect" in z.files else None; PC = pieces(X.F, X.L, len(X.V)); SZ = np.bincount(PC)
    for n, cols in Q.items():
        H = []
        for c, pts in cols.items():
            for x, y in pts:
                if K[n + "_i"][int(y), int(x)] < 0: sys.exit(f"spot {n}: pixel {x},{y} is background")
                H.append((K[n + "_p"][int(y), int(x)].astype(float), names.index(c)))
        p = np.array([h[0] for h in H]); at = p.mean(0); R = max(2.5, np.linalg.norm(p - at, axis=1).max() + 1.3); near = np.flatnonzero(np.linalg.norm(X.cen - at, axis=1) < R); hit = np.unique(PC[X.tree.query(p)[1]])
        lone = [c for c in np.unique(PC[near]) if c not in hit and SZ[c] == (PC[near] == c).sum() and X.area[near[PC[near] == c]].sum() > .3]; keepf = (np.zeros(len(X.L), bool) if pr is None else pr.copy()); far = PR0 & (np.min([np.linalg.norm(X.cen - q, axis=1) for q in p], axis=0) > .8) if a.free and PR0 is not None else None; keepf = keepf | far if far is not None else keepf; keepf[near[np.isin(PC[near], lone)]] = True      # a whole painted piece nobody marked (a brow!) stays as it is
        other = ~np.isin(X.L, [names.index(c) for c in cols]) & ~np.isin(PC, hit); keepf = keepf | other; w = np.unique(X.L[near][other[near]])   # a colour in the window nobody named stays as it is (order 55: a moustache end was wiped, 2026-12-23)
        if len(w): print(f"{n:12s} not named, kept as it is: " + ", ".join(names[i] for i in w))
        o = X.solve(at, R / 2.5, keep=a.keep, hints=H, pin=a.pin, protect=keepf); print(f"{n:12s}", {k: v for k, v in o.items() if k[0] != "_"})
    d = dict(z); d["l"] = X.L.astype(z["l"].dtype); np.savez(a.out, **d); ch = X.L != L0; c0, c1 = crumbs(X.F, L0, X.area, len(X.V)), crumbs(X.F, X.L, X.area, len(X.V))
    print(f"{a.out}: {ch.sum()} faces, {X.area[ch].sum():.2f} mm2 repainted, clay untouched, crumbs (0.02-0.5 mm2) {c0} -> {c1}, {time.time() - t:.0f} s" + ("   LOOK: new crumbs" if c1 > c0 else ""))
    B = RC.Crops(z["v"], z["f"], X.L, hx, -1); print("\n".join(sheets([(ruler(panel(C, M[n]["at"], M[n]["half"], M[n]["yaw"], M[n]["elev"], hx)[0], n + " before"), ruler(panel(B, M[n]["at"], M[n]["half"], M[n]["yaw"], M[n]["elev"], hx)[0], n + " after")) for n in Q], D, "after")))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = ap.add_subparsers(dest="cmd", required=True)
    p = s.add_parser("sheet"); p.add_argument("mesh"); p.add_argument("dir"); p.add_argument("--pal", required=True); p.add_argument("--candidates"); p.add_argument("--answers"); p.add_argument("--at", action="append", default=[]); p.add_argument("--sure", type=int, default=2); p.add_argument("--min-seen", type=float, default=.08); p.add_argument("--yaw", type=float, help="fixed direction instead of the best one"); p.add_argument("--elev", type=float)
    p = s.add_parser("apply"); p.add_argument("mesh"); p.add_argument("dir"); p.add_argument("out"); p.add_argument("--pal", required=True); p.add_argument("--picks"); p.add_argument("--keep", type=float, default=.3); p.add_argument("--pin", type=float, default=.15); p.add_argument("--free", action="store_true", help="also change faces marked protect, but only within 0.8 mm of a pick (else black runs round the designed eye)")
    a = ap.parse_args(argv); (sheet if a.cmd == "sheet" else apply)(a)


if __name__ == "__main__": main()
