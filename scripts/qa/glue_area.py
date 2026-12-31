"""glue_area.py : do the glue faces TOUCH, FLAT ON FLAT?  Run on every glued file, all parts in their glued position, one frame.
  glue_area.py NAME=part.npz ... --joint "holder>head@0,0,1" --joint "wheel>body+floor@1,0,0" --file PRINT.3mf ... [--curved "man=note: why it is hard to make flat"]
        holder>head@0,0,1 = holder goes into head, pushed along 0,0,1.  Per joint: area where two faces look at each other within --gap mm, how much of the pushed face touches, and the biggest FLAT face that lies parallel on a flat face.
        --file writes PRINT.glue.json beside the print file; scripts/owner_rules.py (rule glue-area) refuses a file without it.
  glue_area.py --none "one piece, only its flat soles go on the base" --file PRINT.3mf        nothing of this file is glued to another printed part
Owner 2026-12-30: "Head not getting glued tried many" / "Why you didn't made then glue perfect?" / "Please add glue faces should always flat touch add to tool and rules".  The spare holder of the wobble heads was flat, the hole in the head a cone:
it passed "goes in, no overlap, 0.15 mm room" and touched the head along its edge only.
FAIL (exit 1): under --min mm2 of glue area | less than --share of the pushed face touches | no flat-on-flat face of --flat mm2.
NO EXCEPTIONS (owner 2026-12-31 "There is no expectations all should be perfect fit glue and look same from front this is important rule no mistakes allowed"): --curved only writes the note, the joint still FAILS: change the part."""
import argparse, hashlib, json, sys, time, numpy as np; from pathlib import Path; from scipy.spatial import cKDTree
def pts(v, f, per=12, top=1500000):
    T = v[f]; k = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); a = np.linalg.norm(k, axis=1); g = a > 1e-9; T, k, a = T[g], k[g], a[g]; S = a.sum() / 2; N = int(min(top, max(S * per, 20000))); r = np.random.default_rng(1); i = r.choice(len(T), N, p=a / a.sum()); u = r.random((N, 2)); s = u.sum(1) > 1; u[s] = 1 - u[s]
    return T[i, 0] + u[:, :1] * (T[i, 1] - T[i, 0]) + u[:, 1:] * (T[i, 2] - T[i, 0]), (k / a[:, None])[i], S / N
def area(A, Bs, gap=.45):                                # A, Bs = pts(...) -> area, hit mask, gap and the other face's normal per point
    p, n, w = A; best = np.full(len(p), np.inf); m2 = np.zeros((len(p), 3))
    for q, m, _ in Bs:
        d, i = cKDTree(q).query(p, distance_upper_bound=gap, workers=-1); h = np.isfinite(d); h[h] = (n[h] * m[i[h]]).sum(1) < -.7; t = h & (d < best); best[t] = d[t]; m2[t] = m[i[t]]
    return np.isfinite(best).sum() * w, np.isfinite(best), best, m2
def flats(A, hit, m2, tol=.06, ang=.9985, small=8.):       # flat faces of A that lie parallel (3 deg) on a flat face of the partner: areas, biggest first
    p, n, w = A[0][hit], A[1][hit], A[2]; k = (n * m2[hit]).sum(1) < -ang; p, n = p[k], n[k]; out = []
    while len(p) * w > small and len(out) < 12:
        s = np.random.default_rng(len(out)).choice(len(p), min(400, len(p)), replace=False); N = n[s]; D = (p[s] * N).sum(1); q = p[::max(1, len(p) // 20000)]; m = n[::max(1, len(p) // 20000)]
        c = np.array([((m @ N[i] > ang) & (np.abs(q @ N[i] - D[i]) < tol)).sum() for i in range(len(s))]); i = c.argmax(); t = (n @ N[i] > ang) & (np.abs(p @ N[i] - D[i]) < tol); a = t.sum() * w
        if a < small: break
        out.append(round(float(a), 1)); p, n = p[~t], n[~t]
    return out
sha = lambda f: hashlib.sha1(Path(f).read_bytes()).hexdigest(); side = lambda f: Path(f).with_suffix(".glue.json")
def judge(M, joints, curved=None, mn=60., gap=.45, share=.5, flat=40.):
    R = []; curved = curved or {}
    for j in joints:
        j, _, push = j.partition("@"); x, B = j.split(">"); S, h, g, m2 = area(M[x], [M[b] for b in B.split("+")], gap); F = flats(M[x], h, m2); r = None
        if push: d = np.array([float(q) for q in push.split(",")]); d /= np.linalg.norm(d); f = M[x][1] @ d > .5; r = round(float((h & f).sum() / max(f.sum(), 1)), 2)
        why = [t for t, bad in ((f"only {S:.0f} mm2 of glue area", S < mn), (f"only {100 * (r or 0):.0f} % of the pushed face touches", r is not None and r < share), (f"no flat face: biggest flat on flat {F[0] if F else 0:.0f} mm2", (F[0] if F else 0) < flat)) if bad]
        R.append(dict(joint=j, mm2=round(float(S)), gap=round(float(np.median(g[h])), 2) if h.any() else None, touches=r, flat=F[:4], ok=not why, why=why, **({"curved": curved[x]} if x in curved else {})))
        print(f"{'PASS' if not why else 'FAIL'}  {j:26s} {S:6.0f} mm2, gap {R[-1]['gap']} mm" + (f", {100 * r:3.0f} % of the pushed face" if r is not None else "") + f", flat on flat {F[:4]}" + ("   <- " + "; ".join(why) if why else "") + (f"   [curved: {curved[x]}]" if x in curved else ""), flush=True)
    return R
def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("parts", nargs="*"); a.add_argument("--joint", action="append", default=[]); a.add_argument("--curved", action="append", default=[]); a.add_argument("--file", action="append", default=[]); a.add_argument("--none"); a.add_argument("--min", type=float, default=60.); a.add_argument("--gap", type=float, default=.45); a.add_argument("--share", type=float, default=.5); a.add_argument("--flat", type=float, default=40.); a = a.parse_args(); R = []
    if a.none: assert len(a.none) > 12 and a.file, "say why nothing is glued, and for which --file"
    else:
        assert a.joint, "--joint a>b"; M = {}
        for s in a.parts: n, f = s.split("=", 1); z = np.load(f); M[n] = pts(z["v"].astype(float), z["f"].astype(np.int64))
        R = judge(M, a.joint, dict(c.split("=", 1) for c in a.curved), a.min, a.gap, a.share, a.flat)
    ok = all(r["ok"] for r in R)
    for f in a.file: side(f).write_text(json.dumps(dict(sha=sha(f), at=time.strftime("%Y-%m-%d %H:%M"), none=a.none, ok=ok, joints=R), indent=1), encoding="utf8"); print("report", side(f))
    print("GLUE FACES", "PASS" if ok else "FAIL"); return not ok
if __name__ == "__main__": sys.exit(main())
