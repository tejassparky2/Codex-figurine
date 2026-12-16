"""auto_colour.py: ONE command from a textured mesh / part npz + JOB.yaml palette to per-face filament labels whose
edges sit in the clay creases.  Replaces the per-job copies of the same graph cut (couple_green_saree color_r1 /
color_v8 s1_label.py, seated_sweatshirt_mala color_r1/s1_label.py, saint_serpent_throne s3_label.py: registry A,
"edit prototypes/rules").  The numbers that differ per job live in a small rules JSON, never in code.

Steps
  1 texture per face: the input's own rgb (intake mesh.npz: per vertex; raw.npz: per face), or --tex (a part with
    `fid` -> exact face map, else nearest point after rigid ICP: parts move after the sole cut / turn).
  2 prototypes per label: the palette hex (JOB.yaml spools) + texture centres learnt by palette-seeded k-means on
    THIS texture (Tripo's skin is not the filament's skin); or the rules file's "protos" (hex lists) when given.
  3 alpha-expansion graph cut: unary = face area x Lab distance (L weighted --luma) to the nearest prototype of the
    label; pairwise = --lam x edge length x crease weight (concave exp(-(ang/25)^2), convex exp(-(ang/60)^2)) so the
    colour edges settle in the sculpt's creases.  Rules: allowed labels, zones where a label may appear (black only
    in the eye box), forbidden boxes.
  4 specks < --speck mm2 merged into the longest-border neighbour; cap (glue) faces take the nearest outer label.
  5 optional: scripts/colour_cleanup.py --config (job cleanup.json), then scripts/qa/wrong_colour.py as the check.

usage:
  python scripts/auto/auto_colour.py IN.npz OUT.npz --job JOB.yaml [--tex mesh.npz|raw.npz] [--tex-xform T.json]
         [--palette SPEC instead of --job] [--rules rules.json] [--lam 5] [--cleanup cleanup.json --person person.npy] [--check OUT_DIR]
IN.npz: v, f (+ rgb, + fid, + cap).  For a Tripo GLB run scripts/intake.py first (mesh.npz in print mm).
OUT.npz: v, f, l (int16, JOB.yaml palette order) + cap / fid / person when present; what fig.py export reads.
rules.json (all optional):
  {"allowed": ["skin", "orange", "white"],
   "zones":   [{"label": "black", "box": [x0, x1, y0, y1, z0, z1]}],      label only inside its zones
   "forbid":  [{"label": "brown", "box": [...]}],                          label never inside
   "protos":  {"skin": ["#9F4323", [55, 12, 34]]},                         replaces the learnt centres (hex or Lab)
   "counts_as": [{"label": "white", "as": "red", "person": 0}],           red texture costs as white (his red sleeve)
   "lam": 5.0, "luma": 0.6}
  zones / forbid / counts_as entries take "box" and/or "person" (index into the input's person array or --person).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "scripts" / "qa")); sys.path.insert(0, str(ROOT))
import colorspace  # noqa: E402
import meshops  # noqa: E402


def hex_lab(h):
    h = h.lstrip("#")
    rgb = np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)]], np.uint8)
    return colorspace.srgb_to_lab(rgb).astype(float)[0]


def job_palette(path):
    from pipeline import job as J
    from pipeline import rules as R
    d = J.load(path)
    names, hexes = [], []
    for name, spool in (d.get("palette") or {}).items():
        sp = spool["spool"] if isinstance(spool, dict) else spool
        names.append(name); hexes.append(R.SHELF.get(sp, "#FF00FF"))
    return names, hexes


def in_box(C, b):
    b = list(map(float, b))
    if len(b) == 4:
        return (C[:, 0] >= b[0]) & (C[:, 0] <= b[1]) & (C[:, 2] >= b[2]) & (C[:, 2] <= b[3])
    return ((C[:, 0] >= b[0]) & (C[:, 0] <= b[1]) & (C[:, 1] >= b[2]) & (C[:, 1] <= b[3]) &
            (C[:, 2] >= b[4]) & (C[:, 2] <= b[5]))


def face_texture(z, V, F, a):
    """per-face sRGB (float) and a bool 'known' mask."""
    n = len(F)
    if a.tex is None:
        if "rgb" not in z.files:
            raise SystemExit("no texture: the input has no rgb and no --tex was given")
        rgb = z["rgb"].astype(np.float64)
        return (rgb[F].mean(1) if len(rgb) == len(V) else rgb), np.ones(n, bool)
    t = np.load(a.tex)
    trgb = t["rgb"].astype(np.float64)
    if "fid" in z.files and len(trgb) == len(t["f"]):
        fid = z["fid"].astype(np.int64)
        ok = fid >= 0
        col = np.zeros((n, 3)); col[ok] = trgb[fid[ok]]
        return col, ok
    import wrong_colour as WC
    Vt = t["v"].astype(np.float64); Ft = t["f"].astype(np.int64)
    C = V[F].mean(1)
    T = np.eye(4)
    if a.tex_xform:
        T = np.asarray(json.loads(Path(a.tex_xform).read_text())["matrix"], float)
    T, res = WC.icp(C, Vt, T, iters=20)
    print("  texture registration", res, flush=True)
    Q = C @ T[:3, :3].T + T[:3, 3]
    if len(trgb) == len(Vt):
        d, j = cKDTree(Vt).query(Q, k=4, workers=-1)
        return trgb[j].mean(1), d[:, 0] <= 0.6
    d, j = cKDTree(Vt[Ft].mean(1)).query(Q, workers=-1)
    return trgb[j], d <= 0.6


def learn_protos(feat, ok, pal_lab, luma, iters=8, min_share=0.002):
    """palette-seeded k-means on this texture: each palette colour keeps its own centre (and the palette Lab)."""
    rng = np.random.default_rng(0)
    idx = np.flatnonzero(ok)
    X = feat[idx[rng.choice(len(idx), min(len(idx), 200000), replace=False)]]
    cen = pal_lab.copy(); cen[:, 0] *= luma
    for _ in range(iters):
        d = ((X[:, None] - cen[None]) ** 2).sum(2); j = d.argmin(1)
        for k in range(len(cen)):
            m = j == k
            if m.sum() > min_share * len(X):
                cen[k] = np.median(X[m], 0)
    share = np.bincount(j, minlength=len(cen)) / len(X)
    return cen, share


def crease_weights(V, nrm, C, fa, fb, ev, lam):
    """pairwise cost per face pair: lam x edge length x crease weight (concave exp(-(ang/25)^2), convex
    exp(-(ang/60)^2)): cheap to cut along the sculpt's creases, dear on smooth surface."""
    EL = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
    ang = np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", nrm[fa], nrm[fb]), -1, 1)))
    convex = np.einsum("ij,ij->i", C[fb] - C[fa], nrm[fa]) < 0
    return lam * EL * np.where(convex, np.exp(-(ang / 60.0) ** 2), np.exp(-(ang / 25.0) ** 2))


