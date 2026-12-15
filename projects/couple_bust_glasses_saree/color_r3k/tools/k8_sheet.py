"""k8_sheet.py OUT.jpg: art crop | r3i | r3k | clay, both bride eyes at her front (yaw 72.2) and +-30, lit.
The clay tile at the front carries the fitted disc: it is drawn by painting the faces within 0.035 mm of the disc
circle (eye frame of the k4 specs) red on the grey mesh."""
import sys, json
from pathlib import Path
import numpy as np
from PIL import Image
J = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(J / "color_r1" / "tools"))
import rv  # noqa: E402
def look(p, ring=False):
    z = np.load(p); l_ = z["l"].copy(); V = z["v"].astype(np.float32); F = z["f"].astype(np.int64)
    if "brush_gold" in z.files: l_[z["brush_gold"].astype(bool)] = 6
    return rv.Look(V, F, l_)
a = look(J / "color_r3i/parts/bride.npz"); b = look(J / "color_r3k/parts/bride.npz")
zb = np.load(J / "color_r3k/parts/bride.npz"); V = zb["v"].astype(np.float64); F = zb["f"].astype(np.int64); C = V[F].mean(1)
lr = np.zeros(len(F), np.int64)                               # "clay with disc": skin everywhere, ring red (label 7)
specs = {k: json.load(open(J / f"color_r3k/tools/k4_eye_{k}.json")) for k in ("l", "r")}
for k, sp in specs.items():
    cam = sp["camera"]; o, R, U, N = (np.asarray(cam[q], float) for q in ("origin", "right", "up", "normal")); d = sp["disc"]
    q = C - o; rad = np.hypot(q @ R - d["cx"], q @ U - d["cy"])
    lr[(np.abs(rad - d["r"]) < 0.035) & (np.abs(q @ N) < 2.5)] = 7
c = rv.Look(V.astype(np.float32), F, lr)
art = Image.open(J / "approved/couple_bust_nobindi_4k.png").convert("RGB")
crops = {"l": (1845, 925, 2025, 1045), "r": (2060, 950, 2290, 1075)}
tiles = []; S = 420
for k, nm in (("l", "viewer-left eye"), ("r", "viewer-right eye")):
    p = np.asarray(specs[k]["camera"]["origin"], float)
    for dy in (0, -30, 30):
        ac = art.crop(crops[k]); ac = ac.resize((S, int(S * ac.height / ac.width)), Image.LANCZOS); t0 = Image.new("RGB", (S, S), "white"); t0.paste(ac, (0, (S - ac.height) // 2))
        tiles.append(rv.label(t0, f"art {nm}"))
        for kk, tag, mode in ((a, "r3i", "lit"), (b, "r3k", "lit"), (c, "clay + fitted disc", "lit")):
            im, _ = kk.shot(p + np.array([0, 0, 0.3]), 3.6, 72.2 + dy, 0, S, mode=mode)
            tiles.append(rv.label(im.convert("RGB"), f"{tag} {nm} yaw {dy:+d}"))
rv.grid(tiles, 4).save(sys.argv[1], quality=92); print("wrote", sys.argv[1])
