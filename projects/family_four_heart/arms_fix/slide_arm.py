"""light way-in test: the new arm's surface points moved along the ways mom's body comes off dad (joint_path full run needs more memory)"""
import numpy as np, arm_pieces as A
g = A.Grid((-30, 30, -12, 30, 55, 115)); d = g.inside(*A.PARTS['dad'][:2]); V = np.load(A.O / 'mom_arm.npz')['v'].astype(float); lo = np.array([a[0] for a in g.ax])
for el, az in ((24, 120), (0, 132), (12, 120), (24, 132), (0, 120), (36, 120)):
    e, a = np.radians([el, az]); u = np.array([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)]); worst = []
    for s in (0, .4, 1, 2, 3, 4, 6, 8, 11, 15, 20, 30):
        i = np.round((V + u * s - lo) / A.G).astype(int); k = ((i >= 0) & (i < d.shape)).all(1); worst.append(int(d[tuple(i[k].T)].sum()))
    print('elev %d az %d' % (el, az), 'points inside dad at each step', worst, 'FREE' if max(worst) == 0 else '')
