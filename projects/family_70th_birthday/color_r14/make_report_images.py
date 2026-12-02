"""Images for REPORT.md: round-14 circles before/after, six heads (front, +-40) at high resolution, eye sheet."""
import json, numpy as np, cv2, rt, geo
R13 = str(rt.JOB / "color" / "whole" / "final_cut.npz"); R14 = "final_r14.npz"
fx = [f for f in json.loads(open("circles.json").read())["fixtures"] if f.get("round") == 14]
out = {}
for tag, mp in (("r13", R13), ("r14", R14)):
    sc = rt.Scene(mp)
    for f in fx:
        half = max(3.5, f["radius"] * 2.0); img, cam = sc.shot(f["at"], half, 0, 0, 760)
        c = cam.project([f["at"]])[0]; rpx = int(f["radius"] / cam.mm_per_px(c[2]))
        cv2.circle(img, (int(c[0]), int(c[1])), rpx, (0, 0, 255), 1); rt.label(img, f"{f['id']}  {'round 13' if tag == 'r13' else 'round 14'}")
        out.setdefault(f["id"], []).append(img)
    if tag == "r14":
        for nm, (x, y, z, hf) in rt.HEADS.items():
            tiles = [rt.label(sc.shot((x, y, z), hf, yaw, 0, 1200)[0], f"{nm} yaw {yaw}") for yaw in (-40, 0, 40)]
            cv2.imwrite(f"report/head_{nm}.jpg", rt.grid(tiles, 3), [cv2.IMWRITE_JPEG_QUALITY, 92])
        fr = json.load(open("eye_frames.json")); tiles = []
        for nm, _ in geo.EYES:
            tiles.append(rt.label(sc.shot(fr[nm]["c"], 6.5, 0, 0, 600)[0], nm))
        cv2.imwrite("report/eyes_r14.jpg", rt.grid(tiles, 4), [cv2.IMWRITE_JPEG_QUALITY, 92])
    else:
        for nm, (x, y, z, hf) in rt.HEADS.items():
            cv2.imwrite(f"report/head_{nm}_r13.jpg", rt.label(sc.shot((x, y, z), hf, 0, 0, 1200)[0], f"{nm} round 13"), [cv2.IMWRITE_JPEG_QUALITY, 90])
    del sc
for i, t in out.items():
    cv2.imwrite(f"report/circle_{i}.jpg", np.concatenate(t, 1), [cv2.IMWRITE_JPEG_QUALITY, 92])
cv2.imwrite("report/circles_r14_before_after.jpg", rt.grid([np.concatenate(t, 1) for t in out.values()], 2), [cv2.IMWRITE_JPEG_QUALITY, 90])
