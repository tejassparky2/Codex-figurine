"""Round 6 viewer: close-up GPU renders of a part npz (or arrays) next to the grey sculpt, from any yaw.
    python look.py part.npz out.jpg X Y Z HALF [yaws=0,-35,35] [elev=0] [W=500] [rows=lit,flat,grey]
yaw 0 looks along +y (front); yaw +35 puts the camera on the screen-left side of the figure."""
import sys, math
import cv2, numpy as np
import rt
from pipeline import model as M
from pipeline.render import Renderer

HEXG = list(rt.HEX) + ["#B9B9B9"]
GREY = len(rt.HEX)


class Look:
    def __init__(self, V, F, L):
        self.V = np.asarray(V, np.float32); self.F = np.asarray(F, np.int32)
        self.m = M.Model(self.V, self.F, np.asarray(L).astype(np.int16), HEXG)
        self.R = Renderer(self.m, HEXG)
        self.L = np.asarray(L).astype(np.int16)

    def set_labels(self, L):
        L = np.asarray(L).astype(np.int16); self.L = L
        nf = len(L); rows = (nf + self.R.texw - 1) // self.R.texw
        lab = np.zeros(rows * self.R.texw, np.uint8); lab[:nf] = np.clip(L, 0, 31)
        with self.R.ctx:
            self.R.tex.write(lab.tobytes())

    def shot(self, p, half, yaw=0, elev=0, W=500, mode="lit"):
        cam = rt.cam_at(p, half, yaw, elev, W)
        with self.R.ctx:
            self.R.tex.use(0)
            if mode == "grey":
                keep = self.L.copy(); self.set_labels(np.full(len(keep), GREY, np.int16))
                img = self.R.colour(cam, lit=True); self.set_labels(keep)
            else:
                img = self.R.colour(cam, lit=(mode == "lit"))
        return cv2.cvtColor(img, cv2.COLOR_RGB2BGR), cam

    def ids(self, p, half, yaw=0, elev=0, W=500):
        cam = rt.cam_at(p, half, yaw, elev, W)
        with self.R.ctx:
            return self.R.ids(cam), cam


def label(img, t, col=(0, 0, 200)):
    cv2.putText(img, t, (6, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.55, col, 2); return img


def panel(looks, p, half, yaws=(0, -35, 35), elev=0, W=420, rows=None, title=""):
    """looks: list of (name, Look, mode) rows; columns = yaws."""
    out = []
    for nm, lk, mode in looks:
        out.append(np.concatenate([label(lk.shot(p, half, y, elev, W, mode)[0], f"{title} {nm} y{y}") for y in yaws], 1))
    return np.concatenate(out, 0)


def load(path):
    z = np.load(path); return z["v"], z["f"], z["l"]


if __name__ == "__main__":
    a = sys.argv; V, F, L = load(a[1]); p = [float(x) for x in a[3:6]]; half = float(a[6])
    yaws = [float(x) for x in a[7].split(",")] if len(a) > 7 else [0, -35, 35]
    elev = float(a[8]) if len(a) > 8 else 0; W = int(a[9]) if len(a) > 9 else 420
    modes = a[10].split(",") if len(a) > 10 else ["lit", "flat", "grey"]
    lk = Look(V, F, L)
    img = panel([(m, lk, m) for m in modes], p, half, yaws, elev, W)
    cv2.imwrite(a[2], img, [cv2.IMWRITE_JPEG_QUALITY, 88])
