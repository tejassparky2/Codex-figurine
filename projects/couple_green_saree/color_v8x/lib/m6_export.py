"""m6 step 1: head crops -> closed solids (pymeshlab close holes; new faces = skin) -> tilted -45 about X (face up, as
the owner prints) -> ONE paint_color project with every head as its own object (CHECK ONLY, never a READY file).
4 filament slots (U1 heads): skin, black, white, gold; red / green paint (bindi, sindoor) -> gold for this check.
usage: m6_export.py OUT.3mf NAME:WHO:model.npz ... [--tilt -45]
writes OUT.json: per object the tilt, offsets and the transformed vertices' bbox (to map the G-code back)."""
import sys, json, math
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C
import mesh3mf
import pymeshlab

args = [x for x in sys.argv[1:] if not x.startswith("--")]
tilt = float(sys.argv[sys.argv.index("--tilt") + 1]) if "--tilt" in sys.argv else -45.0
if "--tilt" in sys.argv:
    args.remove(sys.argv[sys.argv.index("--tilt") + 1])
out = Path(args[0]); specs = [s.split(":", 2) for s in args[1:]]
HEX = ["#E6BAA8", "#0E0E10", "#FFFFFF", "#EFC13A"]
SLOT = np.array([0, 1, 2, 3, 3, 3, 0, 0, 0, 0, 0], np.int64)
c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
objs = []; meta = []
ncol = 3
for i, (name, who, path) in enumerate(specs):
    # 4d: per-object pose NAME@TILT,TURN (turn about Z first, then the tilt about X; the bride plan: @-15,15)
    o_tilt, o_turn = tilt, 0.0
    if "@" in name:
        name, pose = name.split("@"); o_tilt, o_turn = (float(x) for x in pose.split(","))
    c, s = math.cos(math.radians(o_tilt)), math.sin(math.radians(o_tilt))
    d = C.load(path)
    V, F, L = d["v"], d["f"], d["l"].astype(np.int64)
    ms = pymeshlab.MeshSet(); ms.add_mesh(pymeshlab.Mesh(V, F))
    ms.meshing_close_holes(maxholesize=100000, newfaceselected=False)
    m = ms.current_mesh()
    V2 = m.vertex_matrix(); F2 = m.face_matrix().astype(np.int64)
    assert len(V2) >= len(V) and np.allclose(V2[:len(V)], V), "vertex order changed"
    same = len(F2) >= len(F) and (F2[:len(F)] == F).all()
    lab = np.zeros(len(F2), np.int64)
    if same:
        lab[:len(F)] = L
    else:                                            # fall back: map by face centroid
        from scipy.spatial import cKDTree
        _, j = cKDTree(V[F].mean(1)).query(V2[F2].mean(1)); lab = L[j]
    # zones on the crop faces: 1 eye, 4 lash (black in the eye zone outside the fitted iris circle), 2 brow,
    # 3 hairline band (0.5 mm round black|skin edges outside eye/brow), 0 other / filled
    from scipy.spatial import cKDTree
    zone = np.zeros(len(F2), np.int64)
    cen = V[F].mean(1)
    ez = C.eye_zone(d, who, 2.6)
    zone[:len(F)][ez] = 1
    for e in C.lid_envelope(d, who):
        q = cen - e["c0"]; fu, fv = q @ e["r"], q @ e["u"]
        icu, icv, icr = e["iris"][:3]
        near_e = np.linalg.norm(q, axis=1) < 2.6
        lash = near_e & (L == C.BLACK) & (np.hypot(fu - icu, fv - icv) > icr + 0.03)
        zone[:len(F)][lash] = 4
    L3 = C.landmarks3d(who); B = L3[C.BROW_L + C.BROW_R]; B = B[np.isfinite(B).all(1)]
    nb, _ = cKDTree(B).query(cen)
    br = (nb < 1.6) & ~ez
    zone[:len(F)][br] = 2
    fa, fb, e_ = C.face_adj(F, len(V))
    bd = (L[fa] != L[fb]) & np.isin(L[fa], [0, 1]) & np.isin(L[fb], [0, 1])
    mids = (V[e_[bd, 0]] + V[e_[bd, 1]]) / 2
    dm, _ = cKDTree(mids).query(cen)
    hl = (dm < 0.5) & ~ez & ~br
    zone[:len(F)][hl] = 3
    # tilt about X (face up), centre on its own origin
    if o_turn:
        ct, st = math.cos(math.radians(o_turn)), math.sin(math.radians(o_turn)); mx, my = V2[:, 0].mean(), V2[:, 1].mean()
        V2 = np.c_[mx + (V2[:, 0] - mx) * ct - (V2[:, 1] - my) * st, my + (V2[:, 0] - mx) * st + (V2[:, 1] - my) * ct, V2[:, 2]]
    Y = V2[:, 1] * c - V2[:, 2] * s; Z = V2[:, 1] * s + V2[:, 2] * c
    X = V2[:, 0]
    P = np.c_[X - X.mean(), Y - Y.mean(), Z - Z.min()]
    codes = [mesh3mf.PAINT_CODES[k] if k > 0 else "" for k in SLOT[lab]]
    objs.append((P.astype(np.float32), F2.astype(np.int32), codes))
    off = 135.0 + ((i % ncol) - 1) * 45.0, 135.0 + ((i // ncol) - 1.0) * 50.0     # plate centre 135,135 (U1 270 x 270)
    meta.append(dict(name=name, who=who, src=str(path), faces=int(len(F2)), filled=int(len(F2) - len(F)),
                     shift=[float(-X.mean()), float(-Y.mean()), float(-Z.min())], offset=list(off), tilt=o_tilt, turn=o_turn,
                     bbox=[P.min(0).tolist(), P.max(0).tolist()], same_order=bool(same)))
    np.savez(out.parent / f"{name}_print.npz", v=P, f=F2, l=SLOT[lab], lab_full=lab, zone=zone)
offsets = [tuple(m_["offset"]) for m_ in meta]
mesh3mf.write_bambu_project(out, objs, HEX, offsets=offsets, name="m6_check")
json.dump(dict(tilt=tilt, hex=HEX, objects=meta), open(out.with_suffix(".json"), "w"), indent=1)
print("wrote", out, [(m_["name"], m_["faces"], m_["filled"]) for m_ in meta])
