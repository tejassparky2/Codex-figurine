"""color_r1 s9: view-only leaks (gate autocheck: 19 leaks >= 0.5 mm2, mostly skin strands at the dad's back collar,
the hems and the cuffs) fixed with the shared autocheck --fix (kinds island,strand,contact; never jaggy) on the TURNED
mesh (the orientation the gate checks), as the saree job did (couple_green_saree/color_r1/s8_autofix.py).
Locked (never changed): every protected face (designed eyes, lash, brows, teeth, watches, ball) + the dad's whole face
and hairline (csmoothed in s8) + the boy's forehead hairline (s8) and mouth.  Then s9b_despeckle.py merges the specks
autocheck leaves in the mesh.
usage: s9_autofix.py turned.npz TURN_DEG out.npz report_dir"""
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
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"]; P = z["person"]
m = z["protect"].astype(bool).copy()
c_, s_ = np.cos(np.radians(turn)), np.sin(np.radians(turn))
R = np.array([[c_, s_, 0], [-s_, c_, 0], [0, 0, 1]])
cw = V[F].mean(1) @ R.T + np.array([0, 0, 1.0])               # intake frame (the soles cut lowered z by 1.0)


def box(x0, x1, y0, y1, z0, z1):
    return ((cw[:, 0] > x0) & (cw[:, 0] < x1) & (cw[:, 1] > y0) & (cw[:, 1] < y1) & (cw[:, 2] > z0)
            & (cw[:, 2] < z1))


head = (box(-40, 6, -52, -18, 126, 182) & (P == 0)) | (box(-40, 6, -52, 12, 158.5, 182) & (P == 0))
head |= (box(2, 52, -45, 14, 143.8, 172) & (P == 1)) | (box(20, 36, -40, -20, 121, 130) & (P == 1))
m |= head
np.save(rdir / "protect.npy", m)
pal = rdir / "palette.json"
pal.write_text(json.dumps({"palette": ["#E6BAA8", "#0E0E10", "#FFFFFF", "#01387B", "#F9A800"]}))
cmd = [PY, str(ROOT / "scripts/autocheck.py"), src_npz, "--palette", str(pal), "--protect", str(rdir / "protect.npy"),
       "--kinds", "island,strand,contact", "--fix", dst, "--rounds", "3", "--report", str(rdir / "autofix.json")]
print(" ".join(cmd))
r = subprocess.run(cmd, check=False)
zo = np.load(dst)
ch = zo["l"] != L if len(zo["l"]) == len(L) else None
T = V[F]; area = 0.5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
N = "skin black white blue orange".split()
info = {"locked_faces": int(m.sum()), "head_faces": int(head.sum()), "exit": r.returncode,
        "changed_mm2": None if ch is None else round(float(area[ch].sum()), 2),
        "changed_by": None if ch is None else {f"{N[a]}->{N[b]}": round(float(area[ch & (L == a) & (zo['l'] == b)].sum()), 2)
                                                for a in range(5) for b in range(5)
                                                if a != b and (ch & (L == a) & (zo["l"] == b)).any()},
        "locked_changed": None if ch is None else int((ch & m).sum()), "seconds": round(time.time() - t0, 1)}
json.dump(info, open(rdir / "s9.json", "w"), indent=1)
print(json.dumps(info))
