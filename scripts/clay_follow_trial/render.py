"""Render the toolkit's clay masks and flagged faces over the grey clay (read-only use of color_v8/rv.py).
usage: render.py TAG [TAG...]  -> scripts/clay_follow_trial/view_TAG_WHO_{face,hair}.jpg
Rows: 1 paint (lit) | 2 toolkit masks on grey clay | 3 flags on the paint.
Mask colours: brow_ridge BLUE, upper_lid MAGENTA, eyeball (sphere fit) CYAN, lower_lid_rim ORANGE,
hair_strand GOLD, hair_mass GREEN.  Flags: unpainted clay BLUE, white on lower_lid_rim ORANGE,
white near the eyes outside the fitted eyeball MAGENTA."""
import sys, json
from pathlib import Path
import numpy as np
OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT / "projects/couple_green_saree/color_v8"))
import rv
from PIL import Image

heads = json.load(open(ROOT / "projects/couple_green_saree/color_v8/work/heads.json"))
for tag in sys.argv[1:]:
    for who in ("groom", "bride"):
        p = OUT / f"masks_{tag}_{who}.npz"
        if not p.exists():
            continue
        z = np.load(p)
        v, f, lab = z["v"], z["f"], z["l"].astype(np.int16)
        h = heads[who]
        U = np.asarray(h["up"]); yaw = h["yaw_deg"]
        mid = 0.5 * (np.asarray(h["eye_l"]["iris"]) + np.asarray(h["eye_r"]["iris"]))
        mk = np.full(len(f), rv.GREY, np.int16)
        mk[z["hair_mass"]] = 4; mk[z["hair_strand"]] = 3
        mk[z["lower_lid_rim"]] = 10; mk[z["brow_ridge"]] = 7; mk[z["upper_lid"]] = 8; mk[z["eyeball"]] = 9
        fl = lab.copy()
        fl[z["white_off"]] = 8; fl[z["lower_lid_rim"] & (lab == 2)] = 10; fl[z["unpainted"]] = 7
        look = rv.Look(v, f, lab)
        for name, cen, half, views in (
                ("face", mid + U * 1.5, 7.5, ((0, 0), (0, 25), (0, -20), (35, 0), (-35, 0))),
                ("hair", mid + U * 6.0, 14.0, ((0, 0), (0, 35), (0, 70), (50, 15), (-50, 15)))):
            rows = []
            for L, t in ((lab, "paint"), (mk, "masks"), (fl, "flags")):
                look.set_labels(L)
                tiles = []
                for dy, el in views:
                    im, _ = look.shot(cen, half, yaw + dy, el, 420, mode="lit")
                    tiles.append(rv.label(im, f"{tag} {who} {t} y{dy:+d} e{el}"))
                rows += tiles
            rv.grid(rows, len(views)).save(OUT / f"view_{tag}_{who}_{name}.jpg", quality=88)
            print("wrote", OUT / f"view_{tag}_{who}_{name}.jpg", flush=True)
