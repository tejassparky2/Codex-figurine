"""color_r1 s6b: colour_cleanup.py only honours its own front-projected protect boxes, not the npz `protect` mask, and
its ball_patches smoothing + speck passes re-ragged the designed ball pentagons (2,446 protected faces changed,
render check2/ball_stages.png).  Every face protected in the input (designed eyes, lash, brows, teeth, watches, ball)
gets its pre-cleanup label back.  usage: s6b_restore.py before.npz cleaned.npz out.npz"""
import sys, json
import numpy as np
a = np.load(sys.argv[1]); b = dict(np.load(sys.argv[2]))
assert np.array_equal(a["f"], b["f"])
p = a["protect"].astype(bool); L = b["l"].copy(); n = int((L[p] != a["l"][p]).sum())
L[p] = a["l"][p]; b["l"] = L; b["protect"] = b["protect"].astype(bool) | p
np.savez(sys.argv[3], **b); print(json.dumps({"protected_faces_restored": n}))
