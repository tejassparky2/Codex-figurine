"""G8: gown hem by the groom's right shoe.  r5u painted the left of the groom's shoe toe gold (so the toe seen under
the raised hem reads as the floor-length gown, fixture r5.S7); that paint ran up the shoe as a jagged vertical edge,
and the gown's own surface pokes through the shoe top as a gold tongue (bride part).
Now: (1) groom: every gold face of the shoe is black, except the thin floor strip that the front sees UNDER the hem
(z < ZS, left of the hem's right end); that strip is cut along a straight line hidden just behind the hem corner.
(2) bride: gown faces that lie inside the shoe or within 0.15 mm above its surface (the tongue through the strap)
take the shoe's black.
usage: s_g8.py in_dir out_dir"""
import sys
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
import r6, cut

BOX = (12.0, 26.0, -7.0, 5.0, -0.1, 9.0)          # x0 x1 y0 y1 z0 z1 of the toe / hem overlap
ZS = 0.55                                        # height of the floor strip under the hem (hem lower edge ~0.3)
XS = 17.9                                        # hem's right end seen from the front (front render: 17.95)
SEAM = 0.10                                      # gown black up to this height above the shoe (mm)
TONGUE = (20.0, -1.0, 3.8, 1.4, 0.5)             # centre, radius, extra seam height where the gown pokes through


def inbox(P):
    x0, x1, y0, y1, z0, z1 = BOX
    return (P[:, 0] > x0) & (P[:, 0] < x1) & (P[:, 1] > y0) & (P[:, 1] < y1) & (P[:, 2] > z0) & (P[:, 2] < z1)


def run(dg, db, log=print):
    # ---- groom: gold toe -> black, floor strip cut clean
    V, F, L = dg["v"], dg["f"], dg["l"]
    cen = V[F].mean(1); box = inbox(cen)
    gold = box & (L == r6.GOLD)
    log(f"  groom gold faces in the toe box: {int(gold.sum())}")
    # cut along the strip outline: s < 0 inside the strip (z < ZS and x < XS); only vertices of faces in the box
    vb = np.zeros(len(V), bool); vb[F[box].ravel()] = True
    s = np.full(len(V), np.nan)
    s[vb] = np.maximum(V[vb, 2] - ZS, V[vb, 0] - XS)
    V2, F2, arr, n = cut.split(V, F, s, [L, dg["cap"], dg["src"], dg["protect"], gold, box])
    L2, cap2, src2, prot2, gold2, box2 = arr
    c2 = V2[F2].mean(1)
    strip = box2 & (c2[:, 2] < ZS) & (c2[:, 0] < XS)
    L2 = L2.copy()
    L2[gold2 & ~strip] = r6.BLACK
    # the strip: only faces that already were the gold floor paint stay gold; shoe faces in the strip turn gold
    # where they face the front (the hem gap), so the strip is one clean band
    N2, _ = r6.normals(V2, F2)
    L2[strip & (L2 == r6.BLACK) & (N2[:, 1] < -0.2) & (c2[:, 1] < 0.5)] = r6.GOLD
    log(f"  groom: strip faces {int(strip.sum())}, gold left {int((box2 & (L2 == r6.GOLD)).sum())}, cut {n}")
    dg = dict(dg); dg.update(v=V2, f=F2, l=L2, cap=cap2, src=src2, protect=prot2)
    # ---- bride: where the gown meets the shoe the two meshes intersect in a sawtooth seam, and the gown pokes
    # through the strap as a gold tongue.  The gown is cut along the level set "SEAM mm above the shoe surface"
    # (signed distance to the nearest shoe face, sub-triangle) and is black below it: the seam becomes a smooth
    # curve running SEAM mm above the shoe, and the tongue is black like the shoe it sits on.
    Vg, Fg = V2, F2; cg = c2
    Ng, _ = r6.normals(Vg, Fg)
    bg = inbox(cg) & (cg[:, 2] > 0.8) & (L2 == r6.BLACK) & (Ng[:, 2] > 0.25)     # the shoe's top, not its side wall
    tree = cKDTree(cg[bg]); gi = np.flatnonzero(bg)
    Vb, Fb, Lb = db["v"], db["f"], db["l"]
    cb = Vb[Fb].mean(1); bb = inbox(cb) & (cb[:, 2] > 1.2) & (Lb == r6.GOLD)
    vb = np.zeros(len(Vb), bool); vb[Fb[bb].ravel()] = True; vi = np.flatnonzero(vb)
    dist, j = tree.query(Vb[vi], k=4, distance_upper_bound=1.2)
    s = np.full(len(Vb), np.nan)
    okk = np.isfinite(dist[:, 0])
    jj = gi[np.minimum(j[okk], len(gi) - 1)]
    w = 1.0 / np.maximum(dist[okk], 1e-3); w[~np.isfinite(dist[okk])] = 0
    sdk = ((Vb[vi][okk][:, None, :] - cg[jj]) * Ng[jj]).sum(2)
    # the tongue through the strap stands up to ~0.4 mm off the shoe: the seam height rises there (smooth bump)
    dt = np.linalg.norm(Vb[vi][okk] - np.array(TONGUE[:3]), axis=1)
    bump = TONGUE[4] * np.clip((TONGUE[3] - dt) / 0.5, 0, 1)
    s[vi[okk]] = (w * sdk).sum(1) / w.sum(1) - SEAM - bump
    Vb2, Fb2, arr, n = cut.split(Vb, Fb, s, [Lb, db["cap"], db["src"], db["protect"], bb])
    Lb2, capb, srcb, protb, bb2 = arr
    s2 = np.full(len(Vb2), np.nan); s2[:len(Vb)] = s; s2[len(Vb):] = 0.0
    sv = s2[Fb2]; valid = np.isfinite(sv).all(1) & bb2
    below = valid & (sv.mean(1) < 0)
    Lb2 = Lb2.copy(); Lb2[below] = r6.BLACK
    log(f"  bride: gown faces below the seam line -> black: {int(below.sum())} (cut {n})")
    db = dict(db); db.update(v=Vb2, f=Fb2, l=Lb2, cap=capb, src=srcb, protect=protb)
    return dg, db


if __name__ == "__main__":
    ind, outd = Path(sys.argv[1]), Path(sys.argv[2]); outd.mkdir(parents=True, exist_ok=True)
    dg = r6.load(ind / "groom.npz"); db = r6.load(ind / "bride.npz")
    dg, db = run(dg, db)
    print("edges groom", r6.edge_stats(dg["f"]), "bride", r6.edge_stats(db["f"]))
    r6.save(outd / "groom.npz", dg); r6.save(outd / "bride.npz", db)