def expand(U, w, fa, fb, allowed, allowed_l, passes=4, log=print):
    """alpha-expansion graph cut (PyMaxflow): unary U (n, K), Potts pairwise w per face pair."""
    import maxflow
    n = len(U)
    lab_ = np.where(allowed, U, np.inf).argmin(1)
    energy = lambda lb: U[np.arange(n), lb].sum() + w[lb[fa] != lb[fb]].sum()
    log(f"  start E={energy(lab_):.0f}")
    for it in range(passes):
        changed = 0
        for k in allowed_l:
            li, lj = lab_[fa], lab_[fb]
            A = w * (li != lj); Bc = w * (li != k); Cc = w * (lj != k)
            lin = U[:, k] - U[np.arange(n), lab_]
            np.add.at(lin, fa, Cc - A); np.add.at(lin, fb, -Cc)
            g = maxflow.Graph[float](n, len(fa)); g.add_nodes(n)
            g.add_edges(fa, fb, Bc + Cc - A, np.zeros(len(fa)))
            g.add_grid_tedges(np.arange(n), np.maximum(lin, 0), np.maximum(-lin, 0)); g.maxflow()
            new = np.where(g.get_grid_segments(np.arange(n)), k, lab_)
            new = np.where(allowed[np.arange(n), new], new, lab_)
            changed += int((new != lab_).sum()); lab_ = new
        log(f"  pass {it + 1} E={energy(lab_):.0f} changed {changed}")
        if not changed:
            break
    return lab_


