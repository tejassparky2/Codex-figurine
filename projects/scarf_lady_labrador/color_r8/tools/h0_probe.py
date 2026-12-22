"""h0_probe.py IN.npz OUT.png [A0 A1 B0 B1] : r8h hairline probe in her face frame (frame_r8.json), env YAW / ELEV deg, PPM (100).
Panels (top -> bottom): paint (lit) | clay (lit, label edges red) | crease map.  Optional env CURVE=path.npy (Nx2 u,v mm) drawn green."""
import sys, os
import numpy as np, cv2
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import fgrid
sys.path.insert(0, "C:/Users/tejas/Documents/figurines/projects/couple_gown_sherwani/color_r8"); import hmap
PAL = np.array([[230, 186, 168], [28, 28, 32], [244, 244, 242], [1, 56, 123], [255, 204, 51], [140, 151, 157], [215, 202, 171], [241, 179, 192]], float)


def frame_turned(yaw=0.0, elev=0.0):
    o, eu, ev, en = fgrid.frame(); th = np.radians(yaw)
    cw = os.environ.get("CAMW")   # "YAW,EL": a WORLD camera (j1_probe.cam_of convention; 0,0 = the world front, looking along +y), origin = her face origin
    if cw:
        y, e = (np.radians(float(t)) for t in cw.split(","))
        d = np.array([np.sin(y) * np.cos(e), np.cos(y) * np.cos(e), -np.sin(e)]); r_ = np.array([np.cos(y), -np.sin(y), 0.0])
        return o, r_, np.cross(r_, d), -d
    eu, en = np.cos(th) * eu - np.sin(th) * en, np.sin(th) * eu + np.cos(th) * en
    ph = np.radians(elev); ev, en = np.cos(ph) * ev - np.sin(ph) * en, np.sin(ph) * ev + np.cos(ph) * en
    return o, eu, ev, en


def render(V, F, L, win, ppm, yaw=0.0, elev=0.0):
    o, eu, ev, en = frame_turned(yaw, elev); A0, A1, B0, B1 = win
    C = V[F].mean(1); q = C - o
    keep = (q @ eu > A0 - 3) & (q @ eu < A1 + 3) & (q @ ev > B0 - 3) & (q @ ev < B1 + 3) & (np.linalg.norm(q, axis=1) < 30)
    g = fgrid.grid(V, F, keep, o, eu, ev, en, A0, A1, B0, B1, ppm)
    ok = g["fid"] >= 0; lab = np.where(ok, L[np.clip(g["fid"], 0, None)], -1)
    paint = np.ascontiguousarray(fgrid.shade(V, F, g, L, PAL)[..., ::-1]); clay = np.ascontiguousarray(fgrid.shade(V, F, g)[..., ::-1])
    return g, lab, paint, clay


if __name__ == "__main__":
    z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
    win = [float(x) for x in sys.argv[3:7]] if len(sys.argv) > 6 else [-16, 17, 2, 15]
    ppm = int(os.environ.get("PPM", 100))
    g, lab, paint, clay = render(V, F, L, win, ppm, float(os.environ.get("YAW", 0)), float(os.environ.get("ELEV", 0)))
    H = np.where(g["fid"] >= 0, g["h"], np.nan); cr = hmap.crease(H, ppm, 0.04)
    crv = hmap.vis(np.clip(np.nan_to_num(cr), 0, 10), 0, 4)
    b = lab == 1; edge = b & ~ndi.binary_erosion(b)
    c2 = clay.copy(); c2[edge] = (40, 40, 255)
    cp = os.environ.get("CURVE")
    tiles = [np.ascontiguousarray(t) for t in (paint, c2, crv)]
    if cp:
        P = np.load(cp); px = np.c_[(P[:, 0] - win[0]) * ppm, (win[3] - P[:, 1]) * ppm].astype(np.int32)
        tiles = [t.copy() for t in tiles]
        for t in tiles: cv2.polylines(t, [px], False, (0, 220, 0), 1)
    for t in tiles:
        for s in np.arange(np.ceil(win[0]), win[1]):
            x = int((s - win[0]) * ppm); cv2.line(t, (x, 0), (x, 8), (255, 0, 0), 1); cv2.putText(t, f"{s:g}", (x + 2, 18), 0, .4, (255, 0, 0), 1)
        for s in np.arange(np.ceil(win[2]), win[3]):
            y = int((win[3] - s) * ppm); cv2.line(t, (0, y), (8, y), (255, 0, 0), 1); cv2.putText(t, f"{s:g}", (10, y + 4), 0, .4, (255, 0, 0), 1)
    cv2.imwrite(sys.argv[2], np.vstack(tiles))
    np.savez_compressed(sys.argv[2] + ".npz", h=g["h"], fid=g["fid"], lab=lab, win=np.array(win), ppm=ppm)
    print("saved", sys.argv[2], paint.shape)
