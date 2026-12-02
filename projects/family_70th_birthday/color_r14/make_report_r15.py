"""Images for REPORT_r15.md: round-15 circles before/after, 12 eyes, six heads."""
import json, numpy as np, cv2, rt, geo
A, B = "final_r14b.npz", "final_r15.npz"
fx = [f for f in json.loads((rt.JOB / "color" / "circles.json").read_text())["fixtures"] if f.get("round") == 15]
out = {}; eyes = {}
fr = json.load(open("eye_frames.json"))
for tag, mp in (("round 14", A), ("round 15", B)):
    sc = rt.Scene(mp)
    for f in fx:
        half = max(4.5, f["radius"] * 2.2); img, cam = sc.shot(f["at"], half, 0, 0, 760)
        c = cam.project([f["at"]])[0]; rpx = int(f["radius"] / cam.mm_per_px(c[2]))
        cv2.circle(img, (int(c[0]), int(c[1])), rpx, (0, 0, 255), 1); rt.label(img, f"{f['id']}  {tag}")
        out.setdefault(f["id"], []).append(img)
    eyes[tag] = [rt.label(sc.shot(fr[nm]["c"], 6.5, 0, 0, 600)[0], f"{nm}  {tag}") for nm, _ in geo.EYES]
    if tag == "round 15":
        for nm, (x, y, z, hf) in rt.HEADS.items():
            tiles = [rt.label(sc.shot((x, y, z), hf, yaw, 0, 1200)[0], f"{nm} yaw {yaw}") for yaw in (-40, 0, 40)]
            cv2.imwrite(f"report_r15/head_{nm}.jpg", rt.grid(tiles, 3), [cv2.IMWRITE_JPEG_QUALITY, 92])
    del sc
for i, t in out.items():
    cv2.imwrite(f"report_r15/circle_{i}.jpg", np.concatenate(t, 1), [cv2.IMWRITE_JPEG_QUALITY, 92])
cv2.imwrite("report_r15/circles_r15_before_after.jpg", rt.grid([np.concatenate(t, 1) for t in out.values()], 2), [cv2.IMWRITE_JPEG_QUALITY, 90])
cv2.imwrite("report_r15/eyes_r15.jpg", rt.grid(eyes["round 15"], 4), [cv2.IMWRITE_JPEG_QUALITY, 92])
cv2.imwrite("report_r15/eyes_r14.jpg", rt.grid(eyes["round 14"], 4), [cv2.IMWRITE_JPEG_QUALITY, 92])
