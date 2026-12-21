"""v25_eyemeasure.py MESH : per eye, in the eye's own frontal view (work14/eyemask_*.npz frame from v4_eyes, op = opening traced on
the clay): iris = black pixels inside the opening hull; white; skin inside the opening; iris equivalent diameter (mm) and height."""
import sys
from pathlib import Path
import numpy as np, cv2
ROOT = Path(__file__).resolve().parents[4]; sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from qa_az import render as RD
z = np.load(sys.argv[1]); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"]; E = RD.EmbreeIds(V, F)
for nm in ("R", "L"):
    m = np.load(f"work14/eyemask_{nm}.npz"); ppm = float(m["ppm"]); hw = float(m["hw"])
    ids, fr = RD.ortho(E, None, m["d"], m["c"], hw, hw, ppm); ok = ids >= 0; lab = np.where(ok, L[np.clip(ids, 0, None)], -1)
    op = m["op"]; hull = np.zeros_like(op, np.uint8)
    cs, _ = cv2.findContours(((lab == 2) | ((lab == 1) & op)).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    white = (lab == 2); black_in = (lab == 1) & op
    # iris = biggest black blob touching white
    nb, cc = cv2.connectedComponents(black_in.astype(np.uint8))
    best = 0; area = 0
    for k in range(1, nb):
        a = (cc == k).sum()
        if a > area: area = a; best = k
    iris = cc == best if best else np.zeros_like(op)
    ys, xs = np.nonzero(iris)
    print(nm, "opening mm2", round(op.sum() / ppm**2, 2), "white in op", round((white & op).sum() / ppm**2, 2), "skin in op", round(((lab == 0) & op).sum() / ppm**2, 2),
          "black in op", round(black_in.sum() / ppm**2, 2), "iris width mm", round((xs.max() - xs.min()) / ppm, 2) if len(xs) else 0, "iris height", round((ys.max() - ys.min()) / ppm, 2) if len(ys) else 0)
    im = np.full(op.shape + (3,), 255, np.uint8); pal = np.array([[230,186,168],[28,28,32],[244,244,242],[1,56,123],[255,204,51],[140,151,157],[215,202,171],[241,179,192]])
    im[ok] = pal[np.clip(lab[ok], 0, 7)]; edge = op ^ cv2.erode(op.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool); im[edge] = [255, 0, 0]
    cv2.imwrite(f"dbg18/eyem_{nm}.png", im[..., ::-1])
