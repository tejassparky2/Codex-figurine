"""color_r1e e3 (= color_r1d/d3_checks.py on final_r1e.npz, outside = vs r1d) (= color_r1b/b3_checks.py on final_r1c.npz + changed area outside the feature windows; fragile skipped: mala untouched).
color_r1b b3 (= color_r1/s9_checks.py on final_r1b.npz; view_sawtooth --views=... fix): the measured checks on final_r1.npz (renders-only round: no export, no slice).
  islands      every same-colour piece per label (pieces < 0.5 / < 1.5 mm2, protected design pieces counted apart)
  autocheck    six views, designed features protected (work/final.autocheck.json), report only (never --fix)
  hair_edge    scripts/hair_edge_score.py --style semi_real (wiggle, notches, slivers, specks on skin|black edges)
  sawtooth     scripts/view_sawtooth.py (PROVEN B4) on the head, the neckline + mala, at 50 px/mm
  fragile      scripts/fragile_gate.py on the mala box at the print tilt -45 (no slice): beads fused to the body
out: work/checks.json (+ the tools' own reports / marks in work/checks/)
usage: s9_checks.py [only=islands,autocheck,hair,saw,fragile]"""
import sys, json, subprocess
from pathlib import Path
HB = Path(__file__).resolve().parent
sys.path.insert(0, str(HB.parent / "color_r1"))

import numpy as np, job, meshops
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

only = set(sys.argv[1].split(",")) if len(sys.argv) > 1 else {"islands", "outside", "autocheck", "hair", "saw"}
CK = HB / "work/checks"; CK.mkdir(exist_ok=True, parents=True)
FIN = HB / "final_r1e.npz"
py = sys.executable; ROOT = job.ROOT
z = np.load(FIN); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
prot = z["protect"].astype(bool)
rep = {}
h = job.head()

if "islands" in only:
    A = meshops.face_areas(V, F); fa, fb, _ = meshops.face_adjacency(F, len(V))
    same = L[fa] == L[fb]
    n, comp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F),) * 2),
                                   directed=False)
    ca = np.bincount(comp, A, n); cl = np.zeros(n, np.int64); cl[comp] = L
    cp = np.bincount(comp, prot.astype(float), n) > 0
    out = {}
    for i in range(4):
        m = cl == i
        out[job.NAMES[i]] = {"pieces": int(m.sum()), "lt_0.5mm2": int((m & (ca < 0.5) & ~cp).sum()),
                             "lt_1.5mm2": int((m & (ca < 1.5) & ~cp).sum()),
                             "designed_pieces": int((m & cp).sum()),
                             "largest_mm2": [round(float(x), 1) for x in np.sort(ca[m])[::-1][:6]]}
    rep["islands"] = out
    print("islands", json.dumps(out), flush=True)

if "outside" in only:
    zb = np.load(HB.parent / "color_r1d/final_r1d.npz"); Lb = zb["l"].astype(np.int64)
    orig = z["orig_r1d"].astype(np.int64); A = meshops.face_areas(V, F)
    chg = L != Lb[orig]
    c = V[F].mean(1); q = c - h["origin"]; a = q @ h["right"]; b = q @ h["up"]; hn = q @ h["normal"]
    SC = job.s0()["scale"]; mi = json.load(open(job.JOBD / "intake/measure.json"))["heads"]["person1"]
    mL = np.array(mi["mouth"]["left_uv"]) * SC; mR = np.array(mi["mouth"]["right_uv"]) * SC; mc = (mL + mR) / 2
    eyes = (np.abs(np.abs(a) - 8.9) < 5.0) & (np.abs(b - 0.2) < 2.6)
    brows = (np.abs(a) > 1.0) & (np.abs(a) < 16.0) & (b > 1.4) & (b < 8.5)
    mou = (np.abs(a - mc[0]) < 13.0) & (b > mc[1] - 6.0) & (b < mc[1] + 9.5)
    box = (eyes | brows | mou) & (hn > -8)
    rep["outside"] = {"changed_mm2_total": round(float(A[chg].sum()), 3),
                      "changed_mm2_eyes_box": round(float(A[chg & eyes].sum()), 3),
                      "changed_mm2_brows_box": round(float(A[chg & brows].sum()), 3),
                      "changed_mm2_moustache_box": round(float(A[chg & mou].sum()), 3),
                      "changed_mm2_outside_boxes": round(float(A[chg & ~box].sum()), 4)}
    print("outside", json.dumps(rep["outside"]), flush=True)

