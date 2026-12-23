"""iris_rim.py IN.npz DIR NEW.json OUT.npz : the sculpted rim of the iris follows a changed painted iris (owner 2026-12-23 "Reduce the size of iris slightly in both eyes";
rule "clay follows paint").  Tripo sculpts the iris as a disc about 0.2 mm proud of the white, so a smaller painted circle leaves the old rim standing in the white.
Per eye: eyeball depth = smooth ball + one round step (centre, radius, width, height fitted), then the step moves to the new circle of the eye_cut.py design.
Run it AFTER eye_cut.py, with the same DIR and design.  Only eyeball vertices move, only along the view, faded out 0.2 mm from the lids; faces and colours stay."""
import argparse, json, sys
from pathlib import Path
import cv2, numpy as np
from scipy import ndimage as ndi
from scipy.optimize import least_squares
R_ = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(R_), str(R_ / "scripts"), str(R_ / "scripts" / "qa")]
import npz_store  # noqa
from spot_fix import PX, ray  # noqa
from eye_cut import curve  # noqa


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); [ap.add_argument(k) for k in ("inp", "dir", "design", "out")]; a = ap.parse_args()
    z = dict(np.load(a.inp)); V = z["v"].astype(float); K = np.load(Path(a.dir) / "points.npz"); M = json.loads((Path(a.dir) / "views.json").read_text())
    for n, d in json.loads(Path(a.design).read_text()).items():
        m = M[n]; ppm = PX / (2 * m["half"]); dv, r, u = ray(m["yaw"], m["elev"]); u = u if u[2] >= 0 else -u; at = np.array(m["at"]); dep = ((K[n + "_p"] - at) @ dv).astype(np.float32)
        op = np.zeros((PX, PX), np.uint8); cv2.fillPoly(op, [np.round(np.vstack([curve(d["upper"]), curve(d["lower"])[::-1]]) * 16).astype(np.int32)], 1, shift=4); inn = ndi.distance_transform_edt(op) / ppm
        rel = V - at; x, y, t = (rel @ r / m["half"] + 1) / 2 * PX - .5, (1 - rel @ u / m["half"]) / 2 * PX - .5, rel @ dv; k = np.flatnonzero((x > 1) & (x < PX - 2) & (y > 1) & (y < PX - 2)); s = lambda g: ndi.map_coordinates(g, [y[k], x[k]], order=1)
        k = k[(s(inn) > .02) & (np.abs(t[k] - s(dep)) < .12)]; e = s(inn); ix, iy, ir = d["iris"]; X, Y, T = (x[k] - ix) / ppm, (y[k] - iy) / ppm, t[k]
        q = np.flatnonzero(e > .3); q = q[np.random.default_rng(0).permutation(len(q))[:9000]]; B = np.stack([X**i * Y**j for i in range(4) for j in range(4 - i)], 1); st = lambda p, X, Y: .5 - .5 * np.tanh((np.hypot(X - p[0], Y - p[1]) - p[2]) / p[3])
        def res(p, full=False): A = np.c_[B[q], st(p, X[q], Y[q])]; c = np.linalg.lstsq(A, T[q], rcond=None)[0]; e_ = A @ c - T[q]; return (c, e_) if full else e_
        best = min((least_squares(res, [0, 0, r0 / ppm, .08], bounds=([-.5, -.5, ir / ppm * .85, .03], [.5, .5, ir / ppm * 1.45, .3]), loss="soft_l1", f_scale=.02) for r0 in (ir, ir * 1.12, ir * 1.25)), key=lambda o: o.cost); p = best.x; c, e_ = res(p, True); h = c[-1]; p1 = [0, 0, ir / ppm, p[3]]; rho, rho0 = np.hypot(X, Y), np.hypot(X - p[0], Y - p[1])
        ring = np.clip((rho - (p1[2] - 3 * p[3] - .1)) / .15, 0, 1) * np.clip((p[2] + 3 * p[3] + .25 - rho0) / .2, 0, 1)      # between the new and the old rim the fitted ball itself is used: no ghost line
        w = np.clip((e - .04) / .16, 0, 1); w = w * w * (3 - 2 * w); mv = (np.c_[B, st(p1, X, Y)] @ c - T) * w * ring; V[k] += mv[:, None] * dv
        print(f"{n}: sculpted iris radius {p[2]:.2f} mm, {abs(h):.2f} mm {'proud' if h * (dv @ at) > 0 else 'sunk'}, fit rest {np.median(np.abs(e_)):.3f} mm | moved to {ir / ppm:.2f} mm, max move {np.abs(mv).max():.2f} mm, {(np.abs(mv) > .005).sum()} points")
    z["v"] = V.astype(np.float32); np.savez(a.out, **z)


if __name__ == "__main__": main()
