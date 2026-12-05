"""Round 14 render helpers: close-up GPU renders of a labelled npz from any yaw / elevation."""
import json, math, sys
from pathlib import Path
import cv2, numpy as np
H = Path(__file__).resolve().parent
JOB = H.parents[1] / "color"; ROOT = H.parents[3]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
from pipeline import model as M
from pipeline.camera import Camera
from pipeline.render import Renderer
PAL = str(JOB / "palette.json")
HEX = M.read_palette(PAL)
HEADS = {"grandpa": (-64.0, -8, 124.0, 27), "grandma": (-24.0, -8, 112.0, 23), "dad": (13.0, -8, 127.0, 25),
         "girl": (8.5, -10, 68.0, 18), "mom": (61.0, -8, 116.0, 25), "boy": (44.5, -10, 81.0, 19)}
NAMES = ["grandpa", "grandma", "dad", "girl", "mom", "boy"]

def cam_at(p, half, yaw=0.0, elev=0.0, W=700, fov_deg=8):
    a = math.radians(yaw); e = math.radians(elev)
    d = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), -math.sin(e)])
    fov = math.radians(fov_deg); dist = half / math.tan(fov / 2)
    tgt = np.array(p, float); eye = tgt - d * (dist + 60)
    s = np.cross(d, [0, 0, 1.0]); s /= np.linalg.norm(s); u = np.cross(s, d)
    return Camera(eye.tolist(), d.tolist(), s.tolist(), u.tolist(), 2 * math.atan(half / (dist + 60)), W, W, near=dist * 0.3, far=dist * 3 + 400)

class Scene:
    def __init__(self, path=None, V=None, F=None, L=None):
        if path is not None:
            self.m = M.load(str(path), PAL)
        else:
            self.m = M.Model(np.asarray(V, np.float32), np.asarray(F, np.int32), np.asarray(L).astype(np.int16), HEX)
        self.R = Renderer(self.m, HEX)
    def shot(self, p, half, yaw=0, elev=0, W=700, lit=True):
        cam = cam_at(p, half, yaw, elev, W)
        return cv2.cvtColor(self.R.colour(cam, lit=lit), cv2.COLOR_RGB2BGR), cam
    def ids(self, p, half, yaw=0, elev=0, W=700):
        cam = cam_at(p, half, yaw, elev, W); return self.R.ids(cam), cam

def label(img, t):
    cv2.putText(img, t, (6, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 200), 2); return img

def grid(tiles, n):
    rows = []
    for i in range(0, len(tiles), n):
        r = tiles[i:i + n]
        while len(r) < n: r.append(np.full_like(tiles[0], 255))
        rows.append(np.concatenate(r, 1))
    return np.concatenate(rows, 0)

if __name__ == "__main__":
    # python rt.py model.npz out_prefix heads|circles [ids]
    sc = Scene(sys.argv[1]); out = sys.argv[2]; what = sys.argv[3]
    if what == "heads":
        for nm, (x, y, z, hf) in HEADS.items():
            tiles = [label(sc.shot((x, y, z), hf, yaw, 0, 900)[0], f"{nm} {yaw}") for yaw in (-40, 0, 40)]
            cv2.imwrite(f"{out}_{nm}.jpg", grid(tiles, 3), [cv2.IMWRITE_JPEG_QUALITY, 90])
    elif what == "circles":
        rnd = int(sys.argv[4]); cj = sys.argv[5] if len(sys.argv) > 5 else str(JOB / "color" / "circles.json")
        fx = [f for f in json.loads(Path(cj).read_text())["fixtures"] if f.get("round") == rnd]
        for f in fx:
            half = max(3.0, f["radius"] * 2.0)
            img, cam = sc.shot(f["at"], half, 0, 0, 800)
            c = cam.project([f["at"]])[0]; rpx = int(f["radius"] / cam.mm_per_px(c[2]))
            cv2.circle(img, (int(c[0]), int(c[1])), rpx, (0, 0, 255), 1); label(img, f["id"])
            cv2.imwrite(f"{out}_{f['id']}.jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 90])