if "autocheck" in only:
    np.save(CK / "protect.npy", prot)
    r = subprocess.run([py, str(ROOT / "scripts/autocheck.py"), str(FIN), "--palette", str(job.W / "palette.json"),
                        "--protect", str(CK / "protect.npy"), "--report", str(CK / "autocheck.json"),
                        "--sheet", str(CK / "autocheck_sheet")], capture_output=True, text=True)
    print(r.stdout[-2500:], r.stderr[-1500:], flush=True)
    try:
        a = json.load(open(CK / "autocheck.json"))
        rep["autocheck"] = {k: a[k] for k in a if k in ("summary", "counts", "n_findings", "leaks", "by_kind")} or \
            {"keys": list(a)[:12]}
    except Exception as e:  # noqa: BLE001
        rep["autocheck"] = {"error": str(e)}

if "hair" in only:
    r = subprocess.run([py, str(ROOT / "scripts/hair_edge_score.py"), str(FIN), "--palette", str(job.W / "palette.json"),
                        "--names", ",".join(job.NAMES), "--style", "semi_real", "--report", str(CK / "hair_edge.json"),
                        "--sheet", str(CK / "hair_edge")], capture_output=True, text=True)
    print(r.stdout[-3000:], r.stderr[-1500:], flush=True)
    rep["hair_edge"] = {"exit": r.returncode, "tail": r.stdout.strip().splitlines()[-6:]}

if "saw" in only:
    o, U = h["origin"], h["up"]
    zones = {"head": (o + U * 4.0, 34.0), "neck_mala": (np.array([V[:, 0].mean(), V[:, 1].min() + 20, 52.0]), 30.0)}
    rep["sawtooth"] = {}
    for nm, (p, half) in zones.items():
        fy = h["yaw"]
        views = ";".join(f"{fy + y:.0f},{e}" for y, e in ((0, 0), (30, 0), (-30, 0), (60, 0), (-60, 0), (90, 0), (-90, 0),
                                                          (0, 35), (0, -35)))
        r = subprocess.run([py, str(ROOT / "scripts/view_sawtooth.py"), str(FIN), "--at", ",".join(f"{x:.3f}" for x in p),
                            "--half", str(half), "--ppm", "50", f"--views={views}", "--name", nm,
                            "--marks", str(CK / f"saw_{nm}.png"), "--json", str(CK / f"saw_{nm}.json")],
                           capture_output=True, text=True)
        print(nm, r.stdout[-1500:], r.stderr[-800:], flush=True)
        rep["sawtooth"][nm] = {"exit": r.returncode, "tail": r.stdout.strip().splitlines()[-3:]}

if "fragile" in only:
    mj = json.load(open(job.W / "mala.json")); C = np.array([b["c"] for b in mj["beads"]])
    lo = C.min(0) - 4; hi = C.max(0) + 4
    r = subprocess.run([py, str(ROOT / "scripts/fragile_gate.py"), str(FIN), "-o", str(CK / "fragile"), "--tilt-x", "-45",
                        "--box", *[f"{x:.2f}" for x in (lo[0], hi[0], lo[1], hi[1], lo[2], hi[2])]],
                       capture_output=True, text=True)
    print(r.stdout[-3000:], r.stderr[-1500:], flush=True)
    rep["fragile"] = {"exit": r.returncode, "tail": r.stdout.strip().splitlines()[-8:]}
json.dump(rep, open(HB / "work/checks.json", "w"), indent=1, default=str)
print("done")
