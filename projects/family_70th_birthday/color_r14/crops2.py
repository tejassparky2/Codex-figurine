"""colour + grey crops of one round's fixtures on one model: python crops2.py out.jpg round model.npz [scale]"""
import json, sys, numpy as np, cv2, rt
out, rnd, mp = sys.argv[1], int(sys.argv[2]), sys.argv[3]; k = float(sys.argv[4]) if len(sys.argv) > 4 else 2.0
fx = [f for f in json.loads((rt.JOB / "color" / "circles.json").read_text())["fixtures"] if f.get("round") == rnd]
z = np.load(mp); rows = [[] for _ in fx]
for grey in (False, True):
    sc = rt.Scene(V=z["v"], F=z["f"], L=np.zeros_like(z["l"]) if grey else z["l"])
    for i, f in enumerate(fx):
        half = max(3.5, f["radius"] * k); img, cam = sc.shot(f["at"], half, 0, 0, 700)
        c = cam.project([f["at"]])[0]; rpx = int(f["radius"] / cam.mm_per_px(c[2]))
        cv2.circle(img, (int(c[0]), int(c[1])), rpx, (0, 0, 255), 1); rt.label(img, f["id"]); rows[i].append(img)
    del sc
cv2.imwrite(out, rt.grid([np.concatenate(r, 1) for r in rows], 2), [cv2.IMWRITE_JPEG_QUALITY, 90])
