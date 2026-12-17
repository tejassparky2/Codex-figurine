"""joint_exact.py A.npz B.npz --dir el,az [--play .1] [--far 40] : exact way-in test of a glued pair (boolean, no grid error).
B is moved out of A along the way out (--dir, from joint_path.py / joint_relief.py) in small steps; at every step the real overlap volume is measured, at the true
position and pushed --play mm to the 4 sides (= how much print error the joint forgives).  PASS = no bite thicker than 0.03 mm (2 x volume / surface of each overlap piece; a layer is 0.16 mm)."""
import argparse, sys, time, numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from joint_path import vec
from joint_relief import mk
import manifold3d as m3


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("a"); p.add_argument("b"); p.add_argument("--dir", required=True); p.add_argument("--play", type=float, default=.1); p.add_argument("--far", type=float, default=40); a = p.parse_args(); t = time.time()
    d = vec(*map(float, a.dir.split(","))); d = d / np.linalg.norm(d); u = np.cross(d, [0, 0, 1.]); u /= np.linalg.norm(u); w = np.cross(d, u)
    A, Z = [np.load(q) for q in (a.a, a.b)]; G, B = mk(A["v"], A["f"], 1), mk(Z["v"], Z["f"], 2); lo, hi = Z["v"].min(0) - 3, Z["v"].max(0) + 3; G = G ^ m3.Manifold.cube((hi - lo).tolist()).translate(lo.tolist())
    bad = 0; rows = []
    for s in (0, .1, .25, .5, 1, 1.5, 2, 3, 4, 6, 8, 11, 15, 20, 28, a.far):
        for n, o in (("true", 0 * u), ("+u", u), ("-u", -u), ("+w", w), ("-w", -w)):
            X = G ^ B.translate((d * s + o * a.play).tolist()); th = max([2 * q.volume() / q.surface_area() for q in X.decompose() if q.volume() > .005] or [0]); rows.append((n, s, X.volume(), th)); bad += th > .03
    for n in ("true", "+u", "-u", "+w", "-w"): r = max((x for x in rows if x[0] == n), key=lambda x: x[3]); print("%-5s worst bite %.3f mm thick (%.3f mm3) at %.2f mm out" % (n, r[3], r[2], r[1]))
    print("PASS" if not bad else "FAIL", "play %.2f mm" % a.play, "%.0f s" % (time.time() - t)); sys.exit(bool(bad))


if __name__ == "__main__": main()
