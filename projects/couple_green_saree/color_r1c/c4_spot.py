"""r1c crop-local fixes per OBJECT (couple r6 s_acfix pattern): each spot runs on a ball crop of the part and is spliced
back (crop.on_crop refuses an edit that touches the crop border).  Protected (designed) faces and caps never change,
except by an op that names them ("eyewhite").  Ops (all in the PART frame = the autocheck 'at' frame):
  open      thin parts of colour a (narrower than 2*w mm, a 3D Euclidean opening of the a faces in the ball) take the
            neighbour colour they share the most edges with (a border strand, a green line in a gold crease)
  fill      faces of colour a in the ball -> b (only pieces < max_mm2 when given)
  mode      6-label majority filter (>= 2 of 3 edge neighbours) on labels [a, b] in the ball, `rounds`
  smooth    smooth3d between a and b in the ball (indicator diffusion + conforming cut: a designed smooth edge)
  csmooth   csmooth.smooth_line (sigma) on the a|b chains in the ball (a designed smooth line along the boundary)
  speck     pieces < max_mm2 of `labels` in the ball take their main neighbour
  eyewhite  white pieces < max_mm2 in the ball (protected ones included) take their main neighbour (RULES 4.10: each
            eye white one piece)
usage: c4_spot.py in.npz in_protect.npy spots.json out.npz out_protect.npy [ids,comma]"""
import sys, json, time
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
H = Path(__file__).resolve().parent
ROOT = H.parents[2]
R6 = ROOT / "projects/couple_gown_sherwani/color_r6"; R7 = ROOT / "projects/couple_gown_sherwani/color_r7"
sys.path.insert(0, str(R6)); sys.path.insert(0, str(R7))
import r6, crop, smooth3d, csmooth  # noqa: E402

NL = 6


def area(V, F):
    return r6.normals(V, F)[1]


def merge_to_neighbour(F, L, cand, keep):
    """faces in cand take, per connected same-label piece of cand, the other label they share the most edges with."""
    L = L.copy(); cand = cand & ~keep
    fa, fb = r6.adjacency(F)
    for _ in range(8):
        if not cand.any():
            break
        same = (L[fa] == L[fb]) & cand[fa] & cand[fb]
        g = coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F), len(F)))
        _, comp = connected_components(g, directed=False)
        n = comp.max() + 1
        rows = []
        for x, y in ((fa, fb), (fb, fa)):
            s = cand[x] & (L[x] != L[y]) & ~cand[y]
            rows.append(np.stack([comp[x][s], L[y][s]], 1))
        Rr = np.concatenate(rows)
        if not len(Rr):
            break
        Wm = np.zeros((n, NL)); np.add.at(Wm, (Rr[:, 0], np.clip(Rr[:, 1], 0, NL - 1)), 1)
        ok = Wm.max(1) > 0
        hit = cand & ok[comp]
        if not hit.any():
            break
        L[hit] = Wm.argmax(1)[comp[hit]]
        cand = cand & ~hit
    return L


def op_open(sub, sp, log):
    V, F, L = sub["v"], sub["f"], sub["l"]
    cen = V[F].mean(1)
    reg = r6.ball(V, F, sp["p"], sp["r"], cen)
    a = sp["a"]; w = sp.get("w", 0.25)
    isa = L == a
    others = np.flatnonzero(~isa)
    if not len(others) or not isa.any():
        return sub, {}
    # an other-colour face only counts when it lies on the SAME surface (normals within ~80 deg): across a thin
    # cloth edge or a fold the back side is close in 3D but not a neighbour on the surface
    nrm = r6.normals(V, F)[0]
    qi = np.flatnonzero(isa)
    da_, ja_ = cKDTree(cen[others]).query(cen[qi], k=8, distance_upper_bound=w)
    okn = np.isfinite(da_)
    jj = np.where(okn, ja_, 0)
    if sp.get("normal_check", True):
        okn &= (np.einsum("ij,ikj->ik", nrm[qi], nrm[others[jj]]) > 0.17)
    near_other = np.zeros(len(F), bool); near_other[qi] = okn.any(1)
    core = isa & ~near_other
    if core.any():
        dk, _ = cKDTree(cen[np.flatnonzero(core)]).query(cen, distance_upper_bound=w + 0.03)
        keepa = core | np.isfinite(dk)
    else:
        keepa = core
    lock = sub["cap"] if sp.get("include_protect") else (sub["protect"] | sub["cap"])
    thin = isa & ~keepa & reg & ~lock
    L2 = merge_to_neighbour(F, L, thin, lock)
    if "into" in sp:
        bad = thin & ~np.isin(L2, sp["into"]); L2[bad] = L[bad]
    A = area(V, F); ch = L2 != L
    log(f"    open a={a} w={w}: {int(ch.sum())} faces, {A[ch].sum():.3f} mm2")
    out = dict(sub); out["l"] = L2
    return out, {"faces": int(ch.sum()), "mm2": round(float(A[ch].sum()), 3)}


