"""support_contacts for an experimental part: writes <slice_dir>/contacts_model.npy (x, y, z, label) from the G-code.
usage: contacts2.py <part.npz> <print.3mf> <slice_dir> <frame_label> <zmin>"""
import sys
import numpy as np
sys.path.insert(0, ".")
import gcode_air as ga
part, f3, sd, FL, zmin = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), float(sys.argv[5])
P = np.load(part); V, F, L = P["v"].astype(float), P["f"].astype(np.int64), P["l"].astype(int)
sc = ga.raycam.scene_of(V, F)
paths, conv = ga.load_paths(part, f3, sd)
pts = np.vstack([conv(np.c_[np.array(p[1:]), np.full(len(p) - 1, zc)]) for typ, zc, p in paths if typ.lower().startswith("support interface")])
res = sc.run((pts + [0, 0, 0.02]).astype(np.float32), np.repeat([[0, 0, 1.0]], len(pts), 0).astype(np.float32), output=1)
hit = (res["geomID"] >= 0) & (res["tfar"] < 0.8)
lab = L[res["primID"][hit]]
np.save(sd + "/contacts_model.npy", np.c_[pts[hit], lab])
print(f"{len(pts)} support-interface moves; {hit.sum()} touch the model; {int(((lab == FL) & (pts[hit][:, 2] > zmin)).sum())} touch the frame colour above z {zmin}")
