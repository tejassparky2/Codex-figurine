"""couple_bust_glasses_saree copy of couple_green_saree/color_v8/rv.py (palette edited only).\ncolor_r1 render helpers (from couple r8 rt.py / look.py): close-up GPU renders of labelled meshes at any yaw /
elevation, flat filament colours, grey sculpt, sheets.  Labels = JOB.yaml order:
0 skin 1 black 2 white 3 gold 4 green 5 red; extra 6 grey (sculpt), 7 blue, 8 magenta, 9 cyan, 10 orange (debug).
yaw 0 looks along +y (front); yaw +35 puts the camera on the screen-left side of the figure (the figure's right)."""
import math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
H = Path(__file__).resolve().parent
ROOT = H.parents[3]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
from pipeline import model as M
from pipeline.camera import Camera
from pipeline.render import Renderer

HEX3MF = ["#E6BAA8", "#0E0E10", "#FFFFFF", "#8D4931", "#854C83", "#D67842", "#EFC13A", "#BB1D11"]
HEXPV = ["#DEA485", "#141416", "#F4F4F4", "#8D4931", "#854C83", "#D67842", "#D4AF37", "#BB1D11", "#B9B9B9",
         "#2050E0", "#E020E0", "#20D0D0"]
NAMES = ["skin", "black", "white", "brown", "purple", "orange", "gold", "red"]
GREY = 8
ROUGH2JOB = np.array([2, 4, 3, 5, 0, 1], np.int16)     # rough.npz (0 white 1 green 2 gold 3 red 4 skin 5 black)


def cam_at(p, half, yaw=0.0, elev=0.0, W=700, Hh=None, fov_deg=8):
    a = math.radians(yaw); e = math.radians(elev)
    d = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), -math.sin(e)])
    fov = math.radians(fov_deg); dist = half / math.tan(fov / 2)
    tgt = np.array(p, float); eye = tgt - d * (dist + 80)
    s = np.cross(d, [0, 0, 1.0]); s /= np.linalg.norm(s); u = np.cross(s, d)
    Hh = Hh or W
    return Camera(eye.tolist(), d.tolist(), s.tolist(), u.tolist(), 2 * math.atan(half / (dist + 80)), W, Hh,
                  near=max(dist * 0.3, 1), far=dist * 3 + 600)


class Look:
    def __init__(self, V, F, L, hexes=HEXPV):
        self.V = np.asarray(V, np.float32); self.F = np.asarray(F, np.int32)
        self.L = np.asarray(L).astype(np.int16)
        self.m = M.Model(self.V, self.F, self.L, list(hexes))
        self.R = Renderer(self.m, list(hexes))

    def set_labels(self, L):
        L = np.asarray(L).astype(np.int16); self.L = L
        nf = len(L); rows = (nf + self.R.texw - 1) // self.R.texw
        lab = np.zeros(rows * self.R.texw, np.uint8); lab[:nf] = np.clip(L, 0, 31)
        with self.R.ctx:
            self.R.tex.write(lab.tobytes())

    def shot(self, p, half, yaw=0, elev=0, W=500, mode="flat", Hh=None, ss=3):
        cam = cam_at(p, half, yaw, elev, W, Hh)
        with self.R.ctx:
            self.R.tex.use(0)
            if mode == "grey":
                keep = self.L.copy(); self.set_labels(np.full(len(keep), GREY, np.int16))
                img = self.R.colour(cam, lit=True, ss=ss); self.set_labels(keep)
            else:
                img = self.R.colour(cam, lit=(mode == "lit"), ss=ss)
        return Image.fromarray(img), cam

    def ids(self, p, half, yaw=0, elev=0, W=500, Hh=None):
        cam = cam_at(p, half, yaw, elev, W, Hh)
        with self.R.ctx:
            return self.R.ids(cam), cam


def label(img, t):
    d = ImageDraw.Draw(img); d.rectangle((0, 0, 8 + 7 * len(t), 16), fill=(255, 255, 255)); d.text((4, 3), t, fill=(200, 0, 0))
    return img


def grid(tiles, n, bg=255):
    w, h = tiles[0].size
    rows = (len(tiles) + n - 1) // n
    out = Image.new("RGB", (w * n, h * rows), (bg, bg, bg))
    for i, t in enumerate(tiles):
        out.paste(t, ((i % n) * w, (i // n) * h))
    return out


YAWS = (0, -35, 35, -60, 60, -90, 90, 180)


def sheet(look, p, half, yaws=YAWS, elev=0, W=300, modes=("grey", "lit", "flat"), title=""):
    tiles = []
    for mode in modes:
        for y in yaws:
            im, _ = look.shot(p, half, y, elev, W, mode=mode)
            tiles.append(label(im, f"{title}{mode} y{int(y)}"))
    return grid(tiles, len(yaws))


def turnaround(look, yaws=(0, 90, 180, 270), W=520, Hh=1000, mode="flat", centre=None, half=None, title=""):
    """Full-figure views (one locked lens).  yaw 90 = camera on the screen-left (figure's right side)."""
    V = look.V
    if centre is None:
        lo, hi = V.min(0), V.max(0); centre = (lo + hi) / 2
    if half is None:
        half = float(V[:, 2].max() - V[:, 2].min()) / 2 * 1.03
    tiles = []
    for y in yaws:
        im, _ = look.shot(centre, half, y, 0, W, mode=mode, Hh=Hh)
        tiles.append(label(im, f"{title}y{int(y)}"))
    return grid(tiles, len(tiles))
