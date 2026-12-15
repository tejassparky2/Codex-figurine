"""tseg2: free directions for the pot from the OUTER surfaces only: mm2 of column section where another part's outer face
stands in front of the pot's rear-most gold face (per 0.3 mm column along d).  Against both parts / saint only / cobra only."""
import numpy as np, json, sys
sys.path[:0] = [".."]; import pal
z = np.load("st.npz"); V, F, own = z["V"], z["F"].astype(np.int64), z["own"]; C = V[F].mean(1); G = 0.3
P = C[own == 0]; ctr = P.mean(0); nr = np.linalg.norm(C - ctr, axis=1) < 60; S = C[(own == 1) & nr]; K = C[(own == 2) & nr]; print("pot bbox", P.min(0).round(1), P.max(0).round(1))
res = []
for el in range(0, 91, 15):
    for az in range(0, 360, 15 if el < 90 else 360):
        e, a = np.radians(el), np.radians(az); d = np.array([np.cos(e) * np.sin(a), -np.cos(e) * np.cos(a), np.sin(e)]); t = np.array([1., 0, 0]) if abs(d[0]) < .8 else np.array([0, 0, 1.]); u = np.cross(d, t); u /= np.linalg.norm(u); w = np.cross(d, u)
        q = lambda X: np.floor(np.c_[X @ u, X @ w] / G).astype(int)
        pi = q(P); o = pi.min(0) - 1; n = pi.max(0) - o + 2; lo = np.full(n, np.inf); np.minimum.at(lo, tuple((pi - o).T), P @ d); r = []
        for X in (S, K):
            xi = q(X) - o; m = np.all((xi >= 0) & (xi < n), 1); hi = np.full(n, -np.inf); np.maximum.at(hi, tuple(xi[m].T), X[m] @ d); r.append(float((hi > lo + 0.3).sum() * G * G))
        res.append((round(r[0] + r[1], 1), round(r[0], 1), round(r[1], 1), el, az, d.round(3).tolist()))
res.sort(); print("both (total, saint, cobra, el, az from -y towards +x, d)"); [print(x) for x in res[:10]]; print("cobra only"); [print(x) for x in sorted(res, key=lambda x: x[2])[:6]]
