"""color_r1b stage 8: the leaks that only exist in a VIEW (a border seen edge-on at a drapery fold, a hem edge at the
silhouette: check_r1b/v_dhoti.png) fixed with the shared autocheck --fix (memory auto-check-before-sending; the gate's
own kinds island/strand/contact, never jaggy) on the TURNED part, i.e. in the orientation the gate checks.
Locked (never changed): every designed face (the soled model's protect via `src`: eyes, lash, brows, bindi, sindoor,
nath, the s5b back borders, the s5c flips are not locked), his glasses' fuse fill (new faces, frame colour) and BOTH
HEADS whole (the face boxes of s6_cleanup_cfg): r3 of the gown couple lost both eyes to an unlocked autocheck --fix
(LESSONS), and the faces here are designed in s4b / s5c instead.
usage: s8_autofix.py turned.npz TURN_DEG out.npz report_dir"""
import sys, json, subprocess, time
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
ROOT = H.parents[2]
PY = r"C:\Users\tejas\.venvs\e3d\Scripts\python.exe"

src_npz, turn, dst, rdir = sys.argv[1], float(sys.argv[2]), sys.argv[3], Path(sys.argv[4])
rdir.mkdir(parents=True, exist_ok=True)
t0 = time.time()
z = np.load(src_npz)
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"]; s = z["src"]
pr = np.load(H / "work/soled.npz")["protect"].astype(bool)
m = np.zeros(len(F), bool); m[s >= 0] = pr[s[s >= 0]]; m[(s < 0) & (L == 1)] = True
c_, s_ = np.cos(np.radians(turn)), np.sin(np.radians(turn))
R = np.array([[c_, s_, 0], [-s_, c_, 0], [0, 0, 1]])
cw = V[F].mean(1) @ R.T + np.array([0, 0, 1.0])               # face centres in the WORKING frame
cfg = json.load(open(H / "work/cleanup.json"))
head = np.zeros(len(F), bool)
for x0, x1, z0, z1 in cfg["specks"]["face_boxes"]:
    head |= (cw[:, 0] >= x0) & (cw[:, 0] <= x1) & (cw[:, 2] >= z0) & (cw[:, 2] <= z1)
m |= head
np.save(rdir / "protect.npy", m)
pal = rdir / "palette.json"
pal.write_text(json.dumps({"palette": ["#E6BAA8", "#0E0E10", "#FFFFFF", "#FFCC33", "#00B51B", "#BB1D11"]}))
cmd = [PY, str(ROOT / "scripts/autocheck.py"), src_npz, "--palette", str(pal), "--protect", str(rdir / "protect.npy"),
       "--kinds", "island,strand,contact", "--fix", dst, "--rounds", "3", "--report", str(rdir / "autofix.json")]
print(" ".join(cmd))
r = subprocess.run(cmd, check=False)
zo = np.load(dst)
ch = zo["l"] != L if len(zo["l"]) == len(L) else None
T = V[F]; area = 0.5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
info = {"locked_faces": int(m.sum()), "head_faces": int(head.sum()), "exit": r.returncode,
        "changed_mm2": None if ch is None else round(float(area[ch].sum()), 2),
        "changed_by": None if ch is None else {f"{a}->{b}": round(float(area[ch & (L == a) & (zo['l'] == b)].sum()), 2)
                                                for a in range(6) for b in range(6)
                                                if a != b and (ch & (L == a) & (zo["l"] == b)).any()},
        "locked_changed": None if ch is None else int((ch & m).sum()), "seconds": round(time.time() - t0, 1)}
json.dump(info, open(rdir / "s8.json", "w"), indent=1)
print(json.dumps(info))