def merge_specks(lab_, area, fa, fb, EL, K, allowed, speck):
    """same-colour pieces < speck mm2 take the label of their longest-border neighbour (5 rounds)."""
    n = len(lab_)
    for _ in range(5):
        same = lab_[fa] == lab_[fb]
        nc, comp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(n, n)), directed=False)
        small = np.bincount(comp, weights=area, minlength=nc)[comp] < speck
        d = ~same; a_, b_ = fa[d], fb[d]
        rows = np.r_[comp[a_], comp[b_]]; nb = np.r_[lab_[b_], lab_[a_]]; ln = np.r_[EL[d], EL[d]]; kk = small[np.r_[a_, b_]]
        M = coo_matrix((ln[kk], (rows[kk], nb[kk])), shape=(nc, K)).toarray()
        new = np.where(small & (M[comp].sum(1) > 0), M.argmax(1)[comp], lab_)
        new = np.where(allowed[np.arange(n), new], new, lab_)
        step = int((new != lab_).sum()); lab_ = new
        if not step:
            break
    return lab_


def baseline_unary(feat, protos, n, K):
    """today's unary: Lab distance (L weighted by luma) to the nearest prototype of each label (per face, no area)."""
    U = np.full((n, K), 1e9)
    for k, pts in protos.items():
        P_ = np.array(pts)
        U[:, k] = np.min(np.linalg.norm(feat[:, None] - P_[None], axis=2), 1)
    return U


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inp"); ap.add_argument("out")
    ap.add_argument("--job", help="JOB.yaml: palette order + spools (or --palette)")
    ap.add_argument("--palette", help='no JOB.yaml: "skin=#8D4931,orange=#F9A800,..." or a JSON {"names","hexes"}')
    ap.add_argument("--tex"); ap.add_argument("--tex-xform")
    ap.add_argument("--rules")
    ap.add_argument("--lam", type=float, default=None); ap.add_argument("--luma", type=float, default=None)
    ap.add_argument("--passes", type=int, default=4); ap.add_argument("--speck", type=float, default=0.3)
    ap.add_argument("--cleanup", help="job cleanup.json for scripts/colour_cleanup.py"); ap.add_argument("--person")
    ap.add_argument("--check", help="OUT_DIR: run scripts/qa/wrong_colour.py on the result")
    ap.add_argument("--ml", nargs="?", const="default", help="learned per-face unary (scripts/ml/colour_model.py; "
                    "default model scripts/ml/models/colour_lgbm.txt, or a path).  Off by default until it wins on hold-out")
    ap.add_argument("--edge-model", help="learned edge price (scripts/ml/edge_model.py model file); off by default")
    ap.add_argument("--edge-mix", default="replace", choices=["replace", "min"], help="replace the crease price, or take the cheaper")
    ap.add_argument("--edge-gamma", type=float, default=2.0, help="price = (1 - P(edge)) ** gamma")
    ap.add_argument("--edge-price", default="dihedral", choices=["dihedral", "clay"], help="dihedral = angle between the two "
                    "triangles (default, unchanged); clay = curvature of smoothed normals at 0.12 mm, the price clay_snap.py "
                    "uses: sees the soft Tripo creases that single triangle angles miss (scripts/auto/partmap.py)")
    ap.add_argument("--lam-rule", type=float, default=None, metavar="W_MIN_MM", help="set lam = W_MIN x median data contrast "
                    "per mm2 / 3.6, so a feature W_MIN mm wide survives the smoothing (replaces --lam)")
    a = ap.parse_args(argv)
    t0 = time.time()
    z = np.load(a.inp)
    V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); n = len(F)
    if a.job:
        names, hexes = job_palette(a.job)
    elif a.palette:
        from qa_az.core import Palette
        pl = Palette.parse(a.palette); names, hexes = list(pl.names), list(pl.hexes)
    else:
        raise SystemExit("give --job JOB.yaml or --palette")
    K = len(names)
    R = json.loads(Path(a.rules).read_text()) if a.rules else {}
    lam = a.lam if a.lam is not None else float(R.get("lam", 5.0))
    luma = a.luma if a.luma is not None else float(R.get("luma", 0.5))
    print(f"{a.inp}: {n} faces; palette {dict(zip(names, hexes))}; lam {lam} luma {luma}", flush=True)
    rgb, ok = face_texture(z, V, F, a)
    lab = colorspace.srgb_to_lab(np.clip(rgb, 0, 255).astype(np.uint8)).astype(np.float64)
    if (~ok).any():                                            # faces without texture: nearest known face
        C0 = V[F].mean(1)
        j = cKDTree(C0[ok]).query(C0[~ok], workers=-1)[1]; lab[~ok] = lab[ok][j]
    feat = lab.copy(); feat[:, 0] *= luma
    pal_lab = np.array([hex_lab(h) for h in hexes])
    allowed_l = [names.index(x) for x in R.get("allowed", names) if x in names]
    cen, share = learn_protos(feat, np.ones(n, bool), pal_lab[allowed_l], luma)
    protos = {k: [cen[i]] for i, k in enumerate(allowed_l)}
    for k in allowed_l:                                        # the palette colour itself is a prototype too
        p = pal_lab[k].copy(); p[0] *= luma; protos[k].append(p)
    for nm, hl in (R.get("protos") or {}).items():             # hand prototypes replace the learnt ones
        if nm in names:
            pp = np.array([hex_lab(h) if isinstance(h, str) else np.asarray(h, float) for h in hl]); pp[:, 0] *= luma
            protos[names.index(nm)] = list(pp)
    print("  learnt texture centres:", {names[k]: [round(float(x), 1) for x in cen[i] / [luma, 1, 1]]
                                        for i, k in enumerate(allowed_l)},
          "shares", {names[k]: round(float(share[i]), 3) for i, k in enumerate(allowed_l)}, flush=True)
    nrm, area = meshops.face_normals_areas(V, F)
    C = V[F].mean(1)
    U = baseline_unary(feat, protos, n, K)
    pers = None
    if a.person:
        pers = np.load(a.person).astype(np.int64)
    elif "person" in z.files:
        pers = z["person"].astype(np.int64)

    def sel(e):                                                # rule entry -> face mask (box and/or person)
        m = in_box(C, e["box"]) if "box" in e else np.ones(n, bool)
        if "person" in e:
            if pers is None:
                raise SystemExit("rules use 'person' but the input has no person array (give --person)")
            m &= pers == int(e["person"])
        return m
    for e in R.get("counts_as", []):
        if e["label"] in names and e["as"] in names:
            m = sel(e); k, j = names.index(e["label"]), names.index(e["as"])
            U[m, k] = np.minimum(U[m, k], U[m, j])
    allowed = np.zeros((n, K), bool); allowed[:, allowed_l] = True
    zl = {}
    for zz in R.get("zones", []):
        if zz["label"] in names:
            zl.setdefault(names.index(zz["label"]), np.zeros(n, bool))
            zl[names.index(zz["label"])] |= sel(zz)
    for k, m in zl.items():
        allowed[~m, k] = False
    for fb_ in R.get("forbid", []):
        if fb_["label"] in names:
            allowed[sel(fb_), names.index(fb_["label"])] = False
    allowed[~allowed.any(1), allowed_l[0]] = True
    U = U * area[:, None]
    sys.path.insert(0, str(ROOT / "scripts"))
    if a.ml:                                                   # learned unary (scripts/ml): P(label | texture, clay)
        from ml import colour_model as CM
        mdl = CM.load(a.ml if a.ml != "default" else None)
        style = R.get("style")
        if not style and a.job:
            from pipeline import job as J
            style = J.load(a.job).get("style", "pixar")
        Pm = CM.predict_proba(mdl, V, F, rgb, hexes, allowed_l, luma=luma, log=lambda m: print(m, flush=True),
                              style=style or "pixar")
        Uml = CM.unary_from_proba(Pm, area, mdl.get("unary_scale", 10.0))
        for e in R.get("counts_as", []):
            if e["label"] in names and e["as"] in names:
                m = sel(e); k, j = names.index(e["label"]), names.index(e["as"])
                Uml[m, k] = np.minimum(Uml[m, k], Uml[m, j])
        U = Uml
        print(f"  ML unary from {mdl['path']} ({time.time() - t0:.0f} s)", flush=True)
    U[~allowed] = 1e9
    fa, fb, ev = meshops.face_adjacency(F, len(V))
    EL = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
    if a.lam_rule or a.edge_price == "clay":
        sys.path.insert(0, str(ROOT / "scripts" / "auto"))
        import partmap as PMAP
    if a.lam_rule:
        lam, dcon = PMAP.lam_rule(U, area, allowed, a.lam_rule)
        print(f"  lambda rule: data contrast {dcon:.2f} per mm2 x {a.lam_rule} mm / 3.6 -> lam {lam:.2f}", flush=True)
    w = crease_weights(V, nrm, C, fa, fb, ev, lam)
    if a.edge_price == "clay":
        ke, _ = PMAP.clay_curvature(V, F, fa, fb, ev, 0.12)
        w = lam * EL * PMAP.edge_price(ke)
        print(f"  clay edge price (smoothed-normal curvature, sigma 0.12 mm; {time.time() - t0:.0f} s)", flush=True)
    if a.edge_model:                                           # learned edge price (scripts/ml/edge_model.py), default OFF
        from ml import edge_model as EM
        pe, geo = EM.predict(a.edge_model, V, F, rgb, hexes, log=lambda m: print(m, flush=True))
        assert np.array_equal(geo[0], fa) and np.array_equal(geo[1], fb)
        price = lam * EL * np.maximum((1.0 - pe) ** a.edge_gamma, 0.02)
        w = np.minimum(w, price) if a.edge_mix == "min" else price
        print(f"  learned edge price from {a.edge_model} ({a.edge_mix}, gamma {a.edge_gamma}; {time.time() - t0:.0f} s)", flush=True)
    lab_ = expand(U, w, fa, fb, allowed, allowed_l, a.passes, log=lambda m: print(f"{m}  ({time.time() - t0:.0f} s)", flush=True))
    lab_ = merge_specks(lab_, area, fa, fb, EL, K, allowed, a.speck)
    if "cap" in z.files and z["cap"].any():                     # glue caps take the nearest outer face's label
        cap = z["cap"].astype(bool)
        j = cKDTree(C[~cap]).query(C[cap], workers=-1)[1]; lab_[cap] = lab_[~cap][j]
    out = {"v": V, "f": z["f"], "l": lab_.astype(np.int16)}
    for k in ("cap", "fid", "person", "parent"):
        if k in z.files:
            out[k] = z[k]
    out["frgb"] = np.clip(rgb, 0, 255).astype(np.uint8)        # texture per face: wrong_colour reads it, no GLB needed
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    np.savez(a.out, **out)
    for k in range(K):
        s = lab_ == k
        if s.any():
            print(f"  {names[k]:<8} {area[s].sum():9.1f} mm2  z {C[s, 2].min():6.1f}..{C[s, 2].max():6.1f}")
    print(f"wrote {a.out}  ({time.time() - t0:.0f} s)", flush=True)
    final = a.out
    py = sys.executable
    if a.cleanup:
        cl = str(Path(a.out).with_name(Path(a.out).stem + "_clean.npz"))
        person = a.person
        if not person:                                         # colour_cleanup needs one: the input's, or one person
            person = str(Path(a.out).with_name(Path(a.out).stem + "_person.npy"))
            np.save(person, z["person"] if "person" in z.files else np.zeros(n, np.int16))
        cmd = [py, str(ROOT / "scripts/colour_cleanup.py"), a.out, cl, "--config", a.cleanup, "--person", person]
        print("  " + " ".join(cmd), flush=True)
        subprocess.run(cmd, check=True)
        final = cl
    if a.check:
        cmd = [py, str(ROOT / "scripts/qa/wrong_colour.py"), final, a.check] + (
            ["--job", a.job] if a.job else ["--palette", a.palette])
        print("  " + " ".join(cmd), flush=True)
        subprocess.run(cmd)
    return 0


if __name__ == "__main__":
    sys.exit(main())
