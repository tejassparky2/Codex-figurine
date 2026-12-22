"""color_r1 s9c: autocheck --fix (s9) moved the dad's BACK hairline (hair_edge back_hair: 0 -> 6 notches) because only
the face fronts were locked.  Every face of a head (dad z > 126, boy z > 118, intake frame) whose label was or became
BLACK takes back its pre-s9 label (same triangles: autocheck only relabels).  Collar / neck skin|blue|orange fixes stay.
usage: s9c_headrevert.py pre.npz s9.npz out.npz turn_deg"""
import sys, json
import numpy as np
a = np.load(sys.argv[1]); b = dict(np.load(sys.argv[2])); turn = float(sys.argv[4])
assert np.array_equal(a["f"], b["f"])
c_, s_ = np.cos(np.radians(turn)), np.sin(np.radians(turn)); Rz = np.array([[c_, s_, 0], [-s_, c_, 0], [0, 0, 1]])
c = a["v"][a["f"]].mean(1) @ Rz.T + np.array([0, 0, 1.0]); P = a["person"]   # soles cut: z - 1.0
head = ((P == 0) & (c[:, 2] > 126)) | ((P == 1) & (c[:, 2] > 118))
L0, L1 = a["l"], b["l"]
rev = head & (L0 != L1) & ((L0 == 1) | (L1 == 1))
T = a["v"][a["f"]]; A = 0.5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
L = L1.copy(); L[rev] = L0[rev]; b["l"] = L
np.savez(sys.argv[3], **b)
info = {"reverted_faces": int(rev.sum()), "reverted_mm2": round(float(A[rev].sum()), 2),
        "kept_changes_mm2": round(float(A[(L != L0)].sum()), 2)}
print(json.dumps(info)); json.dump(info, open(sys.argv[3].replace(".npz", ".json"), "w"))
