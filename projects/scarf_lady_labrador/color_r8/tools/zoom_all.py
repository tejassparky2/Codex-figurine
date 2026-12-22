"""zoom_all.py MESH.npz OUT.jpg [--tile 420x330] [--regions eyeR,eyeL,mouth] [--views 0:7,20:7,...] : owner 2026-12-20 "Check in every angles
positions all zoomed in before sending me".  One quick_render Studio (paint) + one clay Studio, every region at yaw 0 / +-20 / +-35 / +-60 / +-90
(elev 7) and elev +25 / -25 at yaw 0 / +-35; rows = region paint (+ clay row for the eyes).  L = yaw +, R = yaw - (pics.py convention)."""
import sys, json, argparse
import numpy as np, cv2
R = "C:/Users/tejas/Documents/figurines"; sys.path.insert(0, R + "/scripts")
import quick_render as QR
J = R + "/projects/scarf_lady_labrador"
ap = argparse.ArgumentParser(); ap.add_argument("mesh"); ap.add_argument("out"); ap.add_argument("--tile", default="420x330")
ap.add_argument("--regions", default="eyeR,eyeL,mouth"); ap.add_argument("--views", default=""); ap.add_argument("--noclay", action="store_true"); a = ap.parse_args()
f = json.load(open(J + "/color_r8/work/frame_r8.json"))["her"]
def box(c, dx=3.2, dy=3.2, dz=2.4): return [c[0] - dx, c[0] + dx, c[1] - dy, c[1] + dy, c[2] - dz, c[2] + dz]
REG = {"eyeR": ("her right eye", box(f["eye_l_3d"]), True), "eyeL": ("her left eye", box(f["eye_r_3d"]), True),
       "mouth": ("mouth", [-34.0, -24.6, -38.8, -31.4, 111.2, 115.8], False),
       "browR": ("her right brow", box([-37.51, -38.60, 123.63], 4.6, 4.6, 2.6), True), "browL": ("her left brow", box([-26.62, -36.28, 126.94], 4.6, 4.6, 2.6), True)}   # r8f
VIEWS = [(0, 7), (20, 7), (-20, 7), (35, 7), (-35, 7), (60, 7), (-60, 7), (90, 7), (-90, 7), (0, 25), (35, 25), (-35, 25), (0, -25), (35, -25), (-35, -25)]
if a.views: VIEWS = [tuple(float(x) for x in v.split(":")) for v in a.views.split(",")]
W, H = map(int, a.tile.split("x")); V, F, L = QR.load([a.mesh], 6); pal = QR.palette(J + "/JOB.yaml")
SP = QR.Studio(V, F, L, pal, 6); SC = None if a.noclay else QR.Studio(V, F, L, ["#C9C9C6"] * 32, -1)
rows = []
for k in a.regions.split(","):
    nm, bx, clay = REG[k]
    for S, tag in ([(SP, "paint")] + ([(SC, "clay")] if clay and SC is not None else [])):
        tiles = []
        for yaw, el in VIEWS:
            im = np.array(S.shot(yaw, bx, W, H, margin=.04, elev=el))[..., ::-1].copy()
            lab = f"{nm} {tag} {'L' if yaw > 0 else 'R' if yaw < 0 else ''}{abs(int(yaw))} e{int(el)}"
            cv2.putText(im, lab, (6, 20), 0, .55, (0, 0, 255), 2); tiles.append(im)
        rows.append(np.hstack(tiles))
cv2.imwrite(a.out, np.vstack(rows), [1, 88]); print(a.out, np.vstack(rows).shape)
