"""tseg2 3: saint | cobra joint, start = the approved tseg height field; only a band round the visible outline (2.6 mm) is
re-solved with joint_minwall so the glue face leaves the outline square to the surface (no feather edges), then smoothed
inside its ownership bounds.  Boxes run in parallel, two passes (shifted boxes).   out: h3.npy, joint.npz, t3.json"""
from jlib import *
import json, os
from multiprocessing import Pool
G = 0.2; WALL = 1.5; DY = 0.15
def job(a):
    V, F, xs, zs, h, lo, hi, fr, yr, tag = a
    try: hh, r = jm.optimise(V, F, xs, zs, h, lo, hi, fr, wall=WALL, dy=DY, K=25.0, yrange=yr); return tag, hh, r
    except Exception as e: return tag, h, {"error": repr(e)}
if __name__ == "__main__":
    t0 = time.time(); z = np.load("rest.npz"); V = z["v"]; F = z["f"].astype(np.int64); own = z["own"].astype(np.int64); L = z["l"]; c = V[F].mean(1)
    lo0 = np.minimum(np.load("../tseg_saint.npz")["v"].min(0), np.load("../tseg_cobra.npz")["v"].min(0)) - 3; h = np.load("../tseg/tseg_h.npy"); NX, NZ = h.shape; xs = lo0[0] + G * np.arange(NX); zs = lo0[2] + G * np.arange(NZ)
    lo, hi, conf = bounds(c, meshops.face_normals_areas(V, F)[0][:, 1], own == 1, own == 2, xs, zs, gap=0.1); rep = {"conflict_nodes": int(conf.sum()), "start_out_of_bounds": int(((h < lo - .2) | (h > hi + .2)).sum())}; h = np.clip(h, np.where(np.isfinite(lo), lo, -1e9), np.where(np.isfinite(hi), hi, 1e9))
    vs = np.zeros((2, len(V)), bool); vs[0][F[own == 1].ravel()] = True; vs[1][F[own == 2].ravel()] = True; rim = V[vs[0] & vs[1]]; rep["rim_vertices"] = len(rim); np.save("rim.npy", rim)
    ri = np.clip(((rim[:, [0, 2]] - [xs[0], zs[0]]) / G).round().astype(int), 0, [NX - 1, NZ - 1]); rm = np.zeros((NX, NZ), bool); rm[ri[:, 0], ri[:, 1]] = True; band = ndimage.distance_transform_edt(~rm) * G <= 2.6
    sh = lambda q: None; rep["shallow_mm2"] = ["slow (150 s a call): thin walls are measured on the parts instead"]; print(rep, time.time() - t0, flush=True)
    START = int(os.environ.get("START", "0")); h = np.load("h3_raw.npy") if START else h
    for ps, off in list(enumerate((0, 60)))[START:]:
        B = 120; jobs = []
        for i in range(-off, NX, B):
            for k in range(-off, NZ, B):
                i0, i1, k0, k1 = max(i, 1), min(i + B, NX - 1), max(k, 1), min(k + B, NZ - 1)
                if i1 - i0 < 3 or k1 - k0 < 3: continue
                fr = np.zeros((NX, NZ), bool); fr[i0:i1, k0:k1] = band[i0:i1, k0:k1]; m = (ri[:, 0] >= i0) & (ri[:, 0] < i1) & (ri[:, 1] >= k0) & (ri[:, 1] < k1)
                if not m.any(): continue
                ys = np.sort(rim[m, 1]); cut = np.flatnonzero(np.diff(ys) > 8); gr = np.split(ys, cut + 1)        # separate y ranges (hem | back)
                col = (c[:, 0] > xs[i0] - 4) & (c[:, 0] < xs[i1] + 4) & (c[:, 2] > zs[k0] - 4) & (c[:, 2] < zs[k1] + 4); fu = np.unique(F[col]); rem = np.full(len(V), -1); rem[fu] = np.arange(len(fu)); s = (slice(i0 - 1, i1 + 1), slice(k0 - 1, k1 + 1))
                for g in gr: jobs.append((V[fu], rem[F[col]], xs[s[0]], zs[s[1]], h[s], lo[s], hi[s], fr[s], (float(g[0]) - 3.5, float(g[-1]) + 3.5), (s, len(jobs))))
        with Pool(int(os.environ.get("NP", "4"))) as P:
            for (s, j), hh, r in P.imap_unordered(job, jobs):
                d = hh != jobs[j][4]; q = h[s]; q[d] = hh[d]; h[s] = q
                if "error" in r: print(j, r, flush=True)
        rep["shallow_mm2"].append(sh(h)); rep[f"pass{ps}_jobs"] = len(jobs); print("pass", ps, len(jobs), rep["shallow_mm2"], round(time.time() - t0), flush=True); np.save("h3_raw.npy", h)
    l2 = np.where(np.isfinite(lo), lo, -1e9); u2 = np.where(np.isfinite(hi), hi, 1e9)
    for _ in range(4): h = np.clip(ndimage.gaussian_filter(h, 0.8), l2, u2)
    raw = np.load("h3_raw.npy"); d = ndimage.distance_transform_edt(~rm) * G; w = np.clip((d - 0.5) / 1.1, 0, 1); w = w * w * (3 - 2 * w); h = raw * (1 - w) + h * w      # square at the outline, smooth inside
    np.save("h3.npy", h); np.savez("joint.npz", xs=xs, zs=zs, h=h); rep["sec"] = round(time.time() - t0); print(json.dumps(rep)); json.dump(rep, open("t3.json", "w"), indent=1)
