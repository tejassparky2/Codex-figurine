"""Assembly SIMULATION on the real print files (models/parts/Family70-*-U1.3mf) and the base with shoe pockets.
1. Each print file is moved back from its plate place (placement.json offset; no rotation) and compared with the part
   it was exported from.
2. Each glue step is played as a straight slide, the moving piece stepped toward its final place; at every step the
   overlap volume with the pieces already there is measured (manifold3d boolean, the true solids).
3. Each glued group (and grandpa) is lowered straight down into the base pockets, overlap with the base at every step.
4. Final state: overlap of every pair, and whether each piece / group stands by itself (centre of mass over its feet).
usage: python sim_assembly.py [--json out.json]
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import manifold3d as mf
from scipy.spatial import ConvexHull, cKDTree
from matplotlib.path import Path as MPath

H = Path(__file__).resolve().parents[1]
JOB = H.parent
sys.path.insert(0, str(JOB.parents[1] / "scripts"))
import mesh3mf  # noqa: E402

NAMES = ["grandpa", "grandma", "dad", "girl", "mom", "boy"]
t0 = time.time()
P, M, report = {}, {}, {"files": {}, "steps": [], "base": [], "final": {}, "stand": {}}
for n in NAMES:
    f = JOB / "models" / "parts" / f"Family70-{n.capitalize()}-U1.3mf"
    pl = json.load(open(str(f) + ".placement.json"))
    tm = mesh3mf.read_3mf(f)
    V = np.vstack([np.asarray(m.vertices, float) for m in tm.meshes])
    F = np.vstack([np.asarray(m.triangles, np.int64) for m in tm.meshes])
    V = V - np.array(pl["offset"])
    z = np.load(H / "parts" / f"{n}.npz")
    Vp = z["v"].astype(float)
    if V.shape == Vp.shape:
        dev = float(np.abs(V - Vp).max())
    else:
        dev = float(cKDTree(Vp).query(V)[0].max())
    man = mf.Manifold(mf.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32)))
    P[n] = (V, F)
    M[n] = man
    report["files"][n] = dict(file=f.name, tilt_x=pl["tilt_x"], faces=len(F), max_dev_from_part_mm=round(dev, 4),
                              manifold=str(man.status()), volume_mm3=round(man.volume(), 1))
    print(f"{n:8s} {f.name}: tilt {pl['tilt_x']} deg, back from plate -> differs from the part by {dev:.4f} mm, "
          f"solid {man.status()}, {man.volume():.0f} mm3  ({time.time() - t0:.0f} s)", flush=True)


def union(names, shift=(0, 0, 0)):
    return mf.Manifold.batch_boolean([M[n].translate(list(shift)) for n in names], mf.OpType.Add)


def overlap(A, B):
    return (A ^ B).volume()


T = [20, 12, 8, 6, 4, 3, 2, 1.5, 1.0, 0.75, 0.5, 0.25, 0.0]
STEPS = [("girl slides into dad", ["girl"], ["dad"], (0.50, 0.86, -0.10)),
         ("dad + girl (glued) slide into grandma", ["dad", "girl"], ["grandma"], (-0.84, 0.38, 0.40)),
         ("boy slides in under mom's hand", ["boy"], ["mom"], (0.81, 0.51, -0.29))]
for title, mov, fix, d in STEPS:
    d = np.array(d) / np.linalg.norm(d)
    A = union(fix)
    rows = []
    for t in T:
        v = overlap(A, union(mov, -t * d))
        rows.append((t, v))
    worst = max(rows, key=lambda r: r[1])
    report["steps"].append(dict(step=title, direction=d.round(3).tolist(), overlap_mm3_by_distance=rows,
                                worst_mm3=round(worst[1], 4), worst_at_mm=worst[0]))
    print(f"{title}: direction {d.round(2)}; overlap along the path (mm3): " +
          ", ".join(f"{t:g}mm:{v:.3f}" for t, v in rows) + f"  ({time.time() - t0:.0f} s)", flush=True)

# base: parts move by fig_off into base coordinates
B = np.load(JOB / "base" / "out" / "assembled.npz")
base = mf.Manifold(mf.Mesh(vert_properties=B["bv"].astype(np.float32), tri_verts=B["bf"].astype(np.uint32)))
off = B["fig_off"].astype(float)
GROUPS = [("grandpa", ["grandpa"]), ("grandma + dad + girl", ["grandma", "dad", "girl"]), ("mom + boy", ["mom", "boy"])]
for title, g in GROUPS:
    rows = []
    for h in (3.0, 1.5, 1.0, 0.8, 0.6, 0.4, 0.2, 0.1, 0.0):
        rows.append((h, overlap(base, union(g, off + np.array([0, 0, h])))))
    worst = max(rows, key=lambda r: r[1])
    report["base"].append(dict(group=title, overlap_mm3_by_height=rows, worst_mm3=round(worst[1], 4)))
    print(f"lower {title} into its pockets: overlap with the base (mm3): " +
          ", ".join(f"{h:g}mm:{v:.3f}" for h, v in rows) + f"  ({time.time() - t0:.0f} s)", flush=True)

# final state: every pair
for i, a in enumerate(NAMES):
    for b in NAMES[i + 1:]:
        v = overlap(M[a], M[b])
        if v > 0:
            report["final"][f"{a}-{b}"] = round(v, 4)
print("final overlaps between people (mm3, 0 = none):", report["final"] or "none", flush=True)


def com(V, F):
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    vol = np.einsum("ij,ij->i", a, np.cross(b, c)) / 6
    return ((a + b + c) / 4 * vol[:, None]).sum(0) / vol.sum(), vol.sum()


def stands(names):
    cs, vs, feet = [], [], []
    for n in names:
        V, F = P[n]
        c, v = com(V, F)
        cs.append(c); vs.append(v)
        feet.append(V[V[:, 2] < 0.05][:, :2])
    c = (np.array(cs) * np.array(vs)[:, None]).sum(0) / sum(vs)
    ft = np.vstack(feet)
    hull = ft[ConvexHull(ft).vertices]
    inside = MPath(hull).contains_point(c[:2])
    # margin: distance from the centre of mass to the hull edge
    e = np.r_[hull, hull[:1]]
    dd = min(np.abs(np.cross(e[k + 1] - e[k], c[:2] - e[k])) / np.linalg.norm(e[k + 1] - e[k]) for k in range(len(hull)))
    return bool(inside), float(dd), c


for title, g in [("grandpa", ["grandpa"]), ("grandma", ["grandma"]), ("dad", ["dad"]), ("girl", ["girl"]),
                 ("mom", ["mom"]), ("boy", ["boy"]), ("grandma + dad + girl", ["grandma", "dad", "girl"]),
                 ("mom + boy", ["mom", "boy"])]:
    ok, dd, c = stands(g)
    report["stand"][title] = dict(stands=ok, margin_mm=round(dd, 1), com=[round(float(x), 1) for x in c])
    print(f"{title:22s} stands by itself: {'YES' if ok else 'NO'} (centre of mass {'inside' if ok else 'outside'} its "
          f"feet by {dd:.1f} mm, at height {c[2]:.0f} mm)", flush=True)
if "--json" in sys.argv:
    json.dump(report, open(sys.argv[sys.argv.index("--json") + 1], "w"), indent=1)
print(f"done in {time.time() - t0:.0f} s")
