"""owner circles (color_r1m/owner_circles_li_hero.jpg) as fixtures: 3D point + radius + expected colour + check.
Points from the meshes: groom forehead / temple = centroid of the li paint the sculpt check moved there; collar = the two
gold patches on the flat collar in li; bride = L brow + L eye."""
import json
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import m_common as mc
from m_common import hc
z0, m0 = mc.load_li("groom"); z1, m1 = mc.load_m("groom", "m")
C0 = z0["V"][z0["f"]].mean(1); C1 = z1["V"][z1["f"]].mean(1)
_, j = cKDTree(C0).query(C1)
ch = z1["l"] != z0["l"][j]
a, b, h = hc.abh("groom", C1)
_, ar1 = mc.r6.normals(z1["V"], z1["f"])
def cen(sel):
    w = ar1[sel]; return (C1[sel] * w[:, None]).sum(0) / w.sum()
fore = ch & np.isin(z1["l"], [0, 1]) & (b > 5) & (np.abs(a) < 8)
temL = ch & np.isin(z1["l"], [0, 1]) & (a > 5) & (b < 5) & (b > -3)
# collar patches: li gold, z 162-173, flat (not changed by the bead rule = became white in m)
col = ch & (z0["l"][j] == mc.GOLD) & (z1["l"] == mc.WHITE) & (C1[:, 2] > 163) & (C1[:, 2] < 174) & (C1[:, 1] < 2)
idx = np.flatnonzero(col)
P = C1[idx]; tr = cKDTree(P); pairs = tr.query_pairs(0.3, output_type="ndarray")
g = coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(len(P), len(P)))
n, comp = connected_components(g, directed=False)
area = np.bincount(comp, ar1[idx], n); top = np.argsort(-area)[:2]
circ = {"groom": {
    "O1_forehead_hairline": dict(at=np.round(cen(fore), 2).tolist(), r=4.0, expected="black only on hair clay, skin on smooth forehead", check="hair_off", limits={"fore": 0.2}),
    "O2_glasses_arm_by_hair": dict(at=np.round(cen(temL), 2).tolist(), r=3.0, expected="black only on hair clay at the temple, skin under/around the arm", check="hair_off", limits={"temple_L": 0.2, "fore": 0.2}),
}, "bride": {"O3_eyes_brows": dict(at=[18.4, -11.7, 178.5], r=3.5, expected="brow black over the whole sculpted pad, smooth outline; lash smooth; white only in the opening", check="brow_eye",
                                   limits={"brow_L_uncoloured": 0.15, "lash_valleys_L": 0.01, "white_on_lid_L": 0.2})}}
# collar patches: picked in the li ID buffer (renders/m0_groom_li_a.jpg collar panels): gold on flat collar (relief400 < 0)
for k, (at, pick) in enumerate((([-16.1, 0.1, 167.8], "yaw -16 px (20,170); = r1j row 12 'collar front button'"),
                                ([-7.2, 10.2, 167.4], "yaw -16 px (251,179) / yaw -50 px (411,180)"))):
    circ["groom"][f"O{4 + k}_collar_gold_patch"] = dict(at=at, r=2.0, picked=pick, expected="white (no gold on the flat collar)",
                                                       check="gold_flat", limits={"gold_flat": 0.1})
json.dump(circ, open(mc.CHK / "circles_r1m.json", "w"), indent=1)
print(json.dumps(circ, indent=1))
