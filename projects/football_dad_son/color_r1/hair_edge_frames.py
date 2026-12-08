"""hair_edge_score with explicit head frames (BRIEF step 5: "give the head frames explicitly if its finder returns 0
heads").  The auto finder misses the boy (sunglasses hide his eyes), so both frames are given here: the dad's from
work/frames.json (intake), the boy's from his two sunglasses lens centroids (front-facing black faces, k-means 2):
(19.48,-31.89,135.61) and (33.35,-32.00,136.49) -> origin = midpoint, D = 13.9 mm, normal = area-weighted lens normal.
Frames are rotated by the baked turn (p' = p @ Rz(turn)).
usage: hair_edge_frames.py model.npz person.npy report.json sheet_dir [turn=-15]"""
import sys, json
sys.path.insert(0, "scripts")
import numpy as np
import hair_edge_score as H

turn = float(sys.argv[5]) if len(sys.argv) > 5 else -15.0
c_, s_ = np.cos(np.radians(turn)), np.sin(np.radians(turn))
Rz = np.array([[c_, s_, 0], [-s_, c_, 0], [0, 0, 1]])
fr = json.load(open("projects/football_dad_son/color_r1/work/frames.json"))
dad = fr["person1"]
l1, l2 = np.array([19.482, -31.887, 135.614]), np.array([33.354, -32.000, 136.488])
nb = np.array([0.0098, -0.9992, -0.0395]); nb /= np.linalg.norm(nb)
rb = l2 - l1; rb -= nb * (rb @ nb); rb /= np.linalg.norm(rb)
ub = np.cross(nb, rb)
if ub[2] < 0:
    ub = -ub
boy = {"origin": ((l1 + l2) / 2).tolist(), "right": rb.tolist(), "up": ub.tolist(), "normal": nb.tolist(),
       "interocular_mm": float(np.linalg.norm(l2 - l1))}


def rot(h):
    out = dict(h)
    for k in ("origin", "right", "up", "normal"):
        out[k] = (np.asarray(h[k], float) @ Rz).tolist()
    out["interocular_mm"] = float(h.get("interocular_mm", h.get("D", 13.0)))
    return out


REF = {"person1": rot(dad), "person2": rot(boy)}
_orig = H._auto_find_heads


def _fixed(V, F, L, skin_idx, black_idx, white_idx, style="pixar", cen_all=None, person=None, person_order=None,
           ref_heads=None):
    auto, _ = _orig(V, F, L, skin_idx, black_idx, white_idx, style=style, cen_all=cen_all, person=person,
                    person_order=person_order)
    heads = {}
    for pid in person_order:
        base = auto.get(pid)
        hd = dict(base) if base is not None else {k: np.asarray(v, float) if k != "interocular_mm" else v
                                                  for k, v in REF[pid].items()}   # auto frame kept when found
        heads[pid] = hd
        print(pid, "auto" if base is not None else "explicit only", {k: np.round(hd[k], 3).tolist()
              if k != "interocular_mm" else round(hd[k], 2) for k in REF[pid]})
    return heads, person


H._auto_find_heads = _fixed
sys.exit(H.main([sys.argv[1], "--palette", "#E6BAA8,#0E0E10,#FFFFFF,#01387B,#F9A800",
                 "--names", "skin,black,white,blue,orange", "--style", "semi_real", "--person", sys.argv[2],
                 "--person-order", "person1,person2", "--glasses", "person2", "--report", sys.argv[3],
                 "--sheet", sys.argv[4]]))
