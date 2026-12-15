"""tseg2: choose 3 saint|cobra pins from pin_feas.npy (own-part wall check each side) + the pot pin -> pins.json, checks by exact booleans"""
from jlib import *
import json, itertools
from pin_holes import Surf, hole_samples, frame, hole_solid, place
Z = {k: np.load(f"z_{k}.npz") for k in ("saint", "cobra", "pot")}; q = np.load("pin_feas.npy"); P, w = q[:, :3], q[:, 3]; d = np.array([0, 1.0, 0])
z = Z["saint"]; f = z["f"][z["cap"]]; n = meshops.face_normals_areas(z["v"], f)[0]; nn = n[cKDTree(z["v"][f].mean(1)).query(P)[1]] @ d
u, v_, dd = frame(d); Rm = np.c_[u, v_, dd]; loc = hole_samples(1.0, 5.0, 16, 11); own = np.full(len(P), 9.0)
for k, sgn in (("saint", -1), ("cobra", 1)):
    S = Surf(Z[k]["v"].astype(float), Z[k]["f"].astype(np.int64)); L = loc[(loc[:, 2] * sgn > 1.4)]; own = np.minimum(own, (-S.sd((P[:, None] + (L @ Rm.T)[None]).reshape(-1, 3), 8)).reshape(len(P), -1).min(1))
ok = (w >= 2.0) & (nn > 0.9) & (own >= 1.2); Q = P[ok]; ow = own[ok]; print("good", ok.sum())
L_ = Q[(Q[:, 0] < -30)]; R_ = Q[(Q[:, 0] > 28) & (Q[:, 2] < 60)]; T_ = Q[(Q[:, 2] > 80)]; best = (-1,)
print(len(L_), len(R_), len(T_))
for a, b in itertools.product(L_[::2], R_[::2]):
    if abs(a[2] - b[2]) < 8 and abs(a[0] + b[0]) < 6: continue
    for t in T_[::3]:
        s = sorted(np.linalg.norm((x - y)[[0, 2]]) for x, y in ((a, b), (b, t), (a, t)))
        if min(s[1] - s[0], s[2] - s[1]) < 4: continue              # three different spacings: only one way to fit
        if s[0] > best[0]: best = (s[0], a, b, t, s)
print("pins", [x.round(2).tolist() for x in best[1:4]], "spacings", np.round(best[4], 1))
pins = [{"hole_d": 2.0, "depth": 5.0, "chamfer": 0.3, "axis": [0, 1, 0], "at": x.round(3).tolist(), "parts": ["saint", "cobra"]} for x in best[1:4]]
sp = json.load(open("pin_sp.json")); D = sp.get("axis_B_off_A") or sp["axis"]; D = [-x for x in D]      # axis = assembly direction of the pot
pins.append({"hole_d": 2.0, "depth": 5.0, "chamfer": 0.3, "axis": np.round(D, 5).tolist(), "at": sp["pins"][0]["at"], "parts": ["pot", "saint"]}); json.dump(pins, open("pins.json", "w"), indent=1)
M = {k: mk(z["v"], z["f"]) for k, z in Z.items()}; ALL = M["saint"] + M["cobra"] + M["pot"]
for p in pins:
    big = place(m3.Manifold.cylinder(10 + 2.4, 2.2, 2.2, 64, True), np.array(p["axis"], float), np.array(p["at"])); h = place(m3.Manifold.cylinder(10, 1, 1, 64, True), np.array(p["axis"], float), np.array(p["at"])); r = {"at": p["at"], "dilated_outside_mm3": round((big - ALL).volume(), 4)}
    for k in M: r["hole_in_" + k] = round((h ^ M[k]).volume(), 2)
    print(r)
print({k: (len(M[k].decompose()), [round(x.volume(), 4) for x in M[k].decompose()][:7]) for k in M})
