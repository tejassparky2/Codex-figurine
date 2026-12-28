"""head_on_y.py : the head as it is really printed (outer lines of the G-code, with their width) on the real sign parts: air to the Y at rest, on the way in, and with the Y leaning / a little off."""
import json, sys, numpy as np; sys.path.insert(0, 'scripts'); import fast3mf; from scipy.spatial import cKDTree; import trimesh
g = fast3mf.gcode('projects/wall_head/ready/r2/slice2/plate_1.gcode'); A, B, h = fast3mf.segments(g, lambda k: 'outer wall' in k.lower() or 'overhang' in k.lower())
z = np.load('projects/wall_head/ready/r2/n.npz'); V, F = z['v'].astype(float), z['f']; t = np.radians(-45.); c, s = np.cos(t), np.sin(t); R = np.array([[1, 0, 0], [0, c, -s], [0, s, c]]); W = V @ R.T; zmin = W[:, 2].min(); W[:, 2] -= zmin
off = np.median([B[:, :2].min(0) - W[:, :2].min(0), B[:, :2].max(0) - W[:, :2].max(0)], axis=0); print('offset', off.round(2))
d = B - A; L = np.hypot(*d.T); n = np.maximum(1, (L / .3).astype(int)); i = np.repeat(np.arange(len(n)), n); k = (np.arange(len(i)) - np.repeat(np.cumsum(n) - n, n) + .5) / n[i]; P = A[i] + k[:, None] * d[i]; u = d[i] / np.maximum(L[i], 1e-9)[:, None]; m = np.c_[-u[:, 1], u[:, 0]]
w = .42 / 2; Q = np.concatenate([np.c_[P + e * w * m, h[i] - .08] for e in (-1, 1)] + [np.c_[P, h[i]], np.c_[P, h[i] - .16]]); Q[:, :2] -= off; Q[:, 2] += zmin; Q = Q @ R      # back to the model's own position
dist = trimesh.Trimesh(V, F, process=False); D = cKDTree(V[F].mean(1)).query(Q[::40], workers=-1)[0]; print('print lines from the model surface: middle %.2f, 95 %% %.2f mm' % (np.median(D), np.percentile(D, 95)))
S = 'projects/studio_wall/w/s/'; info = json.load(open(S + 'sign.json'))['pieces']; X, G, q0 = [], [], 0
for nme in ('arm_left', 'arm_right', 'stem'):
    b = info[nme]['bounds']; o = np.array([(b[0] + b[2]) / 2, (b[1] + b[3]) / 2, 20.])
    for col in ('black', 'brown', 'gold', 'light'):
        try: q = np.load(S + f'{nme}_{col}.npz')
        except FileNotFoundError: continue
        a = q['v'] + o; X.append(np.c_[a[:, 0], -a[:, 2], a[:, 1]]); G.append(q['f'] + q0); q0 += len(a)
X, G = np.concatenate(X), np.concatenate(G); top, front = X[:, 2].max(), -X[:, 1].min(); mv = np.array([-99., -13.12, top - 5.32 + .15]); H = Q + mv; hy, hz = -H[:, 1], H[:, 2]
arm = X[X[:, 2] > top - .5]; arm = arm[arm[:, 0] < 0]; x0, x1 = arm[:, 0].min(), arm[:, 0].max(); print('Y front %.2f mm from the wall, arm top x %.1f..%.1f (%.1f wide)' % (front, x0, x1, x1 - x0))
low = hz < top; print('head, printed: x %.1f..%.1f, back %.2f mm from the wall' % (H[:, 0].min(), H[:, 0].max(), hy.min())); fr = hy[low].min(); print('part below the top edge: fingers reach %.2f mm down, their inner side %.2f mm from the wall -> air to the Y %.2f mm (tape not counted)' % (top - hz.min(), fr, fr - front))
behind = hy < front; print('part above the Y: lowest point %.2f mm over the top edge' % (hz[behind & (H[:, 0] > x0) & (H[:, 0] < x1)].min() - top))
for tape in (0, 1., 2.): print('tape %.0f mm: air between fingers and Y %.2f mm' % (tape, fr + tape - front))
for a in (.45, 1.): # the Y leans, the head stays straight
    e = np.radians(a); print('Y leaning %.2f degrees and the head not turned: one side stands %.2f mm higher' % (a, (x1 - x0) * np.tan(e)))
print('way in: 10 mm away from the wall the fingers are %.1f mm in front of the Y, then straight back; nothing of the head lies lower than the top edge behind the fingers:' % (fr + 10 - front), not (low & behind).any())
