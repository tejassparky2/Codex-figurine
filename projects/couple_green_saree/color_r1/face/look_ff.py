"""his face in the face frame: grey (no glasses) | labels (no glasses) | labels with glasses, for two npz.
usage: look_ff.py a.npz b.npz out.png [who]"""
import sys; sys.path.insert(0, "projects/couple_green_saree/color_r1/face"); sys.path.insert(0, "projects/couple_green_saree/color_r1")
import numpy as np, rv, ffcam
who = sys.argv[4] if len(sys.argv) > 4 else "groom"
pid = 0 if who == "groom" else 1
o, eu, ev, en, D = ffcam.frame(who)
tiles = []
for path in sys.argv[1:3]:
    z = np.load(path); V = z["v"]; F = z["f"]; L = z["l"].astype(np.int16); P = z["person"]
    try:
        gl = np.load(path.replace(".npz", "_glasses.npy"))
    except Exception:
        gl = np.zeros(len(F), bool)
    keep = (P == pid) & ~gl
    lk = rv.Look(V, F[keep], L[keep]); lk2 = rv.Look(V, F[P == pid], L[P == pid])
    c = ffcam.cam(o, eu, ev, en, (0, 1.0), 6.5, 700)
    nm = path.split("/")[-1]
    tiles += [rv.label(ffcam.shot(lk, c, "grey"), f"grey {nm}"), rv.label(ffcam.shot(lk, c, "flat"), f"no glasses {nm}"),
              rv.label(ffcam.shot(lk2, c, "lit"), f"with glasses {nm}")]
rv.grid(tiles, 3).save(sys.argv[3])