def op_fill(sub, sp, log):
    V, F, L = sub["v"], sub["f"], sub["l"].copy()
    ball = r6.ball(V, F, sp["p"], sp["r"])
    reg = ball & (L == sp["a"]) & ~sub["protect"] & ~sub["cap"]
    if sp.get("max_mm2"):
        comp, n = r6.label_components(F, L, ball)
        ar = np.bincount(comp[ball], area(V, F)[ball], n)
        reg &= ar[comp] < sp["max_mm2"]
    L[reg] = sp["b"]
    log(f"    fill {sp['a']}->{sp['b']}: {int(reg.sum())} faces")
    out = dict(sub); out["l"] = L
    return out, {"faces": int(reg.sum())}


def op_mode(sub, sp, log):
    V, F, L = sub["v"], sub["f"], sub["l"].copy()
    reg = r6.ball(V, F, sp["p"], sp["r"])
    fa, fb = r6.adjacency(F); ch = 0
    labs = sp.get("labels", [sp["a"], sp["b"]])
    for _ in range(sp.get("rounds", 3)):
        cnt = np.zeros((len(F), NL), np.int16)
        for x, y in ((fa, fb), (fb, fa)):
            np.add.at(cnt, (x, np.clip(L[y], 0, NL - 1)), 1)
        best = cnt.argmax(1); top = cnt[np.arange(len(F)), best]
        m = reg & ~sub["protect"] & ~sub["cap"] & np.isin(L, labs) & np.isin(best, labs) & (top >= 2) & (best != L)
        if not m.any():
            break
        L[m] = best[m]; ch += int(m.sum())
    log(f"    mode: {ch} faces")
    out = dict(sub); out["l"] = L
    return out, {"faces": ch}


def op_smooth(sub, sp, log):
    reg = r6.ball(sub["v"], sub["f"], sp["p"], sp["r"])
    return smooth3d.smooth(sub, reg, sp["a"], sp["b"], iters=sp.get("it", 120), log=log)


def op_csmooth(sub, sp, log):
    """unlock: labels whose DESIGNED (protected) faces in the ball may move with the smoothed edge (a designed brow's
    sawtooth outline); faces made by later geometry (src < 0: the glasses fuse fill) stay locked."""
    may = r6.ball(sub["v"], sub["f"], sp["p"], sp["r"])
    fixed = sub["protect"].copy()
    if sp.get("unlock"):
        fixed &= ~(may & np.isin(sub["l"], sp["unlock"]) & (sub["src"] >= 0))
        fixed |= sub["src"] < 0
    return csmooth.smooth_line(sub, may, sp["a"], sp["b"], sigma=sp.get("sigma", 0.4), band=sp.get("band", 0.45),
                               min_len=sp.get("min_len", 1.0), log=log, name=sp["id"], max_dev=sp.get("max_dev"),
                               artefact=sp.get("artefact", 0.05), fixed=fixed)


