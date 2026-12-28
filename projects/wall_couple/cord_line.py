"""cord_line.py : the best straight way for the cord through each fist and forearm: the line (x, y at z 132 + two slopes) that keeps the most plastic round the hole.  -> cord.json"""
import json, numpy as np, trimesh, itertools; from matplotlib.path import Path
d = np.load('projects/wall_couple/color_r1/work/final.npz'); v, f = d['v'].astype(float), d['f']; S = trimesh.Trimesh(v, f, process=False); out = {}
for name, sx, top in (('his', -1, 157.), ('her', 1, 149.)):
    Z = np.arange(112, top + .1, 1.5); secs = []
    for z in Z:
        s = S.section([0, 0, 1], [0, 0, z]); E = [np.asarray(q)[:, :2] for q in s.discrete]; E = [q for q in E if (sx * q[:, 0]).max() > 52]; secs.append(E)
    def wall(P, E):        # signed distance: + inside
        ins = np.zeros(len(P), bool); dm = np.full(len(P), 1e9)
        for q in E:
            ins ^= Path(q).contains_points(P); a, b = q[:-1], q[1:]; e = b - a; L = np.maximum((e ** 2).sum(1), 1e-12)
            for i in range(0, len(P), 4000): p = P[i:i + 4000, None]; t = np.clip(((p - a) * e).sum(2) / L, 0, 1); dm[i:i + 4000] = np.minimum(dm[i:i + 4000], np.linalg.norm(p - a - t[..., None] * e, axis=2).min(1))
        return np.where(ins, dm, -dm)
    gx, gy = np.arange(sx * 66.5 - 7, sx * 66.5 + 7.01, .5), np.arange(-16, 6.01, .5); XX, YY = np.meshgrid(gx, gy, indexing='ij'); G = np.c_[XX.ravel(), YY.ravel()]; W = np.array([wall(G, E).reshape(XX.shape) for E in secs]); from scipy.interpolate import RegularGridInterpolator as RI
    I = RI((Z, gx, gy), W, bounds_error=False, fill_value=-9); best = []
    for x, y in itertools.product(np.arange(sx * 66.5 - 3, sx * 66.5 + 4.1, .5), np.arange(-11, 0.1, .5)):
        for mx, my in itertools.product(np.arange(-.09, .091, .03), np.arange(-.12, .121, .03)):
            q = I(np.c_[Z, x + mx * (Z - 132), y + my * (Z - 132)]); ins = q > 0; k = np.flatnonzero(ins)
            if len(k) < 15: continue
            a, b = k[0], k[-1]; core = q[(Z >= Z[a] + 5) & (Z <= Z[b] - 4)]
            if core.min() > 0: best.append((core.min(), Z[a], Z[b], x, y, mx, my))
    best.sort(key=lambda r: 3 * abs(r[5]) + 1 * abs(r[6]) + .03 * abs(r[1] - 112) - r[0]); print(name, 'widths at each height', [round(float(w.max()), 1) for w in W][::3])
    for b in best[:4]: print('  least wall round the middle line %.2f mm, inside z %.0f-%.0f, x %.1f y %.1f, slopes %.2f %.2f' % b)
    lo = [b for b in best if abs(b[5]) < .01 and abs(b[6]) < .01][:1]; print('  straight up:', lo); out[name] = [float(t) for t in best[0]]
json.dump(out, open('projects/wall_couple/cord.json', 'w'))
