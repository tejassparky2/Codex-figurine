"""front face-frame grid of one eye: python tools/a18l_front.py FILE EYE OUT.npy -> LB grid (60 px/mm, 8 mm half, centred on iris)"""
import sys, json
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "projects/seated_sweatshirt_mala/color_r1/tools")); sys.path.insert(0, "tools")
import hmap
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
def front(V, F, lb, nm, half=8.0, ppm=60):
    e = json.load(open("a3b_eyes.json"))["eyes"][nm]; ic = np.array(e["iris_c_ab"]); rl = V[F].mean(1) - o
    keep = (np.abs(rl @ eu - ic[0]) < half + 1.5) & (np.abs(rl @ ev - ic[1]) < half + 1.5) & (rl @ en > -8)
    g = hmap.grid(V, F, keep, o, eu, ev, en, ab=tuple(ic), half=half, ppm=ppm); hit = g["fid"] >= 0
    return np.where(hit, lb[np.clip(g["fid"], 0, None)], -1), g
if __name__ == "__main__":
    z = np.load(sys.argv[1]); LB, g = front(z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64), sys.argv[2]); np.save(sys.argv[3], LB.astype(np.int8))
