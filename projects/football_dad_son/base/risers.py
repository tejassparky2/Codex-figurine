"""risers: base pads so EVERY foot / knee of the figure rests on the base (owner 2026-12-08, circled the dad's kneeling
back shoe floating above the base: "base should have space for each foot").

The figure prints as one piece; only its lowest points reach the plate (fig.py base cuts the pocket from those). Other
low parts (a kneeling back toe, a knee, a lifted shoe) hang above the base top. For every low geometry piece whose
lowest point is more than GAP_MIN above the base surface, a pad rises from inside the base to the piece's underside
(its lowest DEPTH mm when the gap is > 2 mm, else 1 mm; minus CLR clearance), shaped like that underside so the part seats and can be glued.

usage: risers.py job.yaml figure.npz out_dir --text L1 [L2 ...] --name NAME"""
import sys, json, argparse
from pathlib import Path
import numpy as np
import scipy.sparse as sp
from scipy import ndimage
from scipy.sparse.csgraph import connected_components
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
from pipeline import basekit as BK
import kit
import manifold3d as m3
from skimage import measure

LOW, GAP_MIN, DEPTH, CLR, CELL, ZB = 14.0, 0.3, 1.5, 0.15, 0.2, -0.6
INSET, MIN_AREA = 0.8, 30.0   # tall posts: pulled INSET mm inside the toe's outline (owner 2026-12-08 "Why its so wide": a
                              # 3 mm-deep footprint gave a 176 mm2 block as wide as the shoe), but keep >= MIN_AREA mm2 to glue

ap = argparse.ArgumentParser(); ap.add_argument("job"); ap.add_argument("figure"); ap.add_argument("out")
ap.add_argument("--text", nargs="*"); ap.add_argument("--name", required=True); g = ap.parse_args()
out = Path(g.out); out.mkdir(parents=True, exist_ok=True)
job = kit._job(g.job); spec = dict(job.get("base") or {})
if g.text:
    spec["text"] = g.text
z = np.load(g.figure); V = z["v"].astype(float); F = z["f"].astype(np.int64)
fit = BK.measure_fit(V, F); (out / "fit.json").write_text(json.dumps(fit))
built = BK.build(fit, spec); info = built["info"]; off = np.array(info["figure_offset_mm"])
Vb, Fb, Lb = built["base"]


def base_top(x, y):
    """highest base surface below the figure frame point (x, y), in the figure frame"""
    T = Vb[Fb] - off; A, B, C = T[:, 0], T[:, 1], T[:, 2]
    v0, v1 = C - A, B - A; p = np.array([x, y]) - A[:, :2]
    d00 = (v0[:, :2] ** 2).sum(1); d01 = (v0[:, :2] * v1[:, :2]).sum(1); d11 = (v1[:, :2] ** 2).sum(1)
    d20 = (p * v0[:, :2]).sum(1); d21 = (p * v1[:, :2]).sum(1); den = d00 * d11 - d01 ** 2
    ok = np.abs(den) > 1e-12; u = np.where(ok, (d11 * d20 - d01 * d21) / np.where(ok, den, 1), -1)
    v = np.where(ok, (d00 * d21 - d01 * d20) / np.where(ok, den, 1), -1)
    hit = ok & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9)
    return float((A[hit, 2] + u[hit] * v0[hit, 2] + v[hit] * v1[hit, 2]).max())


