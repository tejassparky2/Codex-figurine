"""Version 7 print file (2026-12-03).  Owner, after seeing v6 (front + 2 glued arms): "I want one piece, let the tree
support build, but frame should be strong to survive removal".

v7 = ONE piece per pair (front and arms together), held up by the SLICER's tree supports (Bambu Studio, A1), with
support blockers painted where a support must never be: on the visible front and on the walls of the lens openings
(a support inside a lens ring has to be levered out through the ring: docs/FRAGILE_PARTS.md, the 70th job).

This script writes the plate(s).  It knows every one-piece orientation that was tried:
    tilt<deg>   the front tilted back, face up, by <deg> from standing (0 = standing as worn, 90 = lying face up);
                the arms point back and down.  --roll turns the pair about the up axis of the plate first.
    standing    as v5: upright as worn, rolled so both lens bottoms touch the plate
    upside      upside down, standing on the brow bar
usage:
    python export7.py <out_dir> --candidates [--src new4one]      one plate per candidate, both pairs, for the table
    python export7.py <out_dir> [--copies 2] [--orient tilt45] [--src new7one] [--no-blockers] [--enforce]
--enforce paints support ENFORCERS on the hidden faces that look down (back of the rims, arm undersides and insides),
so the pair is carried along its whole hidden side and not on a few tips.  --pairs dad|mom writes one pair only.
--plugs adds a support-blocker VOLUME in each lens opening (see lens_plug); the Bambu CLI slice showed no effect.
--enf-margin MM keeps enforcers that far from the lens openings (front view): with enforcers right up to the rings,
trees grew through the openings (630-1200 mm of support trapped inside the rings at tilt 45-60).
Each plate comes with <plate>.json: per object the worn->plate transform, and the face classes used by touchmap7.py.
"""
import json
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
from scipy import ndimage

H = Path(__file__).resolve().parent
ROOT = H.parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(H))
import manifold3d as mf  # noqa: E402
import mesh3mf  # noqa: E402

BLACK = "#0E0E10"
YCUT = 4.6           # worn y behind which a face belongs to an arm / hinge block (same plane as the v6 cut)
BLK = "BLK"          # marker swapped for paint_supports="8" (support blocker) after writing
ENF = "ENF"          # marker swapped for paint_supports="4" (support enforcer)
FRONT_NY = -0.6      # a rim face is FRONT when its worn normal points this much toward the viewer
ENF_NZ = -0.2        # hidden faces looking down more than this (plate normal z) get a support enforcer
GAP = 16.0           # between objects on the plate (brims 5 mm each + tree feet)
CANDS = ["tilt30", "tilt45", "tilt60", "standing", "upside"]
# face classes
FRONT, BACK, EDGE, LENS, ARM_IN, ARM_OUT, ARM_UNDER, ARM_TOP = range(8)
CLASS_NAMES = ["front (visible)", "back of rim (hidden, glued)", "rim outer edge", "lens opening wall",
               "arm inside (hidden, glued)", "arm outside (seen from the side)", "arm underside", "arm top"]
VISIBLE = (FRONT,)
HIDDEN = (BACK, ARM_IN, ARM_UNDER)


def rot(axis, ang):
    axis = np.asarray(axis, float) / np.linalg.norm(axis)
    K = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    return np.eye(3) + np.sin(ang) * K + (1 - np.cos(ang)) * K @ K


def man(P, F):
    """explicit face_id (project rule for manifold3d booleans)"""
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(P, np.float32), tri_verts=np.asarray(F, np.uint32),
                               face_id=np.arange(len(F), dtype=np.uint32)))


def contact(P, F, tol=0.12):
    n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    a = np.linalg.norm(n, axis=1) / 2
    nz = n[:, 2] / (2 * a + 1e-12)
    zc = P[F].mean(1)[:, 2]
    return float(a[(zc < P[:, 2].min() + tol) & (nz < -0.7)].sum())


def load_pair(name, src="new7one", cache=True):
    """The pair in the WORN frame (x right, y back, z up; mm), decimated.  Cached in _dec_<src>_<name>.npz."""
    cf = H / f"_dec_{src}_{name}.npz"
    if cache and cf.is_file():
        q = np.load(cf)
        return q["v"], q["f"]
    from export5 import decimate
    q = np.load(H / f"{src}_{name}.npz")
    r, u, d, p0 = q["r"], q["u"], q["d"], q["p0"]
    V = q["pair_v"].astype(np.float64)
    L = np.c_[(V - p0) @ r, (V - p0) @ d, (V - p0) @ u]
    P, F = decimate(L, q["pair_f"].astype(np.int64))
    np.savez_compressed(cf, v=P, f=F)
    return P, F


