"""j1_look.py OUT.jpg MESH_A.npz [MESH_B.npz] [--regions browL,browR,...] [--yaws -35,0,35] [--fast] [--tile 520x400] :
r8j clay | paint A [| paint B] zooms of the owner's r8i circles, same camera per row (quick_render Studio, lit unless --fast).
Yaw sign as run_r8i.sh: L35 = yaw -35 (her left side toward the camera)."""
import sys, argparse, numpy as np, cv2
R = "C:/Users/tejas/Documents/figurines"; sys.path.insert(0, R + "/scripts")
import quick_render as QR
def bx(c, d=1.6, dz=None): dz = d if dz is None else dz; return [c[0] - d, c[0] + d, c[1] - d, c[1] + d, c[2] - dz, c[2] + dz]
REG = {"browL": bx([-26.0, -37.6, 126.6], 3.4, 2.2), "browR": bx([-37.6, -39.9, 123.4], 3.8, 2.2),
       "browLend": bx([-23.8, -35.6, 128.0], 1.6), "browLin": bx([-28.6, -38.9, 125.0], 1.4), "browRend": bx([-41.8, -38.6, 123.6], 1.8), "browRin": bx([-33.4, -40.9, 124.2], 1.4),
       "mouthL": bx([-25.6, -33.6, 114.8], 2.0), "mouthR": bx([-33.4, -34.4, 113.2], 2.0), "mouth": [-34.6, -24.4, -38.8, -31.4, 111.0, 116.4],
       "eyeLout": bx([-24.6, -34.0, 125.3], 1.7), "eyeRout": bx([-38.4, -38.5, 120.5], 1.7),
       "top": [-46, -16, -50, -28, 128, 139], "rtemple": [-48, -38, -50, -28, 120, 133], "face": [-46, -20, -50, -24, 110, 138]}
ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("meshes", nargs="+"); ap.add_argument("--regions", default="browL,browR,mouthL,mouthR,eyeLout,eyeRout")
ap.add_argument("--yaws", default="-35,0,35"); ap.add_argument("--elev", type=float, default=7); ap.add_argument("--fast", action="store_true"); ap.add_argument("--tile", default="520x400")
ap.add_argument("--noclay", action="store_true"); ap.add_argument("--box", default=""); a = ap.parse_args()
if a.box: REG["box"] = [float(x) for x in a.box.split(",")]
pal = QR.palette("#E6BAA8,#1C1C20,#F4F4F2,#01387B,#FFCC33,#8C979D,#D7CAAB,#F1B3C0"); W, H = map(int, a.tile.split("x"))
S = []
for i, m in enumerate(a.meshes):
    V, F, L = QR.load([m], 6)
    if i == 0 and not a.noclay: S.append(("clay", QR.Studio(V, F, L, ["#C9C9C6"] * 32, -1)))
    S.append((m.replace("\\", "/").split("/")[-1].replace(".npz", ""), QR.Studio(V, F, L, pal, 6)))
rows = []
for r in a.regions.split(","):
    for y in [float(t) for t in a.yaws.split(",")]:
        tl = []; lock = None
        for nm, st in S:
            im = np.array(st.shot(y, REG[r], W, H, margin=.04, elev=a.elev, fast=a.fast, lock=lock))[..., ::-1].copy(); lock = st.last
            cv2.putText(im, f"{r} {nm} yaw{int(y)} e{int(a.elev)}", (6, 20), 0, .55, (0, 0, 255), 2); tl.append(im)
        rows.append(np.hstack(tl))
cv2.imwrite(a.out, np.vstack(rows), [1, 90]); print(a.out, np.vstack(rows).shape)
