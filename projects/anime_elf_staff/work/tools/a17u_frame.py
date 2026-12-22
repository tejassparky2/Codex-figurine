"""A17u: re-centre the moon on the stick (coordinator, after A17t's root cause: the stick axis ran 15 deg off the moon
plane and 3.6 mm right of the moon's lowest point). Rotate the moon/orb/bow frame IN ITS OWN PLANE (about n_c) so its
'up' is the stick axis projected into the moon plane (crescent symmetric over the stick), then translate it so the
outer arc's lowest point sits ON the axis at t = mb (axis through the moon's mid-plane there).
a17d_frame.json -> a17u_frame.json (2D crescent data: tips, moon_poly, circles unchanged: they ride with the frame)."""
import json, sys, numpy as np
mb = float(sys.argv[1]) if len(sys.argv) > 1 else 69.4
G = json.load(open("a2c_frame.json")); m, d = np.array(G["m"]), np.array(G["d"])
F = json.load(open("a17d_frame.json")); O, EL, UP, NC = (np.array(F[k]) for k in ("O", "e_lat", "up_c", "n_c"))
dp = d - NC * (d @ NC); UP2 = dp / np.linalg.norm(dp)
th = np.arctan2(np.cross(UP, UP2) @ NC, UP @ UP2)
def rot(v):                                                   # Rodrigues about NC by th
    return v * np.cos(th) + np.cross(NC, v) * np.sin(th) + NC * (NC @ v) * (1 - np.cos(th))
EL2 = rot(EL); assert abs(rot(UP) @ UP2 - 1) < 1e-9
O2 = (m + d * mb) - UP2 * (F["LIFT"] - F["R_O"])
F2 = dict(F); F2.update(O=O2.tolist(), e_lat=EL2.tolist(), up_c=UP2.tolist(), K0p=(O2 + rot(np.array(F["K0p"]) - O)).tolist(),
                       _note="A17u: a17d_frame rotated %.2f deg in the moon plane, outer-arc bottom on the stick axis at t %.2f; moved %.2f mm" % (np.degrees(th), mb, np.linalg.norm(O2 - O)))
json.dump(F2, open("a17u_frame.json", "w"), indent=1); print(F2["_note"], "| axis vs moon plane: d.n_c %.3f" % (d @ NC))