def lens_holes(name, vox="vox7"):
    """The two lens openings in the front view: (mask[row, col], fx, fy) with fx = worn x, fy = worn z."""
    q = np.load(H / f"{vox}_{name}.npz")
    m = np.load(H / f"masks2_{name}.npz")
    PX, HW, HH = float(m["px"]), float(m["hw"]), float(m["hh"])
    Mw = q["Mw"]
    hole = ndimage.binary_fill_holes(Mw) & ~Mw
    lab, n = ndimage.label(hole)
    sz = ndimage.sum(hole, lab, range(1, n + 1)) * PX * PX
    hole = np.isin(lab, 1 + np.flatnonzero(sz > 20.0))
    return hole, PX, HW, HH


def in_hole(holes, x, z):
    hole, PX, HW, HH = holes
    c = np.floor((np.asarray(x) + HW) / PX).astype(int)
    r = np.floor((HH - np.asarray(z)) / PX).astype(int)
    ok = (r >= 0) & (r < hole.shape[0]) & (c >= 0) & (c < hole.shape[1])
    out = np.zeros(len(c), bool)
    out[ok] = hole[r[ok], c[ok]]
    return out


def classify(P, F, holes):
    """Face class per triangle, in the worn frame."""
    n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    c = P[F].mean(1)
    cls = np.full(len(F), EDGE, np.int8)
    arm = c[:, 1] > YCUT
    sx = np.sign(c[:, 0])
    out_ = n[:, 0] * sx
    cls[arm & (out_ <= -0.5)] = ARM_IN
    cls[arm & (out_ >= 0.5)] = ARM_OUT
    cls[arm & (np.abs(out_) < 0.5) & (n[:, 2] < 0)] = ARM_UNDER
    cls[arm & (np.abs(out_) < 0.5) & (n[:, 2] >= 0)] = ARM_TOP
    cls[~arm & (n[:, 1] < FRONT_NY)] = FRONT
    cls[~arm & (n[:, 1] > 0.3)] = BACK
    # lens wall: a step of 0.35 mm along the normal (in the front view) lands inside a lens opening
    nxz = n[:, [0, 2]]
    ln = np.linalg.norm(nxz, axis=1)
    q = c[:, [0, 2]] + 0.35 * nxz / (ln[:, None] + 1e-9)
    wall = ~arm & (ln > 0.5) & in_hole(holes, q[:, 0], q[:, 1])
    cls[wall] = LENS
    return cls


def lens_plug(name, vox="vox7", margin=0.2, down=2):
    """A support-BLOCKER volume filling each lens opening from in front of the rim to MARGIN mm short of the rim's
    back face (taken from the nearest rim column), in the worn frame.  Painted blockers only stop support growing FROM
    a face; support carried under the back of the rim still spreads sideways into the opening.  The volume stops that.
    Returns (vertices, triangles)."""
    from skimage import measure
    q = np.load(H / f"{vox}_{name}.npz")
    keep, gx, gy, gt = q["keep"][::down, ::down], q["gx"][::down], q["gy"][::down], q["gt"]
    front = gt < YCUT + 1.5
    k = keep[:, :, front]
    col = k.any(2)
    hole = ndimage.binary_fill_holes(col) & ~col
    lab, n = ndimage.label(hole)
    vx = float(gx[1] - gx[0])
    sz = ndimage.sum(hole, lab, range(1, n + 1)) * vx * vx
    hole = np.isin(lab, 1 + np.flatnonzero(sz > 20.0))
    nt = k.shape[2]
    back = np.where(col, nt - 1 - np.argmax(k[:, :, ::-1], axis=2), 0)        # last solid index per rim column
    idx = ndimage.distance_transform_edt(~col, return_distances=False, return_indices=True)
    backn = ndimage.minimum_filter(back[tuple(idx)], size=3)
    tt = gt[front]
    plug = ndimage.binary_dilation(hole, iterations=1)[:, :, None] & (tt[None, None, :] < tt[backn][:, :, None] - margin)
    pad = np.pad(plug[:, :, ::down], ((1, 1), (1, 1), (8, 1)), mode="edge")          # 8 cells in front of the grid
    pad[[0, -1]] = False
    pad[:, [0, -1]] = False
    pad[:, :, [0, -1]] = False
    dt = float(tt[down] - tt[0])
    v, f, _, _ = measure.marching_cubes(pad.astype(np.float32), 0.5, spacing=(vx, vx, dt))
    v = v + np.array([gx[0] - vx, gy[0] - vx, tt[0] - 8 * dt])
    return np.c_[v[:, 0], v[:, 2], v[:, 1]], f[:, ::-1].astype(np.int64)             # worn: x, y = depth, z = up


