"""l4_ba.py OUT.jpg BEFORE.npz AFTER.npz [--fast] [--size 600x600] name:yaw:box ... : rows per shot = clay | before paint | after paint (quick_render)."""
import sys, subprocess, tempfile, cv2, numpy as np
R = "C:/Users/tejas/Documents/figurines"; P = "C:/Users/tejas/.venvs/e3d/Scripts/python.exe"; a = sys.argv[1:]; fast = "--fast" in a; a = [x for x in a if x != "--fast"]
size = "600x600"
if "--size" in a: size = a[a.index("--size") + 1]; a.remove("--size"); a.remove(size)
out, m0, m1, shots = a[0], a[1], a[2], a[3:]; t = tempfile.mkdtemp()
for tag, mesh, clay in (("c", m0, 1), ("p", m0, 0), ("q", m1, 0)):
    c = [P, R + "/scripts/quick_render.py", t + "/" + tag, mesh, "--pal", R + "/projects/scarf_lady_labrador/JOB.yaml", "--size", size] + sum([["--shot", s] for s in shots], []) + (["--clay"] if clay else []) + (["--fast"] if fast else [])
    subprocess.run(c, check=True, stdout=subprocess.DEVNULL)
rows = []
for s in shots:
    n = s.split(":")[0]; r = np.hstack([cv2.imread(f"{t}/{k}_{n}.png") for k in "cpq"]); cv2.putText(r, n + "  clay | before | after", (8, 24), 0, .7, (0, 0, 255), 2); rows.append(r)
cv2.imwrite(out, np.vstack(rows), [1, 90]); print(out)
