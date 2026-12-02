"""Family 70th: finish one person part and export its U1 paint_color 3MF (docs/COLOUR_CHAIN.md tail).

    python finish_parts.py <name> [--merge L:K ...] [--tilt -34.5] [--tag TAG]

1. optional colour merges (owner-approved only; e.g. the girl's irises 1:5 = black -> dark brown);
2. mode filter (scripts/mode_filter.py) with the eyes protected (small black/white pieces in the head);
3. specks: faces of a colour lying > 0.5 mm outside its own height core at the print tilt join the neighbour
   colour with the longest shared border (they would otherwise need a head where none is free);
4. contour split (Codex wedding-u1-skill/coloring/contour_split.py): clean cut edges, watertight;
5. head plan at the tilt (pause_plan.assign_heads_segments) -> --to-slot and --swap for export_paint.py.
out: ../models/parts/<name>/ (m.npz, cs.npz, plan.json) and Family70-<Name>[-TAG]-U1.3mf
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import meshops  # noqa: E402
import pause_plan as pp  # noqa: E402
from mode_filter import mode_filter  # noqa: E402

H = Path(__file__).resolve().parent
NAMES = ["skin", "black", "white", "lightblue", "silver", "brown", "red", "gold", "tan", "pink"]
HEX = ["#DEA485", "#141414", "#F4F4F2", "#7FB2E5", "#A0A0A0", "#3B2216", "#C8202C", "#D9A520", "#C49A6C", "#F08CAA"]
SPOOL = ["Apricot Skin", "Black", "Pure White", "Light blue", "Simply Silver", "Dark chocolate brown", "Red",
         "Yellow/gold", "Tan", "Pink"]
CS = ROOT.parent / "Codex-figurine" / "wedding-u1-skill" / "coloring" / "contour_split.py"
PY = sys.executable

ap = argparse.ArgumentParser()
ap.add_argument("name")
ap.add_argument("--merge", action="append", default=[])
ap.add_argument("--tilt", type=float, default=0.0)          # owner 2026-12-01: this job prints straight
ap.add_argument("--tag", default="")
a = ap.parse_args()
out = H.parent / "models" / "parts" / (a.name + (f"-{a.tag}" if a.tag else ""))
out.mkdir(parents=True, exist_ok=True)
z = np.load(H / "parts" / f"{a.name}.npz")
V, F, lab, cap = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(int), z["cap"].astype(bool)
src = z["src"].astype(np.int64)
WHO = ["grandpa", "grandma", "dad", "girl", "mom", "boy"].index(a.name)
EYE_ARGS = (H / "views" / "eye_args.txt").read_text().split()
WINS = [tuple(map(float, EYE_ARGS[i + 1:i + 5])) for i, t in enumerate(EYE_ARGS) if t == "--win"]


def in_wins(P):
    k = np.zeros(len(P), bool)
    for x0, x1, z0, z1 in WINS:
        k |= (P[:, 0] >= x0) & (P[:, 0] <= x1) & (P[:, 2] >= z0) & (P[:, 2] <= z1)
    return k
for m in a.merge:
    s, d = (int(x) for x in m.split(":"))
    print(f"merge {NAMES[s]} -> {NAMES[d]}: {(lab == s).sum()} faces")
    lab[lab == s] = d
_, area = meshops.face_normals_areas(V, F)
fa, fb, ev = meshops.face_adjacency(F, len(V))
L = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
cz = V[F].mean(1)[:, 2]
head = cz > cz.min() + 0.62 * np.ptp(cz)


def comps(mask):
    idx = np.flatnonzero(mask)
    loc = np.full(len(F), -1); loc[idx] = np.arange(len(idx))
    e = mask[fa] & mask[fb] & (lab[fa] == lab[fb])
    n, c = connected_components(coo_matrix((np.ones(e.sum()), (loc[fa[e]], loc[fb[e]])), shape=(len(idx), len(idx))),
                                directed=False)
    return idx, c, np.bincount(c, weights=area[idx], minlength=n)


# 2. mode filter, eye windows protected (the Pixar eyes are drawn there afterwards)
prot = in_wins(V[F].mean(1))
lab = mode_filter(V, F, lab, 0.5, 0.6, 3, prot, ()).astype(int)
print(f"mode filter done; {prot.sum()} eye faces protected", flush=True)

# 3. specks at the tilt
Vt = pp.tilt(V, a.tilt)
zf = Vt[F][:, :, 2]; flo, fhi = zf.min(1), zf.max(1)
for rnd in range(6):
    r, _, _ = pp.slot_ranges(Vt, F, lab + 1)
    bad = np.zeros(len(F), bool)
    for k, rr in r.items():
        c0, c1 = rr["core_z"]
        bad |= (lab == k - 1) & ((flo < c0 - 0.5) | (fhi > c1 + 0.5)) & ~prot
    if not bad.any():
        break
    d = (lab[fa] != lab[fb])
    rows = np.r_[fa[d], fb[d]]; nb = np.r_[lab[fb[d]], lab[fa[d]]]; ln = np.r_[L[d], L[d]]
    k_ = bad[rows]
    M = coo_matrix((ln[k_], (rows[k_], nb[k_])), shape=(len(F), len(NAMES))).toarray()
    has = M.sum(1) > 0
    new = np.where(bad & has, M.argmax(1), lab)
    print(f"specks round {rnd + 1}: {bad.sum()} faces ({area[bad].sum():.1f} mm2) -> neighbour colour", flush=True)
    if (new == lab).all():
        break
    lab = new
np.savez(out / "m.npz", v=V, f=F.astype(np.int32), l=lab.astype(np.uint8))
np.save(out / "m_l.npy", lab.astype(np.uint8))

# 4. contour split
subprocess.run([PY, str(CS), str(out / "m.npz"), str(out / "m_l.npy"), str(out / "cs.npz"), "--t-iter", "10"], check=True)
# 4b. Pixar eyes (eyes_pixar.py design map) cut in with decal_refine, then the face touch-ups (touchup.py rules)
import eyes_pixar as E  # noqa: E402
ids = E.id_map(V, F, E.near(V[F].mean(1)), E.context())
np.save(out / "eye_ids.npy", ids)
lock = np.zeros(len(F), bool)
lp = np.load(H / "views" / "eye_lock_printable.npy")
lock[src >= 0] = lp[src[src >= 0]]
np.save(out / "eye_lock.npy", lock)
subprocess.run([PY, str(ROOT / "scripts" / "decal_refine.py"), str(out / "cs.npz"), str(H / "views" / "eye_cls.npy"),
                str(out / "eye_ids.npy"), str(out / "cs_e.npz"), *EYE_ARGS, "--levels", "3", "--lock", str(out / "eye_lock.npy")],
               check=True)
cs = np.load(out / "cs_e.npz")
V2, F2, L2, par = cs["v"].astype(float), cs["f"].astype(np.int64), cs["l"].astype(int), cs["parent"]
cap2 = cap[par]
c2 = V2[F2].mean(1)
cls = np.load(H / "views" / "eye_cls.npy")
col = np.floor((c2[:, 0] - E.X0) * E.PPM).astype(int); row = np.floor((E.Z1 - c2[:, 2]) * E.PPM).astype(int)
inm = (col >= 0) & (col < cls.shape[1]) & (row >= 0) & (row < cls.shape[0])
designed = np.zeros(len(F2), bool); designed[inm] = cls[row[inm], col[inm]] == 1
if WHO in (3, 4):                                    # mom, girl: brows follow the hair (dark brown)
    m_ = (L2 == 1) & ~(designed & (c2[:, 1] < -5)) & ~cap2
    print(f"touch-up: {m_.sum()} non-eye black faces -> dark brown"); L2[m_] = 5
if WHO in (0, 1):                                    # grandparents: silver brows -> black
    _, ar2 = meshops.face_normals_areas(V2, F2)
    fa2, fb2, _ = meshops.face_adjacency(F2, len(V2))
    sel = L2 == 4
    e2 = sel[fa2] & sel[fb2]
    n2, cc2 = connected_components(coo_matrix((np.ones(e2.sum()), (fa2[e2], fb2[e2])), shape=(len(F2),) * 2), directed=False)
    ca2 = np.bincount(cc2, weights=ar2 * sel, minlength=n2)
    cx = np.bincount(cc2, weights=c2[:, 0] * ar2 * sel, minlength=n2) / np.maximum(ca2, 1e-9)
    cz = np.bincount(cc2, weights=c2[:, 2] * ar2 * sel, minlength=n2) / np.maximum(ca2, 1e-9)
    d2 = L2[fa2] != L2[fb2]
    sk = np.bincount(np.r_[cc2[fa2[d2 & sel[fa2]]], cc2[fb2[d2 & sel[fb2]]]],
                     weights=np.r_[(L2[fb2[d2 & sel[fa2]]] == 0), (L2[fa2[d2 & sel[fb2]]] == 0)].astype(float), minlength=n2)
    al = np.bincount(np.r_[cc2[fa2[d2 & sel[fa2]]], cc2[fb2[d2 & sel[fb2]]]], minlength=n2).astype(float)
    brows = []
    for nm, (ex, ez), (hx, hz), _ in E.EYES:
        if nm.startswith(a.name):
            ok = (ca2 > 3) & (ca2 < 80) & (sk > 0.8 * np.maximum(al, 1)) & (np.abs(cx - ex) < hx + 1) & (cz > ez + 2) & (cz < ez + 10)
            brows += list(np.flatnonzero(ok))
    m_ = np.isin(cc2, brows) & sel
    print(f"touch-up: brows -> black, {len(brows)} pieces, {ar2[m_].sum():.1f} mm2"); L2[m_] = 1
np.savez(out / "final.npz", v=V2, f=F2.astype(np.int32), l=L2.astype(np.uint8), parent=par)

# 5. plan at the tilt
Vt2 = pp.tilt(V2, a.tilt)
r, lo, hi = pp.slot_ranges(Vt2, F2, L2 + 1)
slots, present = pp.band_counts(lo, hi, L2 + 1, 0.2, 0.3, float(Vt2[:, 2].max()))
if present.sum(1).max() > 4:
    j = int(present.sum(1).argmax())
    raise SystemExit(f"NO 4-HEAD PLAN at {a.tilt}: " + ", ".join(NAMES[slots[i] - 1] for i in np.flatnonzero(present[j])))
plan = pp.assign_heads_segments(r, 4, 0.3, 1.0)
to_slot = [0] * len(NAMES)
swaps, cur = [], {}
for s_lo, h, k in sorted((s_lo, h, k) for h, segs in enumerate(plan) for (s_lo, s_hi, k) in segs):
    if k - 1 not in cur:                       # a colour's lowest segment sets its slot
        cur[k - 1] = h; to_slot[k - 1] = h
    elif cur[k - 1] != h:                      # later segment on another head: swap there (sorted by Z)
        swaps.append(f"{k - 1}:{h}@{s_lo - 0.3:.2f}")
        cur[k - 1] = h
pauses = []
for h, segs in enumerate(plan):
    for (l1, h1, k1), (l2, h2, k2) in zip(segs[:-1], segs[1:]):
        if k1 != k2:
            pauses.append({"head": f"T{h}", "from": NAMES[k1 - 1], "to": NAMES[k2 - 1],
                           "between_mm": [round(h1 + 0.3, 2), round(l2 - 0.3, 2)]})
pal = [HEX[segs[0][2] - 1] for segs in plan]
info = {"part": a.name, "tilt_x": a.tilt, "merges": a.merge,
        "heads": [{"tool": f"T{h}", "colours": [NAMES[k - 1] for _, _, k in segs],
                   "spools": [SPOOL[k - 1] for _, _, k in segs]} for h, segs in enumerate(plan)],
        "pauses_at_tilt": pauses, "to_slot": to_slot, "swaps": swaps,
        "glue_faces": int(cap2.sum())}
(out / "plan.json").write_text(json.dumps(info, indent=1))
np.save(out / "cap.npy", cap2)
nice = a.name.capitalize() + (f"-{a.tag}" if a.tag else "")
three = out.parent / f"Family70-{nice}-U1.3mf"
cmd = [PY, str(ROOT / "scripts" / "export_paint.py"), str(out / "final.npz"), str(three), "--palette", ",".join(pal),
       "--to-slot", ",".join(map(str, to_slot)), "--tilt-x", str(a.tilt), "--name", f"Family70-{nice}", "--no-gate"]
for s in swaps:
    cmd += ["--swap", s]
print(" ".join(cmd), flush=True)
subprocess.run(cmd, check=True)
print(json.dumps(info, indent=1))
