"""Family 70th: lock the specs' colour to the glasses OBJECT, exactly as on the 3-person family #00025
(Codex-figurine claude works/family-00025-r5/tools/frames.py; Gemini lesson: lock thin parts by shape, not texture).
Runs on the printable labels BEFORE the eyes, mode filter and contour split (finalize_labels.py calls lock()):
  a frame is thin - a ray from a face centroid along its inward normal exits the part within THIN mm; the head is
  many mm thick.  Inside each glasses box (temples to the ears):
    thin faces within NEAR mm of the existing frame colour (ONE step, no growing: ears and eyelids are thin too)
    and coloured skin or frame -> frame colour;
    frame-coloured faces that are NOT thin and lie below the frame's middle line -> skin (texture shadow under the rims).
A first try that grew the frame six times over thin faces on the finished mesh painted the lower eyelids black.
"""
import sys
from pathlib import Path

import numpy as np
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh
from scipy.spatial import cKDTree

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[2] / "scripts"))
import meshops  # noqa: E402

SKIN, BLACK, LBLUE = 0, 1, 3
THIN, NEAR = 4.0, 0.8
# person: (x0, x1, z0, z1, y0, y1, frame colour, middle z)
BOX = {0: (-88.0, -40.0, 110.0, 124.0, -30.0, 6.0, BLACK, 116.5),
       1: (-44.0, -3.0, 100.0, 114.0, -26.0, 8.0, BLACK, 106.8),
       5: (29.0, 58.0, 72.0, 82.0, -30.0, 2.0, LBLUE, 77.0)}


def lock(V, F, lab, person, body):
    nrm, area = meshops.face_normals_areas(V, F)
    c = V[F].mean(1)
    lab = lab.copy()
    for p, (x0, x1, z0, z1, y0, y1, fc, zmid) in BOX.items():
        b = int(np.bincount(body[person == p]).argmax())
        scene = rtcs.EmbreeScene()
        TriangleMesh(scene, V[F[body == b]].astype(np.float32))
        s = np.flatnonzero((person == p) & (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 2] > z0) & (c[:, 2] < z1)
                           & (c[:, 1] > y0) & (c[:, 1] < y1))
        org = (c[s] - nrm[s] * 1e-3).astype(np.float32)
        r = scene.run(org, (-nrm[s]).astype(np.float32), output=1)
        t = np.where(r["primID"] >= 0, r["tfar"], 1e9)
        thin = s[t < THIN]
        fr0 = s[lab[s] == fc]
        if len(fr0) and len(thin):
            d, j = cKDTree(c[fr0]).query(c[thin], distance_upper_bound=NEAR)
            ok = d < NEAR
            thin, j = thin[ok], j[ok]
            # family 70th: the lower eyelids are thin flaps 2-5 mm BEHIND the rims; frame walls lie within the
            # frame's own depth (<= 1.2 mm behind the nearest frame face)
            thin = thin[c[thin, 1] < c[fr0[j], 1] + 1.2]
        before = lab[thin].copy()
        newf = thin[np.isin(lab[thin], [SKIN, fc])]
        lab[newf] = fc
        # family #00025 also turned thick frame-coloured faces below the middle line to skin (cheek shadow). Here the
        # lower rims are FUSED to the cheeks and test thick, so that split every rim in two: not used; the face design
        # clears cheek shadow by depth instead.
        halo = np.zeros(0, int)
        print(f"specs person {p}: box {len(s)} faces | thin frame {len(newf)} faces, {area[newf].sum():.1f} mm2 "
              f"(+{area[newf][before[np.isin(before, [SKIN, fc])] != fc].sum():.1f} mm2 new) | "
              f"shadow under the rims -> skin {area[halo].sum():.1f} mm2", flush=True)
    return lab
