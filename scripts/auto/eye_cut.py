"""eye_cut.py IN.npz DIR design.json OUT.npz --pal JOB.yaml : designed eyes, cut INTO the triangles so every edge is smooth (2026-12-22).
DIR = a scripts/qa/spot_fix.py sheet of the eyes (points.npz + views.json); design.json is read off its rulers, in panel pixels:
  {"eyeR": {"upper": [[x,y],...], "lower": [[x,y],...],      both from the LEFT corner to the RIGHT corner, along the lid edges of the CLAY
            "iris": [cx, cy, r],  "lash": [left, middle, right] mm wide,  "dot": [cx, cy, r] or null (Pixar catch-light), "clear": 0.45,
            "keep_lash": true}}                      keeps black that already lies on a smooth sculpted lash ridge above the upper lid edge
White fills the almond, the black iris is a true circle clipped by both lids, the lash is one band along the upper lid edge that thins to its ends.  What else is painted white,
black or brown within `clear` mm of the design becomes skin.  Faces of the eye are marked `protect`.  Prints the numbers the face rules ask for (docs/FACE_LESSONS.md)."""
import argparse, json, sys
from pathlib import Path
import cv2
import numpy as np
from scipy import ndimage as ndi
from scipy.interpolate import splev, splprep
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts"), str(ROOT / "scripts" / "qa")]
import npz_store  # noqa: F401,E402
import face_trace as FT  # noqa: E402
import review_crops as RC  # noqa: E402
from spot_fix import PX, ray  # noqa: E402
UP = 4                                                       # design grid: 4 x the picture


def curve(p, n=600, s=1.2):
    p = np.array(p, float); t, _ = splprep(p.T, s=s * len(p), k=min(3, len(p) - 1)); c = np.stack(splev(np.linspace(0, 1, n), t), 1); c[0], c[-1] = p[0], p[-1]; return c


def sdf(m, ppm, blur=.02): return ndi.gaussian_filter((ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)) / ppm, blur * ppm)


