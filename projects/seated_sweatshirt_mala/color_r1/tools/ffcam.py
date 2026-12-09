"""face-frame cameras (r1b): look at a head along -normal with screen-right = frame 'right', screen-up = frame 'up',
narrow fov (near-ortho), optionally with a set of faces hidden (his glasses).  Used for design + checks."""
import math, sys, json
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(H))
import rv
from pipeline.camera import Camera

FR = json.load(open(H / "work/frames.json"))


def frame(name):
    f = FR[name]
    return tuple(np.asarray(f[k], float) for k in ("origin", "right", "up", "normal")) + (float(f["interocular_mm"]),)


def cam(o, eu, ev, en, ab=(0.0, 0.0), half=6.0, W=600, yaw=0.0, elev=0.0, fov_deg=4.0):
    """camera at face-frame point (a, b) on the plane through o; yaw/elev rotate about the frame's up/right axes."""
    tgt = o + ab[0] * eu + ab[1] * ev
    ya, el = math.radians(yaw), math.radians(elev)
    # view direction: from the front (-en), turned yaw about ev (positive = camera to the frame's right) and elev about eu
    d = -en * math.cos(ya) * math.cos(el) - eu * math.sin(ya) * math.cos(el) - ev * math.sin(el)
    d /= np.linalg.norm(d)
    s = np.cross(d, ev); s /= np.linalg.norm(s); u = np.cross(s, d)
    fov = math.radians(fov_deg); dist = half / math.tan(fov / 2)
    eye = tgt - d * dist
    return Camera(eye.tolist(), d.tolist(), s.tolist(), u.tolist(), fov, W, W, near=dist * 0.5, far=dist * 1.5)


def shot(look, c, mode="flat", ss=3):
    with look.R.ctx:
        look.R.tex.use(0)
        if mode == "grey":
            keep = look.L.copy(); look.set_labels(np.full(len(keep), rv.GREY, np.int16))
            img = look.R.colour(c, lit=True, ss=ss); look.set_labels(keep)
        else:
            img = look.R.colour(c, lit=(mode == "lit"), ss=ss)
    from PIL import Image
    return Image.fromarray(img)


def ids(look, c):
    with look.R.ctx:
        return look.R.ids(c)
