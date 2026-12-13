"""r1k2: faces still straddling a design line after the cut (vertex field values on both sides beyond 0.005 mm)."""
import json, numpy as np
import k_common as kc
from k_common import hc
for who in ("groom", "bride"):
    z1 = hc.load(who, kc.WORK / f"{who}_k.npz"); kind = np.load(kc.WORK / f"{who}_k_kind.npy")
    info = json.load(open(kc.WORK / f"cut_{who}.json"))["eyes"]
    V, F = z1["V"], z1["f"].astype(np.int64); o, eu, ev, en, _ = hc.frame(who)
    q = V - o; x, y = q @ eu, q @ ev
    for side, kk in (("R", 3), ("L", 4)):
        d = info[side]; s = np.hypot(x - d["ica"], y - d["icb"]) - d["ir"]
        sf = s[F[kind == kk]]
        sig = (sf.min(1) < -0.005) & (sf.max(1) > 0.005)
        A = hc.r1e.areas(V, F[kind == kk])
        print(who, side, "iris straddlers >5um:", int(sig.sum()), "area mm2 %.5f" % A[sig].sum(), "max both-side %.3f" % (np.minimum(-sf.min(1), sf.max(1))[sig].max() if sig.any() else 0))
