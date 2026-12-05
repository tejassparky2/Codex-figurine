"""r8 eye check: the designed iris and catchlight of all four eyes are unchanged (owner rule: never move them).
For each eye: an eyeball sphere is fitted to the BEFORE white; iris = black faces ON the ball (|d - r| < 0.2 mm, the
raised lash is off it), catchlights = white pieces that touch no skin.  The AFTER label at each such face's centroid
(nearest AFTER face) must be the same.  Prints the changed area per class and the sclera white area change.
usage: eyecheck.py BEFORE_DIR AFTER_DIR      (run from color_r8; exit 1 if an iris / catchlight face changed)"""
import sys
import numpy as np
from scipy.spatial import cKDTree
import r6
import g8_spots as S

EYES = {"bride": {"R": (-12.6, -16.5, 93.3), "L": (0.2, -11.0, 91.8)},
        "groom": {"R": (20.9, -12.6, 103.4), "L": (30.5, -16.0, 103.5)}}
SKIN, BLACK, WHITE = r6.SKIN, r6.BLACK, r6.WHITE


def crop(d, c, r):
    cen = d["v"][d["f"]].mean(1)
    m = np.linalg.norm(cen - np.asarray(c, float), axis=1) < r
    return d["f"][m], cen[m], d["l"][m], m


def main(bd, ad):
    bad = 0
    for p, eyes in EYES.items():
        b = r6.load(f"{bd}/{p}.npz"); a = r6.load(f"{ad}/{p}.npz")
        for nm, c in eyes.items():
            fb, cb, lb, mb = crop(b, c, 6.0)
            fa, ca, la, _ = crop(a, c, 6.5)
            Vb = b["v"]; _, arb = r6.normals(Vb, fb)
            cc, rr, res = S.eyeball(Vb, fb, lb, c, r=4.5)
            dist = np.abs(np.linalg.norm(cb - cc, axis=1) - rr)
            iris = (lb == BLACK) & (dist < 0.2) & (np.linalg.norm(cb - np.asarray(c), axis=1) < 4.5)
            wm = (lb == WHITE)
            comp, k = r6.components(fb, wm)
            fa_, fb_ = r6.adjacency(fb)
            touch = np.zeros(max(k, 1), bool)
            for x, y in ((fa_, fb_), (fb_, fa_)):
                m = wm[x] & (lb[y] == SKIN)
                touch[comp[x[m]]] = True
            catch = wm & (comp >= 0) & ~touch[np.maximum(comp, 0)]
            _, j = cKDTree(ca).query(cb)
            after = la[j]
            ch_i = float(arb[iris & (after != BLACK)].sum()); ch_c = float(arb[catch & (after != WHITE)].sum())
            Va = a["v"]; _, ara = r6.normals(Va, fa)
            in6 = np.linalg.norm(ca - np.asarray(c, float), axis=1) < 6.0
            sw_b = float(arb[wm].sum()); sw_a = float(ara[(la == WHITE) & in6].sum())
            print(f"{p} {nm}: ball r {rr:.2f} res {res:.3f} | iris {arb[iris].sum():.2f} mm2, changed {ch_i:.4f} | "
                  f"catchlight {arb[catch].sum():.3f} mm2 ({int(catch.sum())} faces), changed {ch_c:.4f} | "
                  f"white in 6 mm {sw_b:.2f} -> {sw_a:.2f} mm2")
            if ch_i > 0.005 or ch_c > 0.001:
                bad += 1
    print("EYECHECK", "PASS" if not bad else f"FAIL ({bad} eyes)")
    return bad


if __name__ == "__main__":
    sys.exit(1 if main(sys.argv[1], sys.argv[2]) else 0)
