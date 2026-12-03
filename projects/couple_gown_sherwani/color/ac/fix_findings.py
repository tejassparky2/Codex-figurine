"""Fix chosen autocheck findings in place on a part npz: the `from`-coloured piece (connected, same label) nearest the
finding's `at` takes the finding's `to`, if that piece is under --max-mm2.  Only findings RENDERED and judged real are
passed (couple round 3: groom eye-side slivers, hair tip on the collar, sliver by the ear; bride eye-corner sliver).
Buttons, earrings, necklace findings are designed and NOT passed.
usage: fix_findings.py part.npz report_autocheck.json out.npz --at x,y,z [--at ...] [--max-mm2 1.5]
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "scripts"))
import meshops  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("part"); ap.add_argument("report"); ap.add_argument("out")
ap.add_argument("--at", action="append", required=True)
ap.add_argument("--max-mm2", type=float, default=1.5)
a = ap.parse_args()
z = dict(np.load(a.part))
V, F = z["v"].astype(float), z["f"].astype(np.int64)
L = np.asarray(z["l"]).astype(np.int64)
_, area = meshops.face_normals_areas(V, F)
c = V[F].mean(1)
fa, fb, _ = meshops.face_adjacency(F, len(V))
same = L[fa] == L[fb]
_, comp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F),) * 2),
                               directed=False)
carea = np.bincount(comp, weights=area)
found = json.loads(Path(a.report).read_text())["rounds"][0]
for s in a.at:
    p = np.array([float(t) for t in s.split(",")])
    fnd = min(found, key=lambda f: np.linalg.norm(np.array(f["at"]) - p))
    if np.linalg.norm(np.array(fnd["at"]) - p) > 0.05:
        raise SystemExit(f"no finding at {s}")
    cand = np.flatnonzero(L == fnd["from"])
    j = cand[np.argmin(np.linalg.norm(c[cand] - p, axis=1))]
    pc = comp[j]
    if carea[pc] > a.max_mm2:
        print(f"{s}: piece {carea[pc]:.2f} mm2 > {a.max_mm2}: left alone")
        continue
    m = comp == pc
    L[m] = fnd["to"]
    print(f"{s}: {fnd['kind']} {fnd['from']}->{fnd['to']}, {m.sum()} faces, {carea[pc]:.2f} mm2")
z["l"] = L.astype(np.asarray(z["l"]).dtype)
np.savez(a.out, **z)
