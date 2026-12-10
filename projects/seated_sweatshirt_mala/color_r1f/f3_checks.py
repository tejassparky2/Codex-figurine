"""color_r1f f3 (= color_r1e/e3_checks.py on final_r1f.npz, outside = vs r1e): islands, changed area outside the
eye boxes, view_sawtooth on the eyes (50 px/mm, 9 views) and on the head.
out: work/checks.json, work/checks/saw_*.{png,json}.  usage: f3_checks.py [only=islands,outside,saw]"""
import sys, json, subprocess
from pathlib import Path
HF = Path(__file__).resolve().parent
sys.path.insert(0, str(HF.parent / "color_r1"))
import numpy as np, job, meshops  # noqa: E402
from scipy.sparse import coo_matrix  # noqa: E402
from scipy.sparse.csgraph import connected_components  # noqa: E402

only = set(sys.argv[1].split(",")) if len(sys.argv) > 1 else {"islands", "outside", "saw"}
CK = HF / "work/checks"; CK.mkdir(exist_ok=True, parents=True)
FIN = HF / "final_r1f.npz"; py = sys.executable; ROOT = job.ROOT
z = np.load(FIN); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
prot = z["protect"].astype(bool); rep = {}; h = job.head()

if "islands" in only:
    A = meshops.face_areas(V, F); fa, fb, _ = meshops.face_adjacency(F, len(V))
    nb, _ = connected_components(coo_matrix((np.ones(len(fa)), (fa, fb)), shape=(len(F),) * 2), directed=False)
    same = L[fa] == L[fb]
    n, comp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F),) * 2), directed=False)
    ca = np.bincount(comp, A, n); cl = np.zeros(n, np.int64); cl[comp] = L
    cp = np.bincount(comp, prot.astype(float), n) > 0
    out = {"bodies": int(nb)}
    for i in range(4):
        m = cl == i
        out[job.NAMES[i]] = {"pieces": int(m.sum()), "lt_0.5mm2": int((m & (ca < 0.5) & ~cp).sum()),
                             "lt_1.5mm2": int((m & (ca < 1.5) & ~cp).sum()), "designed_pieces": int((m & cp).sum()),
                             "largest_mm2": [round(float(x), 1) for x in np.sort(ca[m])[::-1][:6]]}
    rep["islands"] = out; print("islands", json.dumps(out), flush=True)

if "outside" in only:
    zb = np.load(HF.parent / "color_r1e/final_r1e.npz"); Lb = zb["l"].astype(np.int64)
    orig = z["orig_r1e"].astype(np.int64); A = meshops.face_areas(V, F); chg = L != Lb[orig]
    c = V[F].mean(1); q = c - h["origin"]; a = q @ h["right"]; b = q @ h["up"]; hn = q @ h["normal"]
    eyes = (np.abs(np.abs(a) - 8.9) < 5.0) & (np.abs(b - 0.2) < 2.6) & (hn > -8)
    rep["outside"] = {"changed_mm2_total": round(float(A[chg].sum()), 4),
                      "changed_mm2_eyes_box": round(float(A[chg & eyes].sum()), 4),
                      "changed_mm2_outside_eye_boxes": round(float(A[chg & ~eyes].sum()), 4),
                      "geometry_moved_vertices": "n/a (refine/cut only add vertices on the surface)"}
    print("outside", json.dumps(rep["outside"]), flush=True)

if "saw" in only:
    o, U = h["origin"], h["up"]
    zones = {"eyes": (o + U * 0.3, 14.0), "head": (o + U * 4.0, 34.0)}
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
json.dump(rep, open(HF / "work/checks.json", "w"), indent=1, default=str)
print("done")
