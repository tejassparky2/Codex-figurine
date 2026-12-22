"""color_r1b stage 5c: the edges the r1b autocheck flagged on the clothes, hair and jewellery, fixed on the MESH before
the cleanup (coordinator r1b item 5; LESSONS Top-15 #1, #5, #8, #11).  Runs after s5b_back, before colour_cleanup.

Every rule is one leak cluster from check_r1b/<who>/leaks.json (WORKING frame, turn undone), looked at next to the
grey sculpt first (check_r1b/<who>_leaks.png, stole*.png, dhoti*.png, g1..g3.png):
  FLIP (a whole colour component, picked by a seed point, takes the object's colour; its edges are the existing
  conforming contours, so nothing gets jagged):
    - his stole, upper: the sculpted woven border (the ribbed band between two ridges, 1.5 mm) was green between two
      thin gold lines -> gold: one broad gold border on the outer edge, as the art (art_stole.png) and as his lower
      stole already is; the thin gold lines were the strands (leaks 6-11, 1.75-3.48 mm2);
    - his stole, lower: green slivers on the stole's side wall between the gold band and the kurta -> gold (the border
      wraps the edge; leaks 17-20, 23);
    - his kurta hem: a green sliver on the hem's edge -> white (hidden edges take their object's colour; leak 26).
  FILL: a texture patch with no sculpt behind it (skin in his back hair; the kurta seen through the gap between the
    mala beads and his thumb).
  SMOOTH2: a two-colour edge smoothed ON THE MESH (couple_gown_sherwani/f1/claude_parts smooth3d / sp_edge: the
    indicator diffused over the vertices with every other colour, the frame and the designs held, then a conforming
    cut on its zero level with f1 cut.split, which snaps near-vertex crossings so no micro edges are made): a strand
    narrower than the diffusion length goes, the edge comes out as a smooth line.  v1 of this stage used the face
    majority smooth_mm: on the stole's long thin triangles it turned the contour-split edges into a sawtooth
    (check_r1b/stole_up1.png) and was dropped.
usage: s5c_edges.py in.npz out.npz [--report json]"""
import sys, json, time
from pathlib import Path
H = Path(__file__).resolve().parent
ROOT = H.parents[2]
sys.path.insert(0, str(H)); sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "projects/couple_gown_sherwani/f1/claude_parts"))
import numpy as np
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
import meshops
import cut as f1cut

SKIN, BLACK, WHITE, GOLD, GREEN, RED = range(6)
# (name, person, label, seed xyz, to, max_mm2)
FLIP = [
    ("groom_stole_woven_band", 0, GREEN, (-28.91, -10.59, 156.67), GOLD, 250.0),
    ("groom_stole_sidewall_a", 0, GREEN, (-29.26, -10.53, 121.78), GOLD, 40.0),
    ("groom_stole_sidewall_b", 0, GREEN, (-27.40, -14.15, 89.11), GOLD, 40.0),
    ("groom_kurta_hem_edge", 0, GREEN, (-17.49, -12.26, 65.06), WHITE, 60.0),
]
# (name, person, box x0 x1 y0 y1 z0 z1, label, max_mm2, to): every component of `label` in the box smaller than max_mm2
SMALLCOMP = [
    # his mala: green patches on some beads, not whole beads (check_r1b/mala.png); BRIEF: "gold is fine unless the
    # sculpt separates them cleanly" -> gold; skin flecks between the beads -> gold
    ("groom_mala_green", 0, (-18, -2, -20, -4, 136, 172), GREEN, 4.0, GOLD),
    ("groom_mala_skin", 0, (-18, -2, -20, -4, 140, 172), SKIN, 1.0, GOLD),
]
# (name, person, centre, r, from labels, to)
FILL = [
    ("groom_back_hair_patch", 0, (-5.1, 15.1, 185.1), 1.6, [SKIN], BLACK),
    ("groom_mala_gap", 0, (-9.9, -4.0, 143.8), 0.6, [WHITE], GOLD),
]
# (name, person, centre, r, label a, label b, iters)
SMOOTH2 = [
    ("groom_temple_hair", 0, (-0.5, 2.2, 188.5), 2.0, BLACK, SKIN, 40),
    ("groom_side_blob", 0, (0.0, 5.1, 137.2), 1.5, GOLD, WHITE, 40),
    ("groom_cuff", 0, (-15.3, -14.1, 127.7), 2.0, WHITE, GOLD, 40),
    ("groom_stole_inner", 0, (-14.7, -8.4, 132.8), 1.8, GREEN, WHITE, 40),
    ("groom_stole_low_edge", 0, (-27.5, -14.5, 95.6), 2.0, GOLD, WHITE, 40),
    ("groom_stole_low_green", 0, (-35.1, -6.8, 102.5), 2.0, GREEN, WHITE, 40),
    ("bride_shoulder", 1, (24.5, -4.5, 154.8), 4.0, RED, GREEN, 40),
    ("bride_pendant", 1, (14.6, -15.7, 143.8), 1.5, GREEN, RED, 40),
    ("bride_waist", 1, (24.5, -14.4, 119.7), 2.5, SKIN, GREEN, 40),
    ("bride_bangles_r", 1, (11.0, -24.3, 116.6), 3.0, GREEN, GOLD, 30),
    ("bride_bangles_l", 1, (29.6, -22.6, 114.0), 3.0, GREEN, GOLD, 30),
]


