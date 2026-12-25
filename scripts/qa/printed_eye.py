"""printed_eye.py plate_1.gcode MESH.npz OUT.jpg --tilt T --heads "2>28.1>0;1;4>88.0>2;3" --pal "#E6BAA8,#0E0E10,..." --at x,y,z,half,yaw,elev [--at ...] : what the nozzle really makes of a small place (eyes, dots, buttons).
Every tile: painted (the mesh) | printed (every line of the G-code as a bead of its true width and layer height, in its spool's colour, turned back upright and seen from the same side).
--heads as in readback.py: label number per toolhead in file order, "a>Z>b" = changed at print height Z.  Written 2026-12-25: hugging couple, "the pupil looks jagged and not circle": the light dot stood 0.08 mm from the iris edge,
painted perfectly round, and the black between was thinner than one line, so white ran into white and bit a piece out of the pupil.  No check looked at the print lines of an eye."""
import argparse, sys, numpy as np, cv2; from pathlib import Path
R = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(R), str(R / "scripts"), str(R / "scripts/qa")]; import fast3mf, npz_store  # noqa
p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("gcode"); p.add_argument("mesh"); p.add_argument("out"); p.add_argument("--tilt", type=float, default=0); p.add_argument("--heads", required=True); p.add_argument("--pal", required=True); p.add_argument("--at", action="append", required=True); p.add_argument("--ppm", type=float, default=90); p.add_argument("--w", type=float, default=.42); p.add_argument("--lh", type=float, default=.16)
def beads(gcode):
    g = fast3mf.gcode(gcode); bad = ("prime tower", "skirt", "brim", "custom", "wipe", "support"); ok = np.array([not any(b in k.lower() for b in bad) for k in g["kinds"]] + [False, False]); br = g["kind"] == -2
    i = np.arange(len(g["x"])); i[br] = 0; i = np.maximum.accumulate(i); x, y = g["x"][i], g["y"][i]; px, py = np.r_[np.nan, x[:-1]], np.r_[np.nan, y[:-1]]; m = g["moved"] & (g["e"] > 0) & ok[g["kind"]] & np.isfinite(px) & np.isfinite(py); return np.c_[px, py][m], np.c_[x, y][m], g["z"][m], g["tool"][m]
