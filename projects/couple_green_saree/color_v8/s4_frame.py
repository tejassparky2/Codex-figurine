"""color_v8 s4 step 0: final.npz + his glasses frame mask (work/f2_frame_mask.npy: f2's thickness test on final.npz,
15222 faces / 144 mm2, all black) as the face array "s4frame", carried through every stage-4 cut so no s4 step can
touch the frame.  s4_done.py drops it again.  usage: s4_frame.py final.npz out.npz"""
import sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
z = dict(np.load(sys.argv[1])); m = np.load(H / "work/f2_frame_mask.npy")
assert len(m) == len(z["f"]), "frame mask is not for this mesh"
z["s4frame"] = m.astype(np.int8)
np.savez(sys.argv[2], **z); print("s4frame faces", int(m.sum()))