def smooth2(V, F, arrs, zone, la, lb, keep, iters, lam=0.5):
    """arrs[0] = labels.  Returns V, F, arrs, changed faces (bool over the new faces), faces added."""
    L = arrs[0]
    sub = zone & np.isin(L, [la, lb]) & ~keep
    fi = np.flatnonzero(sub)
    if not len(fi):
        return V, F, arrs, np.zeros(len(F), bool), 0
    _, A = meshops.face_normals_areas(V, F)
    Fs = F[fi]
    vid, inv = np.unique(Fs, return_inverse=True); Fl = inv.reshape(-1, 3); nv = len(vid)
    sgn = np.where(L[fi] == la, 1.0, -1.0) * A[fi]
    num = np.zeros(nv); den = np.zeros(nv)
    for k in range(3):
        np.add.at(num, Fl[:, k], sgn); np.add.at(den, Fl[:, k], A[fi])
    f0 = num / np.maximum(den, 1e-12)
    outside = np.zeros(len(V), bool); outside[F[~sub].ravel()] = True
    held = outside[vid]
    e = np.concatenate([Fl[:, [0, 1]], Fl[:, [1, 2]], Fl[:, [2, 0]]])
    Adj = sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(nv, nv)).tocsr()
    Adj = ((Adj + Adj.T) > 0).astype(np.float64)
    deg = np.asarray(Adj.sum(1)).ravel()
    f = f0.copy()
    for _ in range(iters):
        g = (Adj @ f) / np.maximum(deg, 1)
        f = np.where(held, f0, (1 - lam) * f + lam * g)
    s = np.full(len(V), np.nan); s[vid] = f
    nf0 = len(F); L0 = L.copy()
    V2, F2, out, _ = f1cut.split(V, F, s, list(arrs) + [sub, L0])
    arrs2, sub2, Lold = out[:-2], out[-2], out[-1]
    s2 = np.full(len(V2), np.nan); s2[:len(V)] = s; s2[len(V):] = 0.0
    sv = s2[F2]; m = sub2 & np.isfinite(sv).all(1)
    newl = np.where(np.nanmean(np.where(np.isfinite(sv), sv, 0), 1) > 0, la, lb)
    L2 = arrs2[0].copy(); L2[m] = newl[m]; arrs2[0] = L2
    return V2, F2, arrs2, L2 != Lold, len(F2) - nf0


def comp_of(F, sel, seed_face):
    fa, fb, _ = meshops.face_adjacency(F, int(F.max()) + 1)
    m = sel[fa] & sel[fb]
    n = len(F)
    g = sp.coo_matrix((np.ones(m.sum()), (fa[m], fb[m])), shape=(n, n))
    _, lb = connected_components(g, directed=False)
    return sel & (lb == lb[seed_face])