def look(img, x, y): return ndi.map_coordinates(img, [y, x], order=1, mode="nearest")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("inp"); ap.add_argument("dir"); ap.add_argument("design"); ap.add_argument("out"); ap.add_argument("--pal", required=True); a = ap.parse_args()
    z = dict(np.load(a.inp)); names, _ = RC.hexes(a.pal); I = names.index; V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int16); K = np.load(Path(a.dir) / "points.npz"); M = json.loads((Path(a.dir) / "views.json").read_text())
    prot = z["protect"].astype(bool) if "protect" in z else np.zeros(len(F), bool); G = PX * UP; W0 = {}
    for n, d in json.loads(Path(a.design).read_text()).items():
        m = M[n]; ppm = PX * UP / (2 * m["half"]); dv, r, u = ray(m["yaw"], m["elev"]); u = u if u[2] >= 0 else -u; at = np.array(m["at"]); dep = cv2.resize(((K[n + "_p"] - at) @ dv).astype(np.float32), (G, G), interpolation=cv2.INTER_LINEAR)
        up, lo = curve(np.array(d["upper"]) * UP), curve(np.array(d["lower"]) * UP); op = np.zeros((G, G), np.uint8); cv2.fillPoly(op, [np.round(np.vstack([up, lo[::-1]]) * 16).astype(np.int32)], 1, shift=4); op = op.astype(bool)
        idx = np.zeros((G, G), np.int32); line = np.ones((G, G), bool); q = np.round(up).astype(int).clip(0, G - 1); line[q[:, 1], q[:, 0]] = False; idx[q[:, 1], q[:, 0]] = np.arange(len(up)); dist, near = ndi.distance_transform_edt(line, return_indices=True); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(up, axis=0), axis=1))]; s /= s[-1]
        w = np.interp(s, [0, .06, .28, .72, .94, 1], [.05, max(.6 * d["lash"][0], .05), d["lash"][1], d["lash"][1], max(.6 * d["lash"][2], .05), .05]); w = np.interp(s, [0, .28, .72, 1], [d["lash"][0], d["lash"][1], d["lash"][1], d["lash"][2]]) * .5 + w * .5; wide = w[idx[near[0], near[1]]]
        yy, xx = np.mgrid[0:G, 0:G]; low = np.interp(np.arange(G), *(lambda c: (c[np.argsort(c[:, 0]), 0], np.sort(c[:, 0]) * 0 + c[np.argsort(c[:, 0]), 1]))(up)); la = (dist / ppm < wide) & ~op & (yy < low[None] + .04 * ppm); ix, iy, ir = [v * UP for v in d["iris"]]; iris = np.hypot(xx - ix, yy - iy) <= ir
        dot = np.hypot(xx - d["dot"][0] * UP, yy - d["dot"][1] * UP) <= d["dot"][2] * UP if d.get("dot") else np.zeros((G, G), bool); zone = ndi.distance_transform_edt(~(op | la)) / ppm < d.get("clear", .45)

        def pix(P): rel = P - at; return (rel @ r / m["half"] + 1) / 2 * G - .5, (1 - rel @ u / m["half"]) / 2 * G - .5, rel @ dv
        fields = [sdf(op | la, ppm), sdf(op, ppm), (np.hypot(xx - ix, yy - iy) - ir) / ppm] + ([(np.hypot(xx - d["dot"][0] * UP, yy - d["dot"][1] * UP) - d["dot"][2] * UP) / ppm] if d.get("dot") else [])
        for f in fields:
            x, y, t = pix(V); ok = (x > 1) & (x < G - 2) & (y > 1) & (y < G - 2); s_ = np.full(len(V), np.nan); k = np.flatnonzero(ok); k = k[(np.abs(t[k] - look(dep, x[k], y[k])) < .08) & (look(zone.astype(np.float32), x[k], y[k]) > .5)]; s_[k] = look(f, x[k], y[k])
            V, F, (L, prot), _ = FT.cut_split(V, F, s_, [L, prot])
        c = V[F].mean(1); x, y, t = pix(c); k = np.flatnonzero((x > 1) & (x < G - 2) & (y > 1) & (y < G - 2)); k = k[np.abs(t[k] - look(dep, x[k], y[k])) < .1]; X, Y = np.round(x[k]).astype(int), np.round(y[k]).astype(int); o, l_, i_, d_, zn = op[Y, X], la[Y, X], iris[Y, X], dot[Y, X], zone[Y, X]
        new = L[k].copy(); eye = [I(e) for e in ("white", "black", "brown") if e in names]; own = (new == I("black")) & (Y < low[X]) if d.get("keep_lash") else np.zeros(len(new), bool); new[zn & ~o & ~l_ & ~own & np.isin(new, eye)] = I("skin"); new[o] = I("white"); new[o & i_] = I("black"); new[o & d_] = I("white"); new[l_] = I("black"); L[k] = new; prot[k[zn]] = True
        wmm = np.ptp(np.r_[up[:, 0], lo[:, 0]]) / ppm; col = op[:, int(ix)]; h = col.sum() / ppm; hid = (up[np.abs(up[:, 0] - ix).argmin(), 1] - (iy - ir)) / (2 * ir); row = np.flatnonzero(op[int(iy)]); W0[n] = wmm
        dt = f" | dot {2 * d['dot'][2] * UP / ppm:.2f} mm = {d['dot'][2] * UP / ir:.2f} of the iris (semi-realistic 0.30-0.35, owner 2 Jan 2027)" if d.get("dot") else ""
        print(f"{n}: almond {wmm:.2f} x {h:.2f} mm | iris {2 * ir / ppm:.2f} mm = {2 * ir / ppm / wmm:.2f} of the width, {hid:.0%} under the upper lid | white left {(ix - ir - row[0]) / ppm:.2f}, right {(row[-1] - ix - ir) / ppm:.2f} mm | lash {np.interp(.5, s, w):.2f} mm{dt} | faces {len(F)}")
    z.update(v=V.astype(np.float32), f=F.astype(np.int32), l=L, protect=prot); z.pop("rgb", None); np.savez(a.out, **z)


if __name__ == "__main__": main()
