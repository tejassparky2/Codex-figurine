"""The skin|black boundary chains in a bigger ball around r6.B1 (no facing filter), printed in the frame (u, w, n) of
the judged chain's chord S->E; draws them on views.  usage: ext.py part.npz out.jpg R"""
import sys, json
from pathlib import Path
import numpy as np, cv2
H = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parents[2])); sys.path.insert(0, str(H.parents[2] / "scripts"))
import turn
from look import Look, label
from pipeline import boundary as B

S0 = np.array([-18.442, -13.826, 94.866]); E0 = np.array([-15.796, -15.734, 92.752])
N0 = np.array([-0.52201001, -0.85243678, 0.02927598])

def frame(S=S0, E=E0, n=N0):
    u = (E - S) / np.linalg.norm(E - S); w = np.cross(n, u); w /= np.linalg.norm(w); n2 = np.cross(u, w)
    return u, w, n2

if __name__ == "__main__":
    a = sys.argv
    z = np.load(a[1]); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
    R = float(a[3]); c = (S0 + E0) / 2
    cen = V[F].mean(1); sel = np.linalg.norm(cen - c, axis=1) < R
    ids = np.flatnonzero(sel); topo = B.Topo(V, F, ids)
    eid = B.pair_edges(topo, L[ids], 0, 1)
    chs = B._chains(topo.ev[eid], topo.V)
    u, w, n = frame()
    lk = Look(*[x[sel] if i == 1 else x for i, x in enumerate((V, F, L))][:1], F[sel], L[sel]) if False else None
    Fs = F[sel]; vid, inv = np.unique(Fs, return_inverse=True); lk = Look(V[vid], inv.reshape(-1, 3), L[sel])
    tiles = []
    cols = [(0, 0, 255), (0, 200, 0), (255, 0, 0), (0, 200, 255), (255, 0, 255), (255, 255, 0), (0, 128, 255)]
    for yw, el in ((0, 0), (-35, 0), (0, -45), (31, 0)):
        img, cam = lk.shot(c, R * 0.8, yw, el, 600, "grey")
        for k, ch in enumerate(chs):
            P = topo.V[ch]; ln = np.linalg.norm(np.diff(P, axis=0), axis=1).sum()
            if ln < 0.3: continue
            q = cam.project(P).reshape(-1, 3)
            for i in range(len(q) - 1):
                cv2.line(img, (int(q[i, 0]), int(q[i, 1])), (int(q[i + 1, 0]), int(q[i + 1, 1])), cols[k % 7], 2)
        for X, cl in ((S0, (0, 0, 0)), (E0, (255, 255, 255))):
            q = cam.project(X[None]).reshape(-1, 3)[0]; cv2.circle(img, (int(q[0]), int(q[1])), 5, cl, -1)
        tiles.append(label(img, f"y{yw} e{el}"))
    cv2.imwrite(a[2], np.concatenate(tiles, 1), [cv2.IMWRITE_JPEG_QUALITY, 88])
    for k, ch in enumerate(chs):
        P = topo.V[ch]; ln = np.linalg.norm(np.diff(P, axis=0), axis=1).sum()
        if ln < 0.3: continue
        q = P - S0
        dS = np.linalg.norm(P - S0, axis=1).min(); dE = np.linalg.norm(P - E0, axis=1).min()
        print(f"chain {k} col {cols[k % 7]} len {ln:.2f} dS {dS:.3f} dE {dE:.3f}")
        step = max(1, len(P) // 30)
        for i in range(0, len(P), step):
            print(f"   t {q[i] @ u:+.3f} w {q[i] @ w:+.3f} n {q[i] @ n:+.3f}  {np.round(P[i], 3).tolist()}")
