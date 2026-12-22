import sys, numpy as np
sys.path.insert(0, 'color_r1e'); import r1e, rv, ffcam, hmap
z = r1e.load('color_r1f/work/bride_f2.npz', 'bride'); V = z['V']; F = z['f'].astype(np.int64); L = z['l']
o, eu, ev, en, _ = r1e.frame('bride')
lk = rv.Look(V, F, L)
c = ffcam.cam(o, eu, ev, en, (4.1, 0.4), 1.8, 500, yaw=0, elev=35, fov_deg=4.0)
ids = ffcam.ids(lk, c)
N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N /= np.linalg.norm(N, axis=1, keepdims=True)
C = V[F].mean(1) - o
g = hmap.grid(V, F, ~z['cap'].astype(bool), o, eu, ev, en, ab=(4.5, 0.6), half=2.0, ppm=80)
for col in (340, 390, 430):
    print('column', col)
    prev = None
    for row in range(170, 260, 3):
        f = ids[row, col]
        if f < 0: continue
        hm = hmap.sample(np.where(np.isfinite(g['h']), g['h'], -99), g, (C[f] + o)[None], -99)[0]
        print(f'  row {row} lab {L[f]} a {C[f]@eu:.3f} b {C[f]@ev:.3f} h {C[f]@en:.3f} hm {hm:.3f} Nen {N[f]@en:.2f} Nev {N[f]@ev:.2f}')
