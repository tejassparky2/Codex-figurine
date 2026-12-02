"""Review sheets: every person alone (neighbours hidden), 8 yaw angles + a high and a low view, flat filament colours
with soft light; and a head-only sheet at the same angles.  For Opus's own all-angle check before anything is sent.
usage: python turnaround.py model.npz|parts_dir out_dir [--people 0,1,2] [--px 520]   (parts_dir: parts/<name>.npz)
out:   out_dir/<name>_body.jpg, out_dir/<name>_head.jpg
"""
import math
import sys
from pathlib import Path

import cv2
import numpy as np

H = Path(__file__).resolve().parents[1]
ROOT = H.parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(H))
from pipeline import model as M  # noqa: E402
from pipeline.camera import Camera  # noqa: E402
from pipeline.render import Renderer  # noqa: E402

NAMES = ["grandpa", "grandma", "dad", "girl", "mom", "boy"]
NECK = {0: 100.0, 1: 92.0, 2: 104.0, 3: 52.0, 4: 92.0, 5: 64.0}
VIEWS = [(0, 0), (45, 0), (90, 0), (135, 0), (180, 0), (-135, 0), (-90, 0), (-45, 0), (0, 40), (0, -35)]


def cam_for(P, yaw, pitch, px):
    a, e = math.radians(yaw), math.radians(pitch)
    d = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), -math.sin(e)])   # view direction
    cen = (P.min(0) + P.max(0)) / 2
    s = np.cross(d, [0, 0, 1.0])
    if np.linalg.norm(s) < 1e-6:
        s = np.array([1.0, 0, 0])
    s /= np.linalg.norm(s)
    u = np.cross(s, d)
    q = P - cen
    half = max(np.abs(q @ s).max(), np.abs(q @ u).max()) * 1.06
    fov = math.radians(10)
    dist = half / math.tan(fov / 2)
    depth = float(np.abs(q @ d).max())
    eye = cen - d * (dist + depth + 5)
    return Camera(eye.tolist(), d.tolist(), s.tolist(), u.tolist(), fov, px, px, near=dist * 0.3,
                  far=dist * 3 + 4 * depth + 50)


def main():
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    args = sys.argv[3:]
    people = [int(x) for x in args[args.index("--people") + 1].split(",")] if "--people" in args else range(6)
    px = int(args[args.index("--px") + 1]) if "--px" in args else 520
    hexes = M.read_palette(str(H / "palette.json"))
    if src.is_dir():                      # the print parts: src/<name>.npz (closed bodies, what gets printed)
        Vs, Fs, Ls, Ps, off = [], [], [], [], 0
        for p in people:
            zp = np.load(src / f"{NAMES[p]}.npz")
            Vs.append(np.asarray(zp["v"], np.float32)); Fs.append(np.asarray(zp["f"], np.int64) + off)
            Ls.append(np.asarray(zp["l"]).astype(np.int16)); Ps.append(np.full(len(zp["f"]), p)); off += len(zp["v"])
        V, F, L, person = np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Ls), np.concatenate(Ps)
    else:
        z = np.load(src)
        V = np.asarray(z["v"], np.float32)
        F = np.asarray(z["f"], np.int64)
        L = np.asarray(z["l"]).astype(np.int16)
        person = np.load(H / "person.npy").astype(int)[np.asarray(z["parent"])]
    cen = V[F].mean(1)
    for p in people:
        sel = person == p
        Fi = F[sel]
        u, inv = np.unique(Fi, return_inverse=True)
        sub = M.Model(V[u], inv.reshape(-1, 3).astype(np.int32), L[sel], hexes, None, None, "")
        R = Renderer(sub, hexes)
        # the head sheet renders the WHOLE person framed on the head (cropping the mesh at the neck let the camera see
        # inside the head from below: a false "black patch under the chin", 2026-12-02)
        head_pts = sub.V[sub.V[:, 2] > NECK[p] - 4].astype(float)
        for part, pts in (("body", sub.V.astype(float)), ("head", head_pts)):
            tiles = []
            for yaw, pitch in VIEWS:
                cam = cam_for(pts, yaw, pitch, px)
                img = cv2.cvtColor(R.colour(cam, lit=True), cv2.COLOR_RGB2BGR)
                cv2.putText(img, f"{yaw:+d} / {pitch:+d}", (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (60, 60, 60), 1)
                tiles.append(img)
            sheet = np.concatenate([np.concatenate(tiles[:5], 1), np.concatenate(tiles[5:], 1)], 0)
            cv2.imwrite(str(out / f"{NAMES[p]}_{part}.jpg"), sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])
        R.ctx.release()
        print("done", NAMES[p])


if __name__ == "__main__":
    main()
