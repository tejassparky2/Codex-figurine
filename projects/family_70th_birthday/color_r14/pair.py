"""colour over grey close-ups: python pair.py model.npz out.jpg person x y z half yaw[,yaw] [elev]"""
import sys, numpy as np, cv2, rt, geo
a = sys.argv; z = np.load(a[1]); per = int(a[3]); p = tuple(float(v) for v in a[4:7]); half = float(a[7])
yaws = [float(v) for v in a[8].split(",")]; elev = float(a[9]) if len(a) > 9 else 0
m = geo.person_of(z["parent"]) == per if per >= 0 else np.ones(len(z["f"]), bool)
rows = []
for grey in (False, True):
    sc = rt.Scene(V=z["v"], F=z["f"][m], L=np.zeros_like(z["l"][m]) if grey else z["l"][m])
    rows.append(np.concatenate([rt.label(sc.shot(p, half, y, elev, 800)[0], f"yaw {y:g}") for y in yaws], 1)); del sc
cv2.imwrite(a[2], np.concatenate(rows, 0), [cv2.IMWRITE_JPEG_QUALITY, 90])
