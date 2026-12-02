"""Version 6 print file (2026-12-03, after v5 failed on the Bambu A1: the standing front printed as a tangle).
v5 stood the one-piece pair up.  Measured on its G-code (gcode_overhang.py): each lens ring grew 1.0-1.7 mm past its
contact dot in the second layer (82 deg from vertical for 11 layers), closed the same way at the top, and stood up
to 7.3 mm tall on dots of 4.6-11.3 mm2.

v6 keeps the v4/v5 pair mesh (same rims, same back fitted to the face) and cuts it into three pieces that all print
low and flat:
  - FRONT, lying face UP: one flat cut YCUT mm behind the front face, through the two hinge blocks.  The two cut
    faces (12-14 mm2 each) lie on the plate, the back of the rims (the glued, hidden side) is on slicer supports.
    Nothing stands: the piece is 5.8 mm tall and 34 mm wide.  The front is the top surface (never on the sheet), and
    the rim loops are printed as closed rings in the layer plane (stronger than the standing v3-v5, whose layers
    crossed the rims).
  - two ARMS, each standing on its own straight bottom edge (the v4 arm was designed with a straight bottom edge),
    2.2-3.2 mm wide, no support.  The cut face at the hinge end is a clean vertical wall.
  - The arm is glued to the front at the hinge block (flat face to flat face, hidden behind the end piece) and along
    its inside to the hair, as before.
usage: python export6.py <out_dir> [--copies 2]
"""
import json
import sys
from pathlib import Path

import numpy as np

H = Path(__file__).resolve().parent
ROOT = H.parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(H))
import manifold3d as mf  # noqa: E402
import mesh3mf  # noqa: E402
from export5 import BLACK, arr, check, contact, decimate  # noqa: E402

YCUT = 4.6          # worn y (0 = about the front face, + = back) of the cut: behind every part of the front, and
#                     inside the full-size part of both hinge blocks (12-14 mm2 from y 4.5 to 7.5)
GAP_X = 15.0        # between front and arm on the plate (brims are 5 mm each)
ROW = 42.0          # row pitch on the plate


def man(P, F):
    """explicit face_id (project rule for manifold3d booleans)"""
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(P, np.float32), tri_verts=np.asarray(F, np.uint32),
                               face_id=np.arange(len(F), dtype=np.uint32)))


def rot_to(a, b):
    """rotation taking unit vector a onto unit vector b"""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    v, c = np.cross(a, b), float(a @ b)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K / (1 + c)


