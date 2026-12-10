"""A17v (owner: "build completely and perfectly with blender"): ONE axis. The moon plane CONTAINS the stick axis d,
its 'up' IS d, the outer arc's lowest point sits ON the axis at t = mb, the orb/bow ride with the frame.
n_c = old n_c with its d component removed (the moon turns ~15 deg about its lateral axis), e_lat = n_c x d signed
like the old e_lat. a17u_frame.json (in-plane re-centred) -> a17v_frame.json."""
import json, sys, numpy as np
mb = float(sys.argv[1]) if len(sys.argv) > 1 else 70.9
G = json.load(open("a2c_frame.json")); m, d = np.array(G["m"]), np.array(G["d"])
F = json.load(open("a17u_frame.json")); O, EL, UP, NC = (np.array(F[k]) for k in ("O", "e_lat", "up_c", "n_c"))
NC2 = NC - d * (d @ NC); NC2 /= np.linalg.norm(NC2); UP2 = d / np.linalg.norm(d)
EL2 = np.cross(NC2, UP2); EL2 = EL2 if EL2 @ EL > 0 else -EL2
assert abs(np.linalg.det(np.c_[EL2, UP2, NC2]) - np.linalg.det(np.c_[EL, UP, NC])) < 1e-6, "handedness changed"
O2 = (m + d * mb) - UP2 * (F["LIFT"] - F["R_O"])
R = np.c_[EL2, UP2, NC2] @ np.c_[EL, UP, NC].T
F2 = dict(F); F2.update(O=O2.tolist(), e_lat=EL2.tolist(), up_c=UP2.tolist(), n_c=NC2.tolist(), n_f=(-NC2).tolist(),
                       K0p=(O2 + R @ (np.array(F["K0p"]) - O)).tolist(),
                       _note="A17v: moon plane contains the stick axis (tilted %.1f deg from A17u), arc bottom on the axis at t %.2f" % (np.degrees(np.arccos(np.clip(NC @ NC2, -1, 1))), mb))
json.dump(F2, open("a17v_frame.json", "w"), indent=1); print(F2["_note"])
