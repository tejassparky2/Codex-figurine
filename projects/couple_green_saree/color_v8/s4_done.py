"""color_v8 s4 last step: drop the carried frame mask (face array "s4frame") -> work/final_s4.npz (same keys as final.npz).
usage: s4_done.py in.npz out.npz"""
import sys
import numpy as np
z = dict(np.load(sys.argv[1])); z.pop("s4frame", None)
np.savez(sys.argv[2], **z); print("faces", len(z["f"]), "keys", sorted(z))
