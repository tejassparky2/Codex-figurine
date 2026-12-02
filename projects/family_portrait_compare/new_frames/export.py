"""Lay the new glasses face-down for printing, check them, and write the print files.

For each pair: rotate so the flat front lies on the plate (z = 0) with the temple arms standing up, decimate the
marching-cubes mesh (pymeshlab, topology preserved), and report: size, watertight / manifold, flat contact area,
downward-facing (overhang) area that would need support, and wall thickness (strength_check).
Writes <out>/Family-00025-new-glasses-<dad|mom>.3mf, <out>/Family-00025-new-glasses-both.3mf (both on one plate),
one STL each, and <out>/export_report.json.
usage: python export.py <out_dir>
"""
import json
import sys
from pathlib import Path

import numpy as np

H = Path(__file__).resolve().parent
ROOT = H.parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import mesh3mf  # noqa: E402
import strength_check  # noqa: E402

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
BLACK = "#0E0E10"
TARGET_FACES = 400_000


def decimate(V, F):
    import pymeshlab
    ms = pymeshlab.MeshSet()
    ms.add_mesh(pymeshlab.Mesh(V, F))
    ms.meshing_decimation_quadric_edge_collapse(targetfacenum=TARGET_FACES, preservetopology=True, preservenormal=True,
                                                qualitythr=0.5, planarquadric=True, optimalplacement=True)
    m = ms.current_mesh()
    V2, F2 = m.vertex_matrix().astype(np.float64), m.face_matrix().astype(np.int64)
    # keep the one real body (marching cubes can leave a few empty void bubbles of ~0 mm3)
    import manifold3d as mf
    parts = mf.Manifold(mf.Mesh(vert_properties=V2.astype(np.float32), tri_verts=F2.astype(np.uint32))).decompose()
    big = max(parts, key=lambda q: q.volume()).to_mesh()
    return np.asarray(big.vert_properties)[:, :3].astype(np.float64), np.asarray(big.tri_verts).astype(np.int64)


def check(V, F):
    import manifold3d as mf
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    _, cnt = np.unique(e, axis=0, return_counts=True)
    man = mf.Manifold(mf.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32)))
    nrm = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    area = np.linalg.norm(nrm, axis=1) / 2
    nz = nrm[:, 2] / (2 * area + 1e-12)
    zc = V[F].mean(1)[:, 2]
    flat = (nz < -0.98) & (zc < 0.05)
    over = (nz < -0.71) & (zc > 0.3)          # faces looking down steeper than 45 degrees, above the first layer
    return {"open_edges": int((cnt == 1).sum()), "nonmanifold_edges": int((cnt > 2).sum()),
            "manifold_status": str(man.status()), "bodies": int(len(man.decompose())), "genus": int(man.genus()),
            "volume_mm3": round(float(man.volume()), 1), "faces": int(len(F)),
            "size_mm": [round(float(x), 2) for x in np.ptp(V, 0)],
            "flat_contact_mm2": round(float(area[flat].sum()), 1),
            "overhang_over45_mm2": round(float(area[over].sum()), 2)}


objs, rep = {}, {}
for name in ("dad", "mom"):
    n = np.load(H / f"new_{name}.npz")
    V, F, fn = n["v"].astype(np.float64), n["f"].astype(np.int64), n["front_n"].astype(np.float64)
    m = np.load(H / f"masks2_{name}.npz")
    ez = -fn / np.linalg.norm(fn)                            # up = from the front face toward the back
    ex = m["r"] - (m["r"] @ ez) * ez
    ex /= np.linalg.norm(ex)
    ey = np.cross(ez, ex)
    P = np.c_[V @ ex, V @ ey, V @ ez]
    P[:, 2] -= P[:, 2].min()
    P[:, :2] -= (P[:, :2].min(0) + P[:, :2].max(0)) / 2
    Pd, Fd = decimate(P, F)
    Pd[:, 2] -= Pd[:, 2].min()
    info = check(Pd, Fd)
    th = strength_check.thickness(Pd, Fd, max_t=2.5, log=lambda *a, **k: None)
    a = np.linalg.norm(np.cross(Pd[Fd[:, 1]] - Pd[Fd[:, 0]], Pd[Fd[:, 2]] - Pd[Fd[:, 0]]), axis=1) / 2
    info["thickness_mm"] = {"area_under_0.8": round(float(a[th < 0.8].sum()), 2),
                            "area_under_1.2": round(float(a[th < 1.2].sum()), 2),
                            "p1": round(float(np.percentile(th, 1)), 2), "median": round(float(np.median(th)), 2)}
    info["decimated_from_faces"] = int(len(F))
    rep[name] = info
    objs[name] = (Pd, Fd)
    print(name, json.dumps(info))
    mesh3mf.write_bambu_project(out / f"Family-00025-new-glasses-{name}.3mf",
                                [(Pd + np.array([135.0, 135.0, 0]), Fd, None)], [BLACK], name=f"glasses-{name}")
    tri = Pd[Fd].astype(np.float32)
    nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
    rec = np.zeros(len(Fd), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"], rec["v"] = nrm, tri
    with open(out / f"Family-00025-new-glasses-{name}.stl", "wb") as fh:
        fh.write(b"new glasses".ljust(80, b" "))
        fh.write(np.uint32(len(Fd)).tobytes())
        fh.write(rec.tobytes())
# both on one plate, side by side with 8 mm between them
wd = np.ptp(objs["dad"][0][:, 0])
wm = np.ptp(objs["mom"][0][:, 0])
gap = 8.0
xd = 135.0 - (wd + gap + wm) / 2 + wd / 2
xm = xd + wd / 2 + gap + wm / 2
mesh3mf.write_bambu_project(out / "Family-00025-new-glasses-both.3mf",
                            [(objs["dad"][0] + np.array([xd, 135.0, 0]), objs["dad"][1], None),
                             (objs["mom"][0] + np.array([xm, 135.0, 0]), objs["mom"][1], None)],
                            [BLACK], name="glasses")
json.dump(rep, open(out / "export_report.json", "w"), indent=1)
print("wrote", out)
