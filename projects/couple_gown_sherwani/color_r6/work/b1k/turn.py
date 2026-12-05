"""Turning profile of the r6.B1 judged chain(s): signed turning per sample (same maths as pipeline.boundary.chain_stats),
where the excess (|turn| - |net|) comes from; draws the chain on a flat render coloured by the sign of turning
(green = +, red = -, size = magnitude).  usage: turn.py part.npz out.jpg [yaw] [half]"""
import sys, json
from pathlib import Path
import numpy as np, cv2
H = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parents[2])); sys.path.insert(0, str(H.parents[2] / "scripts"))
from look import Look, label
from pipeline import boundary as B
from pipeline import fixtures as FX
from scipy.ndimage import gaussian_filter1d

def analyse(V, F, L, fx, a=0, b=1):
    class M: pass
    m = M(); m.V, m.F, m.L = V, F, L
    ids = FX._judged(m, fx); topo = B.Topo(V, F, ids)
    Ls = L[ids]
    r = B.raggedness(topo, Ls, a, b)
    eid = B.pair_edges(topo, Ls, a, b)
    ev = topo.ev[eid]
    nrm_e = topo.normal[topo.fa[eid]] + topo.normal[topo.fb[eid]]
    vn = np.zeros((len(topo.V), 3)); np.add.at(vn, ev[:, 0], nrm_e); np.add.at(vn, ev[:, 1], nrm_e)
    out = []
    for ch in B._chains(ev, topo.V):
        closed = len(ch) > 3 and ch[0] == ch[-1]
        P = topo.V[ch]
        ln = float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum())
        if ln < B.MIN_CHAIN:
            out.append(dict(P=P, len=ln, frag=True)); continue
        n = vn[ch].sum(0); n /= np.linalg.norm(n)
        Q, length = B._resample(P, closed)
        k = (int(B.WINDOW_RMS / B.STEP) | 1) // 2
        W = gaussian_filter1d(Q, B.SIGMA_WIG / B.STEP, axis=0, mode="nearest")
        d = np.diff(W, axis=0); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-12)
        cr = np.cross(d[:-1], d[1:]); ang = np.arctan2((cr * n[None]).sum(1), (d[:-1] * d[1:]).sum(1))
        Qa = Q[1:-1]
        if len(ang) > 2 * k + 2:
            ang_c = ang[k:-k]; Qc = Qa[k:-k]
        else:
            ang_c = ang; Qc = Qa
        out.append(dict(P=P, len=length, frag=False, ang=ang_c, Q=Qc, Qall=Q, angall=ang, n=n,
                        turn=float(np.abs(ang_c).sum()), net=float(ang_c.sum())))
    return r, out, ids

if __name__ == "__main__":
    a = sys.argv
    z = np.load(a[1]); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
    yaw = float(a[3]) if len(a) > 3 else 0.0; half = float(a[4]) if len(a) > 4 else 2.6
    circ = json.load(open(H.parent / "circles.json"))
    fx = [f for f in circ["fixtures"] if f["id"].startswith(a[5] if len(a) > 5 else "r6.B1")][0]
    p = np.asarray(fx["at"])
    cen = V[F].mean(1); sel = np.linalg.norm(cen - p, axis=1) < 6
    Fs = F[sel]; vid, inv = np.unique(Fs, return_inverse=True); Vs = V[vid]; Fs = inv.reshape(-1, 3); Ls = L[sel]
    r, chs, ids = analyse(Vs, Fs, Ls, fx)
    print("raggedness", r)
    lk = Look(Vs, Fs, Ls)
    tiles = []
    for yw in (yaw, yaw + 35, yaw - 35):
        img, cam = lk.shot(p, half, yw, 0, 700, "flat")
        for c in chs:
            if c["frag"]:
                q = cam.project(c["P"]).reshape(-1, 3)
                for x, y, _ in q: cv2.circle(img, (int(x), int(y)), 2, (255, 0, 255), -1)
                continue
            q = cam.project(c["Q"]).reshape(-1, 3)
            for (x, y, _), w in zip(q, c["ang"]):
                col = (0, 180, 0) if w > 0 else (0, 0, 255)
                cv2.circle(img, (int(x), int(y)), 1 + int(min(abs(w) / 0.02, 6)), col, -1)
            q0 = cam.project(c["Qall"][:1]).reshape(-1, 3)[0]
            cv2.putText(img, "S", (int(q0[0]) + 4, int(q0[1])), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)
        tiles.append(label(img, f"y{int(yw)}"))
    cv2.imwrite(a[2], np.concatenate(tiles, 1), [cv2.IMWRITE_JPEG_QUALITY, 88])
    for c in chs:
        if c["frag"]:
            print(f"fragment {c['len']:.2f} mm at {np.round(c['P'].mean(0), 3).tolist()}"); continue
        ang = c["ang"]; s = np.cumsum(ang)
        print(f"chain {c['len']:.2f} mm: |turn| {c['turn']:.3f} net {c['net']:.3f} excess {c['turn'] - abs(c['net']):.3f}")
        # segments of constant sign
        sg = np.sign(ang); br = np.flatnonzero(np.diff(sg) != 0) + 1
        segs = np.split(np.arange(len(ang)), br)
        for sgm in segs:
            if abs(ang[sgm].sum()) > 0.05:
                print(f"   {len(sgm) * B.STEP:5.2f} mm turn {ang[sgm].sum():+.3f} rad at {np.round(c['Q'][sgm].mean(0), 3).tolist()}")

def ends(path="out/bride.npz"):
    z = np.load(path); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
    circ = json.load(open(H.parent / "circles.json"))
    fx = [f for f in circ["fixtures"] if f["id"].startswith("r6.B1")][0]
    p = np.asarray(fx["at"]); cen = V[F].mean(1); sel = np.linalg.norm(cen - p, axis=1) < 6
    Fs = F[sel]; vid, inv = np.unique(Fs, return_inverse=True); Vs = V[vid]; Fs = inv.reshape(-1, 3); Ls = L[sel]
    r, chs, ids = analyse(Vs, Fs, Ls, fx)
    for c in chs:
        if not c["frag"]:
            print("start", np.round(c["P"][0], 3).tolist(), "end", np.round(c["P"][-1], 3).tolist(), "n", np.round(c["n"], 3).tolist())
            Q = c["Qall"]; print("every 0.25 mm:"); [print("  ", np.round(q, 3).tolist()) for q in Q[::5]]