def stand_arm(P, F):
    """Turn the arm so its straight bottom edge lies flat on the plate.  The bottom is a voxel staircase (marching
    cubes), so its face normals do not give the slope: fit a plane through the centres of the downward faces instead.
    Returns the points, the tilt in degrees and the plate contact in mm2."""
    n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    a = np.linalg.norm(n, axis=1) / 2
    nz = n[:, 2] / (2 * a + 1e-12)
    c = P[F].mean(1)
    sel = nz < -0.8
    keep = sel.copy()
    for _ in range(6):                                     # robust: drop what is not the bottom strip (pad undersides)
        A = np.c_[c[keep, 0], c[keep, 1], np.ones(keep.sum())] * a[keep, None]
        co = np.linalg.lstsq(A, c[keep, 2] * a[keep], rcond=None)[0]
        res = c[:, 2] - (c[:, 0] * co[0] + c[:, 1] * co[1] + co[2])
        keep = sel & (np.abs(res) < max(0.12, 2.0 * np.sqrt(np.average(res[keep] ** 2, weights=a[keep]))))
    down = np.array([co[0], co[1], -1.0])
    R = rot_to(down, np.array([0, 0, -1.0]))
    Q = P @ R.T
    Q[:, 2] -= Q[:, 2].min()
    return Q, float(np.degrees(np.arccos(1.0 / np.linalg.norm(down)))), contact(Q, F)


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        sys.exit(0)
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    COPIES = int(sys.argv[sys.argv.index("--copies") + 1]) if "--copies" in sys.argv else 1
    sets, rep = {}, {}
    for name in ("dad", "mom"):
        q = np.load(H / f"new4one_{name}.npz")
        r, u, d, p0 = q["r"], q["u"], q["d"], q["p0"]
        V = q["pair_v"].astype(np.float64)
        F = q["pair_f"].astype(np.int64)
        L = np.c_[(V - p0) @ r, (V - p0) @ d, (V - p0) @ u]          # x right, y back, z up (as worn)
        Pd, Fd = decimate(L, F)
        pair = man(Pd, Fd)
        front = pair.trim_by_plane((0.0, -1.0, 0.0), -YCUT)
        back = pair.trim_by_plane((0.0, 1.0, 0.0), YCUT)
        fparts = sorted(front.decompose(), key=lambda m: -m.volume())
        crumbs = [round(float(m.volume()), 4) for m in fparts[1:]]
        front = fparts[0]
        aparts = sorted(back.decompose(), key=lambda m: -m.volume())
        arms = sorted(aparts[:2], key=lambda m: m.bounding_box()[0])  # worn x: [0] is at x < 0
        crumbs += [round(float(m.volume()), 4) for m in aparts[2:]]
        info = {"cut_y_mm": YCUT, "pair_volume_mm3": round(float(pair.volume()), 1),
                "dropped_crumbs_mm3": crumbs, "pieces": {}}
        pieces = {}
        # FRONT: face up, the cut plane on the plate, turned half a turn about z (the seam "back" then falls on the
        # lower edge of the rims)
        Pf, Ff = arr(front)
        Q = np.c_[-Pf[:, 0], -Pf[:, 2], YCUT - Pf[:, 1]]
        Q[:, 2] -= Q[:, 2].min()
        Q[:, :2] -= (Q[:, :2].min(0) + Q[:, :2].max(0)) / 2
        c = check(Q, Ff)
        c["plate_contact_mm2"] = round(contact(Q, Ff), 1)
        c["orientation"] = "face up; the two hinge-block cut faces on the plate; the back on slicer supports"
        info["pieces"]["front"] = c
        pieces["front"] = (Q, Ff)
        for side, m in zip(("x_neg", "x_pos"), arms):
            Pa, Fa = arr(m)
            Qa, tilt, _ = stand_arm(Pa, Fa)
            Qa = np.c_[-Qa[:, 0], -Qa[:, 1], Qa[:, 2]]               # the same half turn as the front
            Qa[:, 2] -= Qa[:, 2].min()
            Qa[:, :2] -= (Qa[:, :2].min(0) + Qa[:, :2].max(0)) / 2
            c = check(Qa, Fa)
            c["plate_contact_mm2"] = round(contact(Qa, Fa), 1)
            c["tilt_from_worn_deg"] = round(tilt, 2)
            c["orientation"] = "standing on its straight bottom edge, no support; hinge end toward the bed back"
            key = "arm_" + side
            info["pieces"][key] = c
            pieces[key] = (Qa, Fa)
        rep[name] = info
        sets[name] = pieces
        np.savez_compressed(out / f"_v6_{name}.npz", **{f"{k}_{t}": a for k, (p, f) in pieces.items()
                                                        for t, a in (("v", p), ("f", f))})
        print(name, json.dumps(info, indent=1))
    # layout: one row per pair; in each row the front in the middle and its two arms beside it.  After the half
    # turn, the piece that was at worn x < 0 sits at high plate x.
    objs, names = [], []
    rows = [(c, nm) for c in range(COPIES) for nm in ("dad", "mom")]
    y0 = 128.0 - (len(rows) - 1) * ROW / 2
    for i, (c, nm) in enumerate(rows):
        y = y0 + i * ROW
        Pf, Ff = sets[nm]["front"]
        hw = np.ptp(Pf[:, 0]) / 2
        objs.append((Pf + np.array([128.0, y, 0]), Ff, None))
        names.append(f"{nm} front")
        for key, sgn in (("arm_x_neg", +1), ("arm_x_pos", -1)):
            Pa, Fa = sets[nm][key]
            x = 128.0 + sgn * (hw + GAP_X + np.ptp(Pa[:, 0]) / 2)
            objs.append((Pa + np.array([x, y, 0]), Fa, None))
            names.append(f"{nm} {key}")
    fn = f"Family-00025-glasses-v6-{'2sets' if COPIES == 2 else '1set'}.3mf"
    mesh3mf.write_bambu_project(out / fn, objs, [BLACK], name="glasses-v6")
    rep["plate_objects"] = names
    json.dump(rep, open(out / f"export_v6_report_{COPIES}.json", "w"), indent=1)
    print("wrote", out / fn, "objects:", names)
