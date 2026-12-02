"""Before/after crops of fixtures: python crops.py out.jpg round modelA.npz modelB.npz [ids]"""
import json, sys, numpy as np, cv2, rt
out, rnd, A, B = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
ids = sys.argv[5].split(",") if len(sys.argv) > 5 else None
fx = [f for f in json.loads((rt.JOB / "color" / "circles.json").read_text())["fixtures"] if (rnd == 0 or f.get("round") == rnd) and (ids is None or f["id"] in ids)]
rows = [[] for _ in fx]
for mp in (A, B):
    sc = rt.Scene(mp)
    for i, f in enumerate(fx):
        half = max(3.5, f["radius"] * 2.0)
        img, cam = sc.shot(f["at"], half, 0, 0, 640)
        c = cam.project([f["at"]])[0]; rpx = int(f["radius"] / cam.mm_per_px(c[2]))
        cv2.circle(img, (int(c[0]), int(c[1])), rpx, (0, 0, 255), 1); rt.label(img, f["id"] + (" before" if mp == A else " after"))
        rows[i].append(img)
    del sc
tiles = [np.concatenate(r, 1) for r in rows]
cv2.imwrite(out, rt.grid(tiles, 2), [cv2.IMWRITE_JPEG_QUALITY, 90])
