"""krishna r1c checks (copy of color_r1b/s9b_checks.py, paths -> color_r1c, FIN env = work file). krishna color_r1 s9: measured checks on work/krishna_r1.npz (renders-only round: no export, no slice). Copied from
seated_sweatshirt_mala/color_r1/s9_checks.py, 6 labels, + clay_check (PROVEN B1b) + fragile boxes for the feather, flute,
earrings and crown at the planned tilt (0 = straight).
usage: s9_checks.py [only=mesh,islands,autocheck,hair,saw,clay,fragile]"""
import sys, json, subprocess
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0] + "/color_r1")
import numpy as np, job, meshops
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

only = set(sys.argv[1].split(",")) if len(sys.argv) > 1 else {"mesh", "islands", "autocheck", "hair", "saw", "clay", "fragile"}
CK = job.H.parent / "color_r1c/check"; CK.mkdir(exist_ok=True)
import os; FIN = job.H.parent / ("color_r1c/work/" + os.environ.get("FIN", "krishna_r1c.npz"))
py = sys.executable; ROOT = job.ROOT
z = np.load(FIN); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
prot = z["protect"].astype(bool)
_tag = "_".join(sorted(only)); rep = {}
h = job.head()
PAL = ",".join(job.PREVIEW_HEX)
json.dump({"palette": job.PREVIEW_HEX}, open(job.W / "palette.json", "w"))

if "mesh" in only:
    _, _, cnt = meshops.unique_edges(F, len(V))
    rep["mesh"] = {"faces": int(len(F)), "open_edges": int((cnt == 1).sum()), "nonmanifold_edges": int((cnt > 2).sum()),
                   "bodies": int(meshops.body_count(F, len(V)))}
    print("mesh", rep["mesh"], flush=True)
if "islands" in only:
    A = meshops.face_areas(V, F); fa, fb, _ = meshops.face_adjacency(F, len(V))
    same = L[fa] == L[fb]
    n, comp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F),) * 2), directed=False)
    ca = np.bincount(comp, A, n); cl = np.zeros(n, np.int64); cl[comp] = L
    cp = np.bincount(comp, prot.astype(float), n) > 0
    out = {}
    for i in range(6):
        m = cl == i
        out[job.NAMES[i]] = {"pieces": int(m.sum()), "lt_0.5mm2": int((m & (ca < 0.5) & ~cp).sum()),
                             "lt_1.5mm2": int((m & (ca < 1.5) & ~cp).sum()), "designed_pieces": int((m & cp).sum()),
                             "largest_mm2": [round(float(x), 1) for x in np.sort(ca[m])[::-1][:5]]}
    rep["islands"] = out
    print("islands", json.dumps(out), flush=True)
if "autocheck" in only:
    np.save(CK / "protect.npy", prot)
    r = subprocess.run([py, str(ROOT / "scripts/autocheck.py"), str(FIN), "--palette", str(job.W / "palette.json"),
                        "--protect", str(CK / "protect.npy"), "--report", str(CK / "autocheck.json"),
                        "--sheet", str(CK / "autocheck_sheet")], capture_output=True, text=True)
    print(r.stdout[-2500:], r.stderr[-1500:], flush=True)
    rep["autocheck"] = {"exit": r.returncode, "tail": r.stdout.strip().splitlines()[-8:]}
if "hair" in only:
    r = subprocess.run([py, str(ROOT / "scripts/hair_edge_score.py"), str(FIN), "--palette", str(job.W / "palette.json"),
                        "--names", ",".join(job.NAMES), "--style", "semi_real", "--report", str(CK / "hair_edge.json"),
                        "--sheet", str(CK / "hair_edge")], capture_output=True, text=True)
    print(r.stdout[-3000:], r.stderr[-1500:], flush=True)
    rep["hair_edge"] = {"exit": r.returncode, "tail": r.stdout.strip().splitlines()[-8:]}
if "saw" in only:
    o, U = h["origin"], h["up"]; fy = h["yaw"]
    rep["sawtooth"] = {}
    views = ";".join(f"{fy + y:.0f},{e}" for y, e in ((0, 0), (30, 0), (-30, 0), (60, 0), (-60, 0), (0, 35), (0, -35)))
    for nm, (p, half) in {"face": (o + U * 1.0, 16.0)}.items():
        r = subprocess.run([py, str(ROOT / "scripts/view_sawtooth.py"), str(FIN), "--at=" + ",".join(f"{x:.3f}" for x in p),
                            "--half", str(half), "--ppm", "50", f"--views={views}", "--name", nm,
                            "--marks", str(CK / f"saw_{nm}.png"), "--json", str(CK / f"saw_{nm}.json")], capture_output=True, text=True)
        print(nm, r.stdout[-1500:], r.stderr[-800:], flush=True)
        rep["sawtooth"][nm] = {"exit": r.returncode, "tail": r.stdout.strip().splitlines()[-4:]}
if "clay" in only:
    r = subprocess.run([py, str(ROOT / "scripts/clay_check.py"), str(FIN), str(CK / "clay"), "--palette", PAL,
                        "--relief-labels", "3"], capture_output=True, text=True)
    print(r.stdout[-3000:], r.stderr[-1500:], flush=True)
    rep["clay_check"] = {"exit": r.returncode, "tail": r.stdout.strip().splitlines()[-12:]}
if "fragile" in only:
    rep["fragile"] = {}
    boxes = {"feather": (-6, 17, -12, 4, 104, 131), "flute": (-26, 32, -28, 2, 34, 88), "earrings": (-26, 17, -4, 10, 68, 92),
             "crown": (-30, 30, -20, 26, 96, 126)}
    for nm, b in boxes.items():
        r = subprocess.run([py, str(ROOT / "scripts/fragile_gate.py"), str(FIN), "-o", str(CK / f"fragile_{nm}"), "--tilt-x", "0",
                            "--box", *[str(x) for x in b]], capture_output=True, text=True)
        print(nm, r.stdout[-2500:], r.stderr[-1000:], flush=True)
        rep["fragile"][nm] = {"exit": r.returncode, "tail": r.stdout.strip().splitlines()[-10:]}
json.dump(rep, open(CK / f"checks_{_tag}.json", "w"), indent=1, default=str)