def orient(L, F, kind, roll=0.0):
    """worn frame -> plate frame (z up, lowest point at 0, centred in xy).  Returns P and the 3x3 rotation."""
    if kind.startswith("tilt"):
        R = rot([1, 0, 0], -np.radians(float(kind[4:]))) @ rot([0, 1, 0], np.radians(roll))
    else:
        flip = rot([0, 1, 0], np.pi if kind == "upside" else 0.0)
        best = None
        for deg in np.arange(-20, 20.01, 0.5):              # roll for the largest plate contact, as v4 and v5 did
            Rr = rot([0, 1, 0], np.radians(deg)) @ flip
            Pq = L @ Rr.T
            Pq[:, 2] -= Pq[:, 2].min()
            cc = contact(Pq, F)
            if best is None or cc > best[0]:
                best = (cc, Rr)
        R = best[1]
    P = L @ R.T
    t = -np.r_[(P[:, :2].min(0) + P[:, :2].max(0)) / 2, P[:, 2].min()]
    return P + t, R, t


def write_plate(path, objs, names, meta):
    """objs: [(P, F, blocker mask or None)].  Blockers become paint_supports="8"."""
    packed = []
    for P, F, blk in objs:                                 # blk: 0 nothing, 1 blocker, 2 enforcer
        packed.append((P, F, None if blk is None else [("", BLK, ENF)[b] for b in blk]))
    mesh3mf.write_bambu_project(path, packed, [BLACK], name="glasses-v7")
    zi = zipfile.ZipFile(path)
    data = {n: zi.read(n) for n in zi.namelist()}
    zi.close()
    nb = 0
    for n in list(data):
        if n.startswith("3D/Objects/"):
            nb += data[n].count(b'paint_color="BLK"')
            meta["enforcer_triangles"] = meta.get("enforcer_triangles", 0) + data[n].count(b'paint_color="ENF"')
            data[n] = data[n].replace(b'paint_color="BLK"', b'paint_supports="8"')
            data[n] = data[n].replace(b'paint_color="ENF"', b'paint_supports="4"')
    vols = meta.pop("_volumes", None)
    if vols:
        add_blocker_volumes(data, vols)
    meta["blocker_volumes"] = bool(vols)
    meta["names"] = names
    meta["blocker_triangles"] = nb
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zo:
        for n, b in data.items():
            zo.writestr(n, b)
    json.dump(meta, open(str(path) + ".json", "w"), indent=1)
    return nb


def add_blocker_volumes(data, vols):
    """vols: [(P, F)] per object, plate coordinates.  Each becomes a second part of its object with subtype
    support_blocker (Bambu Studio: right click > Add support blocker)."""
    root = data["3D/3dmodel.model"].decode()
    cfg = data["Metadata/model_settings.config"].decode()
    for i, (P, F) in enumerate(vols):
        oid, bid = i + 1, 1001 + i
        fn = f"3D/Objects/object_{oid}.model"
        body = data[fn].decode()
        mesh = mesh3mf._mesh_xml(np.asarray(P, np.float64), np.asarray(F, np.int64), None)
        body = body.replace("</resources>", f'<object id="{bid}" type="model" name="lens support blocker">{mesh}</object></resources>')
        data[fn] = body.encode()
        comp = f'<component p:path="/3D/Objects/object_{oid}.model" objectid="{oid}"/>'
        assert comp in root
        root = root.replace(comp, comp + f'<component p:path="/3D/Objects/object_{oid}.model" objectid="{bid}"/>')
        part_end = f'<part id="{oid}" subtype="normal_part">'
        a_ = cfg.index(part_end)
        b_ = cfg.index("</part>", a_) + len("</part>")
        cfg = cfg[:b_] + (f'\n    <part id="{bid}" subtype="support_blocker">'
                          '\n      <metadata key="name" value="lens support blocker"/>'
                          '\n      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n    </part>') + cfg[b_:]
    data["3D/3dmodel.model"] = root.encode()
    data["Metadata/model_settings.config"] = cfg.encode()


def hole_distance(holes, x, z):
    """mm from (worn x, z) to the nearest lens opening in the front view (0 inside one)."""
    hole, PX, HW, HH = holes
    d = ndimage.distance_transform_edt(~hole) * PX
    c = np.clip(np.floor((np.asarray(x) + HW) / PX).astype(int), 0, hole.shape[1] - 1)
    r = np.clip(np.floor((HH - np.asarray(z)) / PX).astype(int), 0, hole.shape[0] - 1)
    return d[r, c]


