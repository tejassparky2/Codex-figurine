"""Write the joined couple (groom r1e + bride r1g) as npz + labels + palette for studio.py, one palette per skin."""
import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "color_r1d"))
import numpy as np
import r1d
g, b, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
G, B = r1d.load(g, "groom"), r1d.load(b, "bride")
V = np.vstack([G["V"], B["V"]]); F = np.vstack([G["f"], B["f"] + len(G["V"])]); L = np.concatenate([G["l"], B["l"]]).astype(np.int32)
V[:, 0] -= (V[:, 0].min() + V[:, 0].max()) / 2; V[:, 1] -= (V[:, 1].min() + V[:, 1].max()) / 2; V[:, 2] -= V[:, 2].min()
np.savez(os.path.join(out, "couple.npz"), v=V, f=F); np.save(os.path.join(out, "labels.npy"), L)
base = ["#0E0E10", "#F4F4F4", "#FFCC33", "#00B51B", "#BB1D11"]   # black white gold green red
for tag, skin in (("apricot", "#E6BAA8"), ("matte_beige", "#C1A084")):
    json.dump({"palette": [skin] + base}, open(os.path.join(out, f"pal_{tag}.json"), "w"))
print(V.shape, F.shape, V.min(0), V.max(0))
