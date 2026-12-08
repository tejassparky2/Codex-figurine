"""color_r1 s9f: the two view islands the gate autocheck still flags after s9e (cuff orange-in-blue at the boy's
sleeve (51.64,-30.0,95.33), white-in-blue at the dad's back sock (-19.14,56.33,39.13); turned-frame points from
the gate's autocheck json).  Forcing faces within a radius (s9e v1) notched the cuff band and the sock edge
(check4/forced.png), so here the shared autocheck --fix repairs them in image space, unlocked ONLY within R mm of
the two points (everything else, and every protected face, locked).
usage: s9f_spotfix.py in.npz out.npz report_dir [R=2.5]"""
import sys, json, subprocess
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
PY = r"C:\Users\tejas\.venvs\e3d\Scripts\python.exe"
src, dst, rdir = sys.argv[1], sys.argv[2], Path(sys.argv[3]); R = float(sys.argv[4]) if len(sys.argv) > 4 else 2.5
rdir.mkdir(parents=True, exist_ok=True)
PTS = [(51.64, -30.0, 95.33), (-19.14, 56.33, 39.13)]
z = np.load(src); V = z["v"].astype(float); F = z["f"].astype(np.int64)
c = V[F].mean(1); tr = cKDTree(c)
free = np.zeros(len(F), bool)
for p in PTS:
    free[tr.query_ball_point(p, R)] = True
lock = ~free | z["protect"].astype(bool)
np.save(rdir / "lock.npy", lock)
(rdir / "palette.json").write_text(json.dumps({"palette": ["#E6BAA8", "#0E0E10", "#FFFFFF", "#01387B", "#F9A800"]}))
cmd = [PY, "scripts/autocheck.py", src, "--palette", str(rdir / "palette.json"), "--protect", str(rdir / "lock.npy"),
       "--kinds", "island,strand", "--fix", dst, "--rounds", "2", "--report", str(rdir / "autofix.json")]
r = subprocess.run(cmd)
zo = np.load(dst); ch = zo["l"] != z["l"]
T = V[F]; A = 0.5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
info = {"free_faces": int(free.sum()), "changed_faces": int(ch.sum()), "changed_mm2": round(float(A[ch].sum()), 3),
        "locked_changed": int((ch & lock).sum()), "exit": r.returncode}
print(json.dumps(info)); json.dump(info, open(rdir / "s9f.json", "w"), indent=1)