def op_speck(sub, sp, log, include_protect=False):
    V, F, L = sub["v"], sub["f"], sub["l"]
    reg = r6.ball(V, F, sp["p"], sp["r"])
    keep = sub["cap"] if include_protect else (sub["protect"] | sub["cap"])
    L2 = r6.clean_specks(V, F, L, reg, sp.get("labels"), sp.get("max_mm2", 0.5), keep=keep, log=log)
    out = dict(sub); out["l"] = L2
    log(f"    speck: {int((L2 != L).sum())} faces")
    return out, {"faces": int((L2 != L).sum())}


OPS = {"open": op_open, "fill": op_fill, "mode": op_mode, "smooth": op_smooth, "csmooth": op_csmooth,
       "speck": op_speck, "eyewhite": lambda s, sp, log: op_speck(s, dict(sp, labels=[2]), log, True),
       "speckp": lambda s, sp, log: op_speck(s, sp, log, True), "grow": None}


def op_grow(sub, sp, log):
    """faces of colour b within w mm (same surface) of colour a take a: widens a thin designed band before csmooth"""
    V, F, L = sub["v"], sub["f"], sub["l"].copy()
    cen = V[F].mean(1); nrm = r6.normals(V, F)[0]
    reg = r6.ball(V, F, sp["p"], sp["r"], cen) & (L == sp["b"]) & ~sub["protect"] & ~sub["cap"]
    ia = np.flatnonzero(L == sp["a"]); qi = np.flatnonzero(reg)
    if not len(ia) or not len(qi):
        return sub, {}
    dd, jj = cKDTree(cen[ia]).query(cen[qi], k=6, distance_upper_bound=sp.get("w", 0.1))
    ok = np.isfinite(dd); j2 = np.where(ok, jj, 0)
    ok &= np.einsum("ij,ikj->ik", nrm[qi], nrm[ia[j2]]) > 0.5
    hit = qi[ok.any(1)]
    L[hit] = sp["a"]
    log(f"    grow {sp['a']} over {sp['b']} by {sp.get('w', 0.1)}: {len(hit)} faces")
    out = dict(sub); out["l"] = L
    return out, {"faces": int(len(hit))}


OPS["grow"] = op_grow


def run(d, spots, log=print):
    rep = {}
    for sp in spots:
        t = time.time()
        box = {}

        def fn(sub, sp=sp):
            out = sub
            for k, o in enumerate(sp["ops"]):
                spo = dict(sp); spo.update(o)
                out, info = OPS[o["op"]](out, spo, log)
                box[f"{k}_{o['op']}"] = info if isinstance(info, dict) else str(info)
            return out
        d, _ = crop.on_crop(d, sp["p"], sp["r"] + sp.get("margin", 2.5), fn, log=log)
        rep[sp["id"]] = dict(box, seconds=round(time.time() - t, 1))
        log(f"  {sp['id']}: done in {rep[sp['id']]['seconds']} s")
    return d, rep


def load(npz, prot):
    z = np.load(npz)
    return {"v": z["v"].astype(np.float64), "f": z["f"].astype(np.int64), "l": z["l"].astype(np.int16),
            "cap": z["cap"].astype(bool), "src": z["src"], "protect": np.load(prot).astype(bool)}


def save(npz, prot, d):
    np.savez(npz, v=d["v"], f=d["f"].astype(np.int32), l=d["l"].astype(np.int16), cap=d["cap"], src=d["src"])
    np.save(prot, d["protect"])


if __name__ == "__main__":
    a = sys.argv
    d = load(a[1], a[2])
    spots = json.load(open(a[3]))["spots"]
    if len(a) > 6:
        ids = set(a[6].split(",")); spots = [s for s in spots if s["id"] in ids]
    n0 = len(d["f"])
    d, rep = run(d, spots)
    save(a[4], a[5], d)
    oe, nm = r6.edge_stats(d["f"])
    rep["_mesh"] = {"faces_in": n0, "faces_out": len(d["f"]), "open_edges": oe, "nonmanifold": nm}
    json.dump(rep, open(str(a[4]) + ".json", "w"), indent=1, default=str)
    print(json.dumps(rep["_mesh"]))
