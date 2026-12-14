"""how much the glasses change seen from the art front (yaw 0) and his face-on (yaw -20.2, v8), level: changed pixels in the
flat label render of the glasses region, in mm2 (black gained / black lost).  usage: front_diff.py before.npz after.npz ..."""
import sys; sys.path.insert(0, "projects/couple_green_saree/color_v8")
import json, numpy as np, rv
C = "projects/couple_green_saree/color_v8/"
fr = json.load(open(C + "work/frames.json"))["groom"]
p = np.asarray(fr["origin"], float) + np.array([0, 0, -1.0]) + np.asarray(fr["up"]) * -0.3
half, W = 11.0, 880
px = 2 * half / W
def labimg(path, yaw, el=0):
    z = np.load(path); V = z["v"]; F = z["f"]; L = z["l"].astype(np.int16)
    c = V[F].mean(1); keep = np.linalg.norm(c - p, axis=1) < 30
    lk = rv.Look(V, F[keep], L[keep])
    img = np.asarray(lk.shot(p, half, yaw, el, W, mode="flat", ss=1)[0]).astype(int)
    return (np.abs(img - np.array([14, 14, 16])).sum(2) < 30)
out = {}
for yaw, el, nm in ((0, 0, "art_front"), (-20.2, 0, "his_face_on"), (0, -25, "below25"), (-50, 0, "3q_his_right"), (40, 0, "3q_his_left")):
    b0 = labimg(sys.argv[1], yaw, el)
    for path in sys.argv[2:]:
        b1 = labimg(path, yaw, el)
        out.setdefault(path.split("/")[-1], {})[nm] = {"black_gained_mm2": round(float((b1 & ~b0).sum() * px * px), 2),
                                                       "black_lost_mm2": round(float((b0 & ~b1).sum() * px * px), 2),
                                                       "black_before_mm2": round(float(b0.sum() * px * px), 1)}
print(json.dumps(out, indent=1))
