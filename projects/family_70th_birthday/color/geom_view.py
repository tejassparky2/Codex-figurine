"""Family 70th diagnostic: the face GEOMETRY seen from the front (exact embree ray hits), per head:
shaded relief | top-hat relief (features standing proud of the face) | current face design.
out: ../renders/geom_<name>.png, views/geo_<p>.npz (Y depth, face id, normal y) at PPM px/mm
"""
import sys
from pathlib import Path

import numpy as np
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh
from PIL import Image
from scipy import ndimage as ndi

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import face_design as FD  # noqa: E402

PPM = FD.PPM


def front_hits(V, F, x0, x1, z0, z1, ppm=PPM):
    c = V[F].mean(1)
    near = (c[:, 0] > x0 - 2) & (c[:, 0] < x1 + 2) & (c[:, 2] > z0 - 2) & (c[:, 2] < z1 + 2)
    idx = np.flatnonzero(near)
    sc = rtcs.EmbreeScene(); TriangleMesh(sc, V[F[idx]].astype(np.float32))
    nr, nc = int(round((z1 - z0) * ppm)), int(round((x1 - x0) * ppm))
    xs = x0 + (np.arange(nc) + 0.5) / ppm
    zs = z1 - (np.arange(nr) + 0.5) / ppm
    X, Z = np.meshgrid(xs, zs)
    org = np.stack([X.ravel(), np.full(X.size, -300.0), Z.ravel()], 1).astype(np.float32)
    d = np.tile(np.array([0, 1, 0], np.float32), (len(org), 1))
    r = sc.run(org, d, output=1)
    hit = r["primID"] >= 0
    fid = np.where(hit, idx[np.maximum(r["primID"], 0)], -1).reshape(nr, nc)
    Y = np.where(hit, -300.0 + r["tfar"], np.nan).reshape(nr, nc)
    return fid, Y


if __name__ == "__main__":
    z = np.load(H / "printable.npz"); V, F = z["v"].astype(float), z["f"].astype(np.int64)
    e1 = V[F[:, 1]] - V[F[:, 0]]; e2 = V[F[:, 2]] - V[F[:, 0]]
    n = np.cross(e1, e2); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    person = np.load(H / "person.npy").astype(int)
    D = np.load(H / "views" / "face_cls.npy")
    pal = np.array([[222, 164, 133], [20, 20, 20], [244, 244, 242], [127, 178, 229], [160, 160, 160], [59, 34, 22],
                    [200, 32, 44], [217, 165, 32], [196, 154, 108], [240, 140, 170]], np.uint8)
    which = [int(a) for a in sys.argv[1:]] or list(FD.HEADS)
    for p in which:
        x0, x1, z0, z1 = FD.HEADS[p]
        fid, Y = front_hits(V, F, x0, x1, z0, z1)
        ok = fid >= 0
        R = ok & (person[np.maximum(fid, 0)] == p)
        nn = n[np.maximum(fid, 0)]
        light = np.array([-0.35, -0.8, 0.5]); light /= np.linalg.norm(light)
        sh = np.clip((nn @ light), 0, 1) * 0.85 + 0.15
        img1 = np.where(R[..., None], (sh[..., None] * 255), 255).astype(np.uint8).repeat(3, 2)
        hgt = np.where(ok, -Y, np.nanmin(-Y[ok]) - 5).astype(np.float32)
        k = int(2.5 * PPM) | 1
        yy, xx = np.mgrid[-(k // 2):k // 2 + 1, -(k // 2):k // 2 + 1]
        disk = (yy ** 2 + xx ** 2) <= (k // 2) ** 2
        top = hgt - ndi.grey_opening(hgt, footprint=disk)
        rel = np.clip(top / 1.5, 0, 1)
        img2 = np.where(R[..., None], (255 * (1 - rel))[..., None], 255).astype(np.uint8).repeat(3, 2)
        r0, r1, c0, c1 = FD.px(x0, x1, z0, z1)
        d = D[r0:r1, c0:c1]
        img3 = np.full(d.shape + (3,), 255, np.uint8); img3[d >= 0] = pal[d[d >= 0]]
        hh = min(img1.shape[0], img3.shape[0]); ww = min(img1.shape[1], img3.shape[1])
        sheet = np.concatenate([img1[:hh, :ww], img2[:hh, :ww], img3[:hh, :ww]], 1)
        im = Image.fromarray(sheet)
        im = im.resize((im.width // 2, im.height // 2), Image.LANCZOS)
        im.save(H.parent / "renders" / f"geom_{FD.NAMES[p]}.png")
        np.savez_compressed(H / "views" / f"geo_{p}.npz", fid=fid, Y=Y, top=top)
        print(p, FD.NAMES[p], sheet.shape, flush=True)
