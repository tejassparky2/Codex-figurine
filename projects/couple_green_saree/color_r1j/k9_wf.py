"""working-frame copies for view_sawtooth (yaw 0 = front): work/<who>_<TAG>_wf.npz (v, f, l).  usage: k9_wf.py TAG"""
import sys
import numpy as np
import j_common as jc
T = sys.argv[1]
for who in ("groom", "bride"):
    z, m = jc.load_j(who, T)
    np.savez(jc.WORK / f"{who}_{T}_wf.npz", v=z["V"].astype(np.float32), f=z["f"], l=z["l"])
    print(who, len(z["f"]))