def main(src, dst, rep_path=None):
    t0 = time.time()
    z = dict(np.load(src))
    V = z["v"].astype(float); F = z["f"].astype(np.int64)
    nf = len(F)
    keys = ["l", "person", "protect"] + [k for k in z if k not in ("v", "f", "l", "person", "protect")
                                         and np.asarray(z[k]).shape[:1] == (nf,)]
    # his glasses frame: the s4b mask is per glasses_f face; s5 cuts re-index, so carry it by texture parent + black
    gf = np.load(H / "work/glasses_f.npz"); gm = np.load(H / "work/glasses_f_glasses.npy")
    frame = np.isin(z["parent"], np.unique(gf["parent"][gm])) & (z["l"] == BLACK) & (z["person"] == 0)
    arrs = [np.asarray(z[k]).copy() for k in keys] + [frame]
    arrs[0] = arrs[0].astype(np.int64)
    info = {"frame_faces_locked": int(frame.sum()), "rules": {}}
    _, area = meshops.face_normals_areas(V, F)
    c = V[F].mean(1)
    L, P, prot, fr = arrs[0], arrs[1].astype(int), arrs[2].astype(bool), arrs[-1]
    keep = prot | fr
    for name, p, lab, seed, to, amax in FLIP:
        sel = (P == p) & (L == lab) & ~keep
        cand = np.flatnonzero(sel)
        j = cand[np.argmin(np.linalg.norm(c[cand] - np.asarray(seed), axis=1))]
        dj = float(np.linalg.norm(c[j] - np.asarray(seed)))
        comp = comp_of(F, sel, j)
        a = float(area[comp].sum())
        ok = dj < 0.5 and a <= amax
        if ok:
            L[comp] = to
        info["rules"][name] = {"seed_dist_mm": round(dj, 3), "area_mm2": round(a, 2), "applied": bool(ok)}
        print(f"flip {name}: {info['rules'][name]}")
    for name, p, box, lab, amax, to in SMALLCOMP:
        x0, x1, y0, y1, z0, z1 = box
        inb = (c[:, 0] >= x0) & (c[:, 0] <= x1) & (c[:, 1] >= y0) & (c[:, 1] <= y1) & (c[:, 2] >= z0) & (c[:, 2] <= z1)
        sel = (P == p) & (L == lab)                      # components over the whole person, counted in the box
        fa, fb, _ = meshops.face_adjacency(F, int(F.max()) + 1)
        mm = sel[fa] & sel[fb]
        g = sp.coo_matrix((np.ones(mm.sum()), (fa[mm], fb[mm])), shape=(len(F), len(F)))
        _, lb = connected_components(g, directed=False)
        tot = np.bincount(lb[sel], area[sel], lb.max() + 1)
        inside = np.zeros(lb.max() + 1, bool); inside[lb[sel & inb]] = True
        outside = np.zeros(lb.max() + 1, bool); outside[lb[sel & ~inb]] = True
        pick = inside & ~outside & (tot < amax)        # wholly inside the box and small
        m = sel & pick[lb] & ~keep
        L[m] = to
        info["rules"][name] = {"components": int(pick.sum()), "changed_mm2": round(float(area[m].sum()), 3)}
        print(f"smallcomp {name}: {info['rules'][name]}")
    for name, p, cen, r, frm, to in FILL:
        m = (np.linalg.norm(c - np.asarray(cen), axis=1) < r) & (P == p) & np.isin(L, frm) & ~keep
        L[m] = to
        info["rules"][name] = {"filled_mm2": round(float(area[m].sum()), 3)}
        print(f"fill {name}: {area[m].sum():.3f} mm2")
    arrs[0] = L
    for name, p, cen, r, la, lb, iters in SMOOTH2:
        c = V[F].mean(1)
        zone = (np.linalg.norm(c - np.asarray(cen), axis=1) < r) & (arrs[1] == p)
        keep = arrs[2].astype(bool) | arrs[-1]
        L0 = arrs[0].copy()
        V, F, arrs, ch, added = smooth2(V, F, arrs, zone, la, lb, keep, iters)
        _, area = meshops.face_normals_areas(V, F)
        info["rules"][name] = {"changed_mm2": round(float(area[ch].sum()), 3), "faces_added": int(added)}
        print(f"smooth2 {name}: {info['rules'][name]}")
    for k, arr in zip(keys, arrs):
        z[k] = arr.astype(np.asarray(z[k]).dtype)
    z["v"] = V.astype(np.float32); z["f"] = F.astype(np.int32)
    np.savez(dst, **z)
    info["faces"] = [nf, len(F)]
    info["seconds"] = round(time.time() - t0, 1)
    if rep_path:
        json.dump(info, open(rep_path, "w"), indent=1)
    print(f"wrote {dst}: {nf:,} -> {len(F):,} faces in {info['seconds']} s")


if __name__ == "__main__":
    a = sys.argv[1:]
    rp = None
    if "--report" in a:
        i = a.index("--report"); rp = a[i + 1]; del a[i:i + 2]
    main(a[0], a[1], rp)
