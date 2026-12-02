import sys, json, numpy as np, cv2, rt, geo
sc = rt.Scene(sys.argv[1]); fr = json.load(open("eye_frames.json")); tiles = []
names = sys.argv[3].split(",") if len(sys.argv) > 3 else [n for n, _ in geo.EYES]
for nm in names:
    e = fr[nm]; n = np.array(e["n"]); yaw = np.degrees(np.arctan2(-n[0], -n[1]))
    for dy in (0, 35, -35):
        tiles.append(rt.label(sc.shot(e["c"], 6.5, -yaw * 0 + dy, 0, 600)[0], f"{nm} {dy}"))
cv2.imwrite(sys.argv[2], rt.grid(tiles, 6 if len(names) > 1 else 3), [cv2.IMWRITE_JPEG_QUALITY, 92])