# low geometry pieces
Cf = V[F].mean(1); ids = np.flatnonzero(Cf[:, 2] < LOW); Fs = F[ids]
E = np.sort(np.concatenate([Fs[:, [0, 1]], Fs[:, [1, 2]], Fs[:, [2, 0]]]), 1); fid = np.tile(np.arange(len(ids)), 3)
o = np.lexsort((E[:, 1], E[:, 0])); E = E[o]; fid = fid[o]; s = (E[1:] == E[:-1]).all(1)
n, cc = connected_components(sp.coo_matrix((np.ones(s.sum()), (fid[:-1][s], fid[1:][s])), shape=(len(ids),) * 2), directed=False)
pads, report = [], []
rng = np.random.default_rng(0)
for k in range(n):
    m = ids[cc == k]
    if len(m) < 200:
        continue
    T = V[F[m]]; lo = T.reshape(-1, 3)[np.argmin(T[:, :, 2])]
    zmin = float(lo[2]); top0 = base_top(lo[0], lo[1]); gap = zmin - top0
    if gap <= GAP_MIN:
        report.append(dict(piece=int(k), lowest=np.round(lo, 2).tolist(), gap_mm=round(gap, 2), pad=False)); continue
    # underside heightfield of this piece: barycentric samples, min z per CELL
    w = rng.dirichlet([1, 1, 1], size=(len(m), 8)); P = np.einsum("fsk,fkd->fsd", w, T).reshape(-1, 3)
    depth = DEPTH if gap > 2.0 else 1.0            # small gaps: a shallow seat, not a cradle up the sides
    P = np.r_[P, T.reshape(-1, 3)]; P = P[P[:, 2] <= zmin + depth]
    x0, y0 = P[:, 0].min() - 2, P[:, 1].min() - 2
    nx, ny = int((P[:, 0].max() + 2 - x0) / CELL) + 1, int((P[:, 1].max() + 2 - y0) / CELL) + 1
    ix = ((P[:, 0] - x0) / CELL).astype(int); iy = ((P[:, 1] - y0) / CELL).astype(int)
    h = np.full((nx, ny), np.inf); np.minimum.at(h, (ix, iy), P[:, 2])
    mask = ndimage.binary_closing(np.isfinite(h), iterations=2)
    mask = ndimage.binary_fill_holes(mask)
    if gap > 2.0:                                  # tall post: inset under the toe, hidden from the sides
        for it in range(int(round(INSET / CELL)), 0, -1):
            er = ndimage.binary_erosion(mask, iterations=it)
            if er.sum() * CELL * CELL >= MIN_AREA:
                mask = er; break
    idx = ndimage.distance_transform_edt(~np.isfinite(h), return_distances=False, return_indices=True)
    hfill = h[idx[0], idx[1]]; hfill = ndimage.grey_erosion(hfill, size=(3, 3)) - CLR   # min filter: never above the surface
    sd = (ndimage.distance_transform_edt(mask) - ndimage.distance_transform_edt(~mask)) * CELL
    zs = np.arange(ZB - 2 * CELL, zmin + depth + 2 * CELL, CELL)
    Z = zs[None, None, :]
    fld = np.minimum(np.minimum(hfill[:, :, None] - Z, Z - ZB), sd[:, :, None])
    fld = np.pad(fld, 1, constant_values=-1)
    vv, ff, _, _ = measure.marching_cubes(fld, 0.0, spacing=(CELL, CELL, CELL))
    vv = vv - CELL + np.array([x0, y0, zs[0]])
    mesh = m3.Mesh(vert_properties=(vv + off).astype(np.float32), tri_verts=ff.astype(np.uint32))
    man = m3.Manifold(mesh)
    if man.volume() < 0 or man.status() != m3.Error.NoError:
        man = m3.Manifold(m3.Mesh(vert_properties=(vv + off).astype(np.float32), tri_verts=ff[:, ::-1].astype(np.uint32)))
    pads.append(man)
    report.append(dict(piece=int(k), lowest=np.round(lo, 2).tolist(), base_surface=round(top0, 2), gap_mm=round(gap, 2),
                       pad=True, pad_area_mm2=round(float(mask.sum() * CELL * CELL), 1),
                       pad_volume_mm3=round(float(man.volume()), 1), status=str(man.status())))
    print(f"pad under piece {k}: lowest {np.round(lo, 1)}, gap {gap:.2f} mm, area {mask.sum() * CELL * CELL:.1f} mm2, "
          f"vol {man.volume():.1f} mm3, {man.status()}")

base = m3.Manifold(m3.Mesh(vert_properties=Vb.astype(np.float32), tri_verts=Fb.astype(np.uint32)))
u = m3.Manifold.batch_boolean([base] + pads, m3.OpType.Add)
Vn, Fn, Ln = BK._mesh(u)
import meshops
info["checks"]["base"] = {"faces": int(len(Fn)), "open_edges": meshops.open_edge_count(Fn, len(Vn)),
                          "bodies": meshops.body_count(Fn, len(Vn)), "size_mm": np.round(np.ptp(Vn, 0), 2).tolist()}
info["risers"] = report
built["base"] = (Vn, Fn, Ln)
path = out / f"{g.name}-U1.3mf"
rb = BK.write_3mf(path, built, name=g.name)
np.savez(out / "assembled.npz", bv=Vn, bf=Fn, pv=built["plaque_installed"], pf=built["plaque"][1], pl=built["plaque"][2],
         fig_off=off)
(out / f"{g.name}.base.json").write_text(json.dumps(info, indent=1, default=str), encoding="utf-8")
print("base check", info["checks"]["base"], "read-back", rb["ok"], rb["faces"], rb["extent_mm"])
