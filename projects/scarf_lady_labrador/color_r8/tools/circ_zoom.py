"""circ_zoom.py OUT.jpg MESH:LABEL [MESH:LABEL ...] : owner circles of 2026-12-21 on renders/r8d/compare_same_scale.jpg, yaw 0, the SAME
scale (pics.py box B at 1340x750, as compare_same_scale), each circle cropped and enlarged x2.5; one row per circle, one column per mesh."""
import sys, os, subprocess, cv2, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); J = os.path.dirname(os.path.dirname(HERE)); P = sys.executable
B = "-40.5,-23.5,-42,-32,117.5,127.5"
CIRC = {"(5) her right outer corner": (250, 520), "(4) her right brow inner end": (560, 330), "(1) her left brow top": (1010, 80), "(2)(3) her left inner corner + brow end": (870, 220)}
tiles = []
for k, ml in enumerate(sys.argv[2:]):
    m, lab = ml.split(":"); tmp = os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), f"_cz{k}.jpg")
    subprocess.run([P, os.path.join(J, "color_r5", "tools", "pics.py"), tmp, m, "--noclay", "--size", "1340x750", f"s:0:{B}"], capture_output=True, check=True)
    im = cv2.imread(tmp); os.remove(tmp); h = im.shape[0] - 750; col = []
    for name, (x, y) in CIRC.items():
        x0, y0 = max(0, x - 170), max(0, y + h - 90); c = im[y0:y0 + 180, x0:x0 + 340]; c = cv2.resize(c, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)
        cv2.putText(c, f"{lab}  {name}", (8, 26), 0, 0.8, (0, 0, 220), 2); col.append(c)
    tiles.append(np.vstack(col))
cv2.imwrite(sys.argv[1], np.hstack(tiles)); print(sys.argv[1])