def build_plate(out, fn, kind, src, vox, copies=1, blockers=True, roll=0.0, block=(FRONT, LENS), enforce=False,
                only=("dad", "mom"), volumes=False, enf_margin=0.0):
    block = tuple(block) + (ARM_OUT,)
    objs, names, meta = [], [], {"orientation": kind, "src": src, "vox": vox, "objects": []}
    plugs, vlist = {}, []
    sets = {}
    for name in only:
        L, F = load_pair(name, src)
        cls = classify(L, F, lens_holes(name, vox))
        P, R, t = orient(L, F, kind, roll)
        sets[name] = (L, P, F, cls, R, t)
        plugs[name] = lens_plug(name, vox) if volumes else None
    # one row per copy, dad left, mom right
    for c in range(copies):
        wd = [np.ptp(sets[nm][1][:, 0]) for nm in only]
        dp = max(np.ptp(sets[nm][1][:, 1]) for nm in only)
        x = 128.0 - (sum(wd) + GAP) / 2
        y = 128.0 + (c - (copies - 1) / 2) * (dp + GAP)
        for nm, w in zip(only, wd):
            L, P, F, cls, R, t = sets[nm]
            off = np.array([x + w / 2, y, 0.0])
            blk = np.isin(cls, block).astype(np.int8) if blockers else None
            if enforce:
                nrm = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
                nz = nrm[:, 2] / (np.linalg.norm(nrm, axis=1) + 1e-12)
                blk = np.zeros(len(F), np.int8) if blk is None else blk
                enf = np.isin(cls, HIDDEN) & (nz < ENF_NZ)
                if enf_margin > 0:              # keep enforced trees away from the lens rings (they grew through them)
                    cw = L[F].mean(1)
                    enf &= hole_distance(lens_holes(nm, vox), cw[:, 0], cw[:, 2]) >= enf_margin
                blk[enf] = 2
            objs.append((P + off, F, blk))
            if volumes:
                vlist.append((plugs[nm][0] @ R.T + t + off, plugs[nm][1]))
            names.append(nm)
            meta["objects"].append({"name": nm, "R": R.tolist(), "t": (t + off).tolist(),
                                    "size_mm": [round(float(v), 2) for v in np.ptp(P, 0)],
                                    "plate_contact_mm2": round(contact(P, F), 2),
                                    "blocker_mm2": None if blk is None else round(float(tri_area(P, F)[blk == 1].sum()), 1),
                                    "enforcer_mm2": None if blk is None else round(float(tri_area(P, F)[blk == 2].sum()), 1)})
            x += w + GAP
    if volumes:
        meta["_volumes"] = vlist
    nb = write_plate(out / fn, objs, names, meta)
    print(f"wrote {out / fn}: {kind}, {len(objs)} objects, {nb} blocker triangles; sizes "
          f"{[o['size_mm'] for o in meta['objects'][:2]]}, own plate contact "
          f"{[o['plate_contact_mm2'] for o in meta['objects'][:2]]} mm2")


def tri_area(P, F):
    return np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1) / 2


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        sys.exit(0)
    a = sys.argv
    out = Path(a[1])
    out.mkdir(parents=True, exist_ok=True)

    def opt(k, default):
        return a[a.index(k) + 1] if k in a else default
    src = opt("--src", "new7one")
    vox = opt("--vox", src.replace("new", "vox").replace("one", ""))
    roll = float(opt("--roll", 0.0))
    enforce = "--enforce" in a
    volumes = "--plugs" in a
    enf_margin = float(opt("--enf-margin", 0.0))
    only = tuple(opt("--pairs", "dad,mom").split(","))
    if "--candidates" in a:
        for kind in opt("--only", ",".join(CANDS)).split(","):
            for blockers in ((True,) if enforce else (True, False)):
                tag = ('enf' + (f'm{enf_margin:g}' if enf_margin else '')) if enforce else 'blk' if blockers else 'noblk'
                build_plate(out, f"cand_{kind}_{tag}.3mf", kind, src, vox, 1,
                            blockers, roll, enforce=enforce, only=only, volumes=volumes, enf_margin=enf_margin)
        sys.exit(0)
    copies = int(opt("--copies", 1))
    kind = opt("--orient", "tilt45")
    fn = f"Family-00025-glasses-v7-{'2sets' if copies == 2 else '1set'}.3mf"
    build_plate(out, fn, kind, src, vox, copies, "--no-blockers" not in a, roll, enforce=enforce, only=only, volumes=volumes,
                enf_margin=enf_margin)
