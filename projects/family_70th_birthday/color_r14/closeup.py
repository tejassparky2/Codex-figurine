"""python closeup.py model.npz out.jpg x y z half [yaw,yaw..] [elev] [--grey] [--person N] [--tex]"""
import sys, numpy as np, cv2, rt, geo
a = sys.argv[:]; grey = "--grey" in a
if grey: a.remove("--grey")
per = None
if "--person" in a:
    k = a.index("--person"); per = int(a[k + 1]); a = a[:k] + a[k + 2:]
z = np.load(a[1]); L = z["l"]; F = z["f"]
if per is not None:
    m = geo.person_of(z["parent"]) == per; F = F[m]; L = L[m]
p = tuple(float(v) for v in a[3:6]); half = float(a[6]); yaws = [float(v) for v in a[7].split(",")] if len(a) > 7 else [0]
elev = float(a[8]) if len(a) > 8 else 0
sc = rt.Scene(V=z["v"], F=F, L=np.zeros_like(L) if grey else L)
cv2.imwrite(a[2], rt.grid([rt.label(sc.shot(p, half, y, elev, 900)[0], f"yaw {y:g} elev {elev:g}") for y in yaws], len(yaws)), [cv2.IMWRITE_JPEG_QUALITY, 92])
