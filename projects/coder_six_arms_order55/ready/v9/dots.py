"""dots.py : the light dots of both eyes away from the iris edge (v8 -> v9).  Owner's photo of the hugging couple 2026-12-25: a dot too near the edge runs into the white, the pupil prints jagged.
Black between dot and white: 1.0 mm (was 0.62-0.68), dot 0.90 mm wide (was 0.84)."""
import sys, numpy as np; sys.path.insert(0, 'scripts'); import npz_store  # noqa
J = 'projects/coder_six_arms_order55/ready/'; z = np.load(J + 'v8/n8.npz'); V, F, L = z['v'].astype(float), z['f'], z['l'].astype(int).copy(); W, B = 0, 4; C = V[F].mean(1); a = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2; GAP, R = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0, .45
for old in ((-8.01, -9.14, 116.37), (9.02, -9.12, 116.57)):
    old = np.array(old); d = (L == W) & (np.linalg.norm(C - old, axis=1) < .75); L[d] = B; near = (np.linalg.norm(C - old, axis=1) < 4) & (C[:, 1] < -6)
    row = near & (L == W) & (abs(C[:, 2] - old[2]) < .30) & (C[:, 0] < old[0]); edge = C[row, 0].max(); x = edge + GAP + R; row2 = near & (L == W) & (abs(C[:, 2] - old[2]) < .30) & (C[:, 0] > old[0]); right = C[row2, 0].min()
    k = near & (L == B) & (abs(C[:, 0] - x) < .12) & (abs(C[:, 2] - old[2]) < .12); c = C[k].mean(0); n = near & (L == B) & (np.linalg.norm(C - c, axis=1) < R); L[n] = W
    print('old dot', a[d].sum().round(2), 'mm2; iris from', edge.round(2), 'to', right.round(2), '; new dot at', c.round(2), a[n].sum().round(2), 'mm2, black left', (c[0] - R - edge).round(2), 'right', (right - c[0] - R).round(2))
np.savez(J + 'v9/n9.npz', v=z['v'], f=z['f'], l=L.astype(np.int16), parent=np.arange(len(F))); m = np.array([2, 4, 0, 3, 1, 5]); np.savez(J + 'v9/n.npz', v=z['v'], f=z['f'], l=m[L].astype(np.int16)); print('faces changed', int((L != z['l']).sum()))
