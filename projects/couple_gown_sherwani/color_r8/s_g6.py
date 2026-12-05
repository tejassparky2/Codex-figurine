"""G6: jacket buttons and the pocket square, gold exactly on their sculpted domes (r5u paint discs were shifted off
the buttons: a purple half-moon on each button, gold on the jacket beside it).
Each gold piece is a seed; its dome is traced on a height map in the jacket's local frame (relief.trace) and cut in.
usage: s_g6.py in_dir out_dir"""
import sys, json
from pathlib import Path
import numpy as np
import r6, hmap, relief

# (name, centre of the r5u gold piece, half view mm, ppm, trace options, paint options)
BTN = {"m_out": 0.05}
OBJS = [("button1", (25.28, -7.45, 80.18), 2.0, 110, {}, BTN),
        ("button2", (23.87, -7.86, 75.06), 2.0, 110, {}, BTN),
        ("button3", (23.31, -8.04, 69.66), 2.0, 110, {}, BTN),
        ("button4", (23.06, -8.29, 64.61), 2.0, 110, {}, BTN),
        ("button5", (22.80, -8.40, 59.57), 2.0, 110, {}, BTN),
        ("button6", (22.84, -8.86, 55.10), 2.0, 110, {}, BTN),
        # the pocket square: its foot is the welt's top edge (raised too), so the outline itself decides there:
        # strictly inside B (m_out < 0), relief only in a thin band
        ("pocket_square", (28.95, -11.41, 76.84), 3.5, 70, {"frac": 0.2, "convex": True, "ws_band": 1.6},
         {"m_out": -0.02, "m_in": 0.12, "t0": 0.05})]


def run(d, log=print, dbgdir=None, names=None):
    rep = {}
    for nm, c, half, ppm, opt, popt in OBJS:
        if names and nm not in names: continue
        V, F, L = d["v"], d["f"], d["l"]; cen = V[F].mean(1)
        near = r6.ball(V, F, c, 1.2 * half, cen)
        seedf = near & (L == r6.GOLD)
        comp, n = r6.components(F, seedf)
        idx = np.flatnonzero(seedf); _, ar = r6.normals(V, F)
        big = np.argmax(np.bincount(comp[idx], ar[idx], n)); seedf = np.zeros(len(F), bool); seedf[idx[comp[idx] == big]] = True
        nrm = relief.frame_normal(V, F, near & ~seedf | seedf)
        sel = r6.ball(V, F, c, 2.5 * half, cen)
        pr = hmap.Proj(V, F, c, nrm, [0, 0, 1], half, ppm, sel)
        ok = pr.ids >= 0; fid = np.maximum(pr.ids, 0)
        seed = ok & seedf[fid]
        excl = ok & ~np.isin(L[fid], [r6.GOLD, r6.PURPLE])
        B, rel, peak = relief.trace(pr.H, seed, excl, ppm, **opt)
        if dbgdir:
            relief.debug(f"{dbgdir}/g6_{nm}.jpg", pr, B, rel, seed, peak)
        may = sel & np.isin(L, [r6.GOLD, r6.PURPLE]) & ~d["protect"] & ~d["cap"]
        d, added = relief.paint_h(d, pr, B, pr.H - rel, r6.GOLD, r6.PURPLE, may, ppm, out_faces=seedf, log=log, **popt)
        overlap = float((B & seed).sum()) / max(seed.sum(), 1)
        rep[nm] = dict(peak_mm=round(peak, 3), area_mm2=round(float(B.sum()) / ppm ** 2, 2),
                       old_gold_mm2=round(float(seed.sum()) / ppm ** 2, 2), old_gold_on_dome=round(overlap, 2), faces_added=added)
        log(f"  {nm}: {rep[nm]}")
    return d, rep


if __name__ == "__main__":
    ind, outd = Path(sys.argv[1]), Path(sys.argv[2]); outd.mkdir(parents=True, exist_ok=True)
    names = sys.argv[3].split(",") if len(sys.argv) > 3 else None
    dg = r6.load(ind / "groom.npz")
    dg, rep = run(dg, dbgdir=str(r6.H / "work"), names=names)
    print("edges groom", r6.edge_stats(dg["f"]))
    r6.save(outd / "groom.npz", dg)
    import shutil; shutil.copy(ind / "bride.npz", outd / "bride.npz")
    json.dump(rep, open(outd / "g6.json", "w"), indent=1)
