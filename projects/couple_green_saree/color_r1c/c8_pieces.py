"""r1c small colour pieces (< MAXA mm2, object_score's island size 1.5) of a part, with label, area, centre and the
share of protected faces; --merge M: unprotected pieces < M mm2 that do NOT exist in --ref (no piece of the same
label within 0.5 mm there) merge into the colour they share the most edges with (pieces the cuts made).
usage: c8_pieces.py part.npz protect.npy [--ref ref.npz] [--merge M --out out.npz out_prot.npy]"""
import sys, json, argparse
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import c4_spot as S
import r6

N = ["skin", "black", "white", "gold", "green", "red"]


def pieces(V, F, L, prot, maxa=1.5):
    comp, n = r6.label_components(F, L, np.ones(len(F), bool))
    A = S.area(V, F)
    ar = np.bincount(comp, A, n)
    cen = V[F].mean(1)
    small = np.flatnonzero((ar < maxa) & (ar > 0.01))
    out = []
    pc = np.bincount(comp, prot.astype(float), n)
    cnt = np.bincount(comp, minlength=n)
    sums = np.zeros((n, 3))
    for k in range(3):
        sums[:, k] = np.bincount(comp, cen[:, k] * A, n)
    for c in small:
        out.append({"comp": int(c), "label": int(L[np.argmax(comp == c)]), "mm2": round(float(ar[c]), 3),
                    "at": np.round(sums[c] / ar[c], 2).tolist(), "prot": round(float(pc[c] / cnt[c]), 2)})
    return out, comp


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("model"); ap.add_argument("protect")
    ap.add_argument("--ref"); ap.add_argument("--merge", type=float); ap.add_argument("--out", nargs=2)
    a = ap.parse_args()
    d = S.load(a.model, a.protect)
    P, comp = pieces(d["v"], d["f"], d["l"], d["protect"])
    new = P
    if a.ref:
        z = np.load(a.ref)
        Pr, _ = pieces(z["v"].astype(float), z["f"].astype(np.int64), z["l"], np.zeros(len(z["f"]), bool))
        for lab in range(6):
            pts = np.array([p["at"] for p in Pr if p["label"] == lab])
            for p in P:
                if p["label"] == lab:
                    p["new"] = bool(not len(pts) or cKDTree(pts).query(p["at"])[0] > 0.5)
        new = [p for p in P if p.get("new")]
    tot = sum(p["mm2"] for p in P)
    print(f"{len(P)} pieces < 1.5 mm2 ({tot:.2f} mm2); new vs ref: {len(new)} ({sum(p['mm2'] for p in new):.2f} mm2)")
    for p in sorted(new, key=lambda p: -p["mm2"])[:25]:
        print(f"  {N[p['label']]:5s} {p['mm2']:.3f} {p['at']} prot {p['prot']}")
    if a.merge:
        cand = np.zeros(len(d["f"]), bool)
        for p in new:
            if p["mm2"] < a.merge and p["prot"] == 0:
                cand |= comp == p["comp"]
        L2 = S.merge_to_neighbour(d["f"], d["l"], cand, d["protect"] | d["cap"])
        print(f"merged {int((L2 != d['l']).sum())} faces")
        d["l"] = L2
        S.save(a.out[0], a.out[1], d)
