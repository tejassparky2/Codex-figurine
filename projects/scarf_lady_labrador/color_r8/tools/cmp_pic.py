"""cmp_pic.py OUT.jpg MESH:LABEL [MESH:LABEL ...] : the r8b compare layout, made reusable (r8d).
Row 1: approved art eyes | first mesh at 0.  Row 2: first mesh at L35 / R35.  Then one row per extra mesh (0 / L35 / R35, smaller).
Last row: approved bust r3n bride eyes.  Renders with color_r5/tools/pics.py --noclay (box B = both eyes, face frame view)."""
import sys, os, subprocess
import cv2, numpy as np
J = "C:/Users/tejas/Documents/figurines/projects/scarf_lady_labrador/"; P = sys.executable
B = "-40.5,-23.5,-42,-32,117.5,127.5"; H = 560
out = sys.argv[1]; items = [a.rsplit(":", 1) for a in sys.argv[2:]]
art = cv2.imread(J + "color_r8/work/art_eyes.jpg"); art = cv2.resize(art, (art.shape[1] * H // art.shape[0], H))
cv2.putText(art, "approved art: iris d / eye width 0.35 (her right) 0.39 (her left)", (10, 30), 0, .8, (0, 0, 255), 2)
g = cv2.imread("C:/Users/tejas/Documents/figurines/projects/couple_bust_glasses_saree/color_r3n/renders/eyes.jpg")
gb = g[1240:1860, :]; gb = cv2.resize(gb, (gb.shape[1] * H // gb.shape[0], H)); cv2.putText(gb, "approved bust r3n bride", (10, H - 15), 0, .9, (0, 0, 255), 2)
rows = []
for i, (mesh, lab) in enumerate(items):
    tmp = out.replace(".jpg", f"_m{i}.jpg")
    subprocess.run([P, J + "color_r5/tools/pics.py", tmp, mesh, "--noclay", "--size", "1000x560", f"{lab}_0:0:{B}", f"{lab}_L35:35:{B}", f"{lab}_R35:-35:{B}"],
                   check=True, stdout=subprocess.DEVNULL, cwd=J)
    m = cv2.imread(tmp)
    if i == 0:
        rows += [np.hstack([art, m[:, :1000]]), m[:, 1000:3000]]
    else:
        rows.append(m)
    os.remove(tmp)
rows.append(gb)
w = max(r.shape[1] for r in rows); pad = lambda x: cv2.copyMakeBorder(x, 0, 0, 0, w - x.shape[1], cv2.BORDER_CONSTANT, value=(255, 255, 255))
cv2.imwrite(out, np.vstack([pad(r) for r in rows]), [1, 88]); print(out)