def shade(im, dep, ppm):
    d = cv2.GaussianBlur(np.where(np.isfinite(dep), dep, np.nanmin(np.where(np.isfinite(dep), dep, np.nan)) if np.isfinite(dep).any() else 0).astype(np.float32), (0, 0), 1.2) * ppm; gx, gy = cv2.Sobel(d, cv2.CV_32F, 1, 0) / 8, cv2.Sobel(d, cv2.CV_32F, 0, 1) / 8; n = np.dstack([-gx, gy, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2)[..., None]; l = np.array([-.35, .5, .79]); s = .55 + .5 * np.clip((n * l).sum(2), 0, 1); return np.clip(im * s[..., None], 0, 255)
def main():
    a = p.parse_args(); H = [tuple(int(h[k:k + 2], 16) for k in (5, 3, 1)) for h in a.pal.split(",")]; Z = np.load(a.mesh); V, F, L = Z["v"].astype(float), Z["f"].astype(np.int64), Z["l"].astype(int); t = np.radians(a.tilt); RX = np.array([[1, 0, 0], [0, np.cos(t), -np.sin(t)], [0, np.sin(t), np.cos(t)]]); P = V @ RX.T; z0 = P[:, 2].min()
    A, B, z, T = beads(a.gcode); q = np.r_[A, B]; c = (q.min(0) + q.max(0)) / 2 - (P[:, :2].min(0) + P[:, :2].max(0)) / 2; lab = np.empty(len(z), int)
    for k, h in enumerate(a.heads.split(";")):
        r = h.split(">"); s = T == k; lab[s] = int(r[0])
        for j in range(1, len(r), 2): lab[s & (z > float(r[j]))] = int(r[j + 1])
    rows = []
    for at in a.at:
        x, y, zz, half, yaw, el = [float(v) for v in at.split(",")]; C = np.array([x, y, zz]); u, e = np.radians(yaw), np.radians(el); d = np.array([-np.sin(u) * np.cos(e), -np.cos(u) * np.cos(e), np.sin(e)]); r = np.array([np.cos(u), -np.sin(u), 0]); up = np.cross(d, r) * -1; up = up if up[2] >= 0 else -up; n = int(2 * half * a.ppm); tiles = []
        def splat(X, col, rad):
            w = X - C; i, j, dp = (w @ r + half) * a.ppm, (half - w @ up) * a.ppm, w @ d; k = (i > -rad) & (i < n + rad) & (j > -rad) & (j < n + rad) & (dp > -4); i, j, dp, cc = i[k].astype(int), j[k].astype(int), dp[k], col[k]; dep = np.full((n, n), -np.inf); im = np.full((n, n, 3), 235., float)
            for di in range(-rad, rad + 1):
                for dj in range(-rad, rad + 1):
                    if di * di + dj * dj > rad * rad + 1: continue
                    ii, jj = i + di, j + dj; m = (ii >= 0) & (ii < n) & (jj >= 0) & (jj < n); o = np.argsort(dp[m], kind="stable"); fi = jj[m][o] * n + ii[m][o]; last = np.full(n * n, -1); last[fi] = np.arange(len(fi)); g = np.flatnonzero(last >= 0); s = last[g]; dv = dp[m][o][s]; better = dv > dep.ravel()[g]; dep.ravel()[g[better]] = dv[better]; im.reshape(-1, 3)[g[better]] = cc[m][o][s[better]]
            return shade(im, dep, a.ppm).astype(np.uint8)
        near = (np.abs(V[F].mean(1) - C) < half * 1.9 + 1).all(1); f = F[near]; tri = V[f]; area = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1) / 2; k = np.maximum(1, (area * a.ppm * a.ppm * 1.2).astype(int)); idx = np.repeat(np.arange(len(f)), k); rng = np.random.default_rng(1); b = np.sort(rng.random((len(idx), 2)), 1); X = tri[idx, 0] * b[:, :1] + tri[idx, 1] * (b[:, 1:] - b[:, :1]) + tri[idx, 2] * (1 - b[:, 1:]); tiles.append(splat(X, np.array(H, float)[L[near][idx]], 1))
        Cp = RX @ C; Cp = np.r_[Cp[:2] + c, Cp[2] - z0]; m = (np.minimum(A, B) < Cp[:2] + half * 1.9 + 1).all(1) & (np.maximum(A, B) > Cp[:2] - half * 1.9 - 1).all(1) & (abs(z - Cp[2]) < half * 1.9 + 1); a0, b0, zc, lc = A[m], B[m], z[m], lab[m]; ln = np.linalg.norm(b0 - a0, axis=1); k = np.maximum(2, (ln * a.ppm * .8).astype(int)); idx = np.repeat(np.arange(len(k)), k); tt = (np.arange(len(idx)) - np.repeat(np.cumsum(k) - k, k)) / np.maximum(k[idx] - 1, 1); M = a0[idx] + (b0 - a0)[idx] * tt[:, None]; nv = np.c_[-(b0 - a0)[:, 1], (b0 - a0)[:, 0]] / np.maximum(ln, 1e-9)[:, None]; Q, CC = [], []
        for ang in np.linspace(0, 2 * np.pi, 22, endpoint=False): Q.append(np.c_[M + nv[idx] * (np.sign(np.cos(ang)) * abs(np.cos(ang)) ** .6 * a.w / 2), zc[idx] - a.lh / 2 + np.sign(np.sin(ang)) * abs(np.sin(ang)) ** .6 * a.lh / 2]); CC.append(lc[idx])
        Q = np.vstack(Q); CC = np.concatenate(CC); X = np.c_[Q[:, :2] - c, Q[:, 2] + z0] @ RX; tiles.append(splat(X, np.array(H, float)[CC], 2)); rows.append(np.hstack([tiles[0], np.full((n, 8, 3), 255, np.uint8), tiles[1]])); print(at, "beads", int(m.sum()))
    w = max(q.shape[1] for q in rows); half_ = (len(rows) + 1) // 2; col = lambda R: np.vstack([cv2.copyMakeBorder(q, 0, 10, 0, w - q.shape[1] + 24, cv2.BORDER_CONSTANT, value=(255, 255, 255)) for q in R]); L1, L2 = col(rows[:half_]), col(rows[half_:]) if rows[half_:] else None
    if L2 is not None: h = max(len(L1), len(L2)); L1 = np.hstack([cv2.copyMakeBorder(q, 0, h - len(q), 0, 0, cv2.BORDER_CONSTANT, value=(255, 255, 255)) for q in (L1, L2)])
    cv2.imwrite(a.out, L1, [cv2.IMWRITE_JPEG_QUALITY, 92]); print(a.out, L1.shape)
if __name__ == "__main__": main()
