"""f2_trace.py IN.npz OUT.json : the SCULPTED almond of each eye (scripts/eye_opening.trace_eye, RULES 4.10) traced in her measured face
frame (frame_r8.json), outline + corners in face-frame (a, b) mm; overlay on the clay -> OUT_l.jpg / OUT_r.jpg."""
import sys, json, os
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(__file__)); import fgrid  # noqa
sys.path.insert(0, str(fgrid.ROOT / "scripts")); import eye_opening as EO  # noqa
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(int)
o, eu, ev, en = fgrid.frame(); fr = json.load(open(fgrid.FR))["her"]; D = fr["interocular_mm"]
C = V[F].mean(1); out = {}
for k, e, win in (("l", fr["eye_l_3d"], (-8.5, -1.5)), ("r", fr["eye_r_3d"], (2.5, 9.5))):
    t = EO.trace_eye(V, F, e, eu, ev, en, D, cent=C, log=print)
    if t is None: print(k, "no trace"); continue
    q = t["outline_3d"] - o; ab = np.c_[q @ eu, q @ ev]
    cs = [[float((np.asarray(c["p3"]) - o) @ eu), float((np.asarray(c["p3"]) - o) @ ev)] for c in t["corners"]]
    out[k] = dict(support=t["support"], sure=t["sure"], W=t["W"], H=t["H"], area=t["area"], outline_ab=ab.round(4).tolist(), corners_ab=cs)
    print(k, "support", round(t["support"], 3), "W", round(t["W"], 3), "H", round(t["H"], 3), "corners", np.round(cs, 3).tolist())
    keep = np.linalg.norm(C - o, axis=1) < 16
    g = fgrid.grid(V, F, keep, o, eu, ev, en, win[0], win[1], -2.2, 1.6, 110)
    im = fgrid.gridlines(fgrid.shade(V, F, g), g)
    px = np.c_[(ab[:, 0] - g["a0"]) * 110, (g["b1"] - ab[:, 1]) * 110].round().astype(np.int32)
    cv2.polylines(im, [px], True, (0, 200, 255), 1)
    cv2.imwrite(sys.argv[2].replace(".json", f"_{k}.jpg"), im[..., ::-1])
json.dump(out, open(sys.argv[2], "w"))
