"""back hair seam, final contest (after v44): black = old hair paint or curl undersides (facing down) that v44 reached; blue = old sweater paint facing up."""
import numpy as np
SK, BK, WH, BL, YE, GR, CR, PK = range(8); VIEWS = {}; H = (-68, -10, -14, 26, 96, 118); b = np.array(H, float)
def rd(p):
    z = np.load(p); V, F, L = z["v"].astype(float), z["f"], z["l"]; C = V[F].mean(1); k = ((C >= b[::2]) & (C <= b[1::2])).all(1); F, C, L = F[k], C[k], L[k]
    N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); return C, N[:, 2] / np.maximum(np.linalg.norm(N, axis=1), 1e-12), L
thin = lambda p, s: p[np.unique(np.floor(p / s).astype(int), axis=0, return_index=True)[1]].tolist()
C0, n0, l0 = rd("work14/final_v14.npz"); C1, n1, l1 = rd("work14/w5.npz")
blk = np.vstack([C0[(l0 == BK) & (n0 < 0.6)], C1[(l1 == BK) & (n1 < 0.0)]]); blu = C0[(l0 == BL) & (n0 > 0.4)]
REG = [dict(name="hairseam", box=H, only=[(BL, BK), (BK, BL)], frozen=(SK, WH, YE, GR), smooth=4, seeds={BK: dict(xyz=thin(blk, .4)), BL: dict(xyz=thin(blu, .4))})]
