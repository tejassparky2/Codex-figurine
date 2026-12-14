"""Render ChatGPT Clay QA masks (masks2_TAG_WHO.npz) over the grey clay.  usage: render2.py SRC.npz TAG
Rows: paint | masks (brow BLUE, upper_lid MAGENTA, eyeball CYAN, lower_lid_rim ORANGE, hair_strand GOLD,
hair_mass GREEN, blocked frame RED) | flags on paint (unpainted clay BLUE, paint off its clay MAGENTA)."""
import sys, json
from pathlib import Path
import numpy as np
OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT / "projects/couple_green_saree/color_v8"))
import rv
src, tag = sys.argv[1], sys.argv[2]
Z = np.load(src); V = Z["v"]; F = Z["f"]; L = Z["l"].astype(np.int16)
heads = json.load(open(ROOT / "projects/couple_green_saree/color_v8/work/heads.json"))
for who in ("groom", "bride"):
    z = np.load(OUT / f"masks2_{tag}_{who}.npz"); idx = z["idx"]
    sub = F[idx]; uv, inv = np.unique(sub, return_inverse=True)
    v = V[uv]; f = inv.reshape(-1, 3); lab = L[idx]
    h = heads[who]; U = np.asarray(h["up"]); yaw = h["yaw_deg"]
    mid = 0.5 * (np.asarray(h["eye_l"]["iris"]) + np.asarray(h["eye_r"]["iris"]))
    mk = np.full(len(f), rv.GREY, np.int16)
    mk[z["hair_mass"]] = 4; mk[z["hair_strand"]] = 3; mk[z["lower_lid_rim"]] = 10; mk[z["brow_ridge"]] = 7
    mk[z["upper_lid"]] = 8; mk[z["eyeball"]] = 9; mk[z["blocked"]] = 5
    fl = lab.copy(); fl[z["off"]] = 8; fl[z["unpainted"]] = 7
    look = rv.Look(v, f, lab)
    for name, cen, half, views in (("face", mid + U * 1.5, 7.5, ((0, 0), (0, 25), (0, -20), (35, 0), (-35, 0))),
                                   ("hair", mid + U * 6.0, 14.0, ((0, 0), (0, 35), (0, 70), (50, 15), (-50, 15)))):
        tiles = []
        for Lx, t in ((lab, "paint"), (mk, "masks"), (fl, "flags")):
            look.set_labels(Lx)
            for dy, el in views:
                im, _ = look.shot(cen, half, yaw + dy, el, 420, mode="lit")
                tiles.append(rv.label(im, f"GPT {tag} {who} {t} y{dy:+d} e{el}"))
        rv.grid(tiles, len(views)).save(OUT / f"view2_{tag}_{who}_{name}.jpg", quality=88)
        print("wrote", OUT / f"view2_{tag}_{who}_{name}.jpg", flush=True)
