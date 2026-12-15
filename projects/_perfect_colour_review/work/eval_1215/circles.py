"""eval_1215: owner circles (mesh mm, approx. from the circled photos + the r1d/r2 fix boxes) and which findings / changes
land in them.  usage: circles.py kurta|krishna FINDINGS_OR_NPZ_PAIR ...
  a findings json (clay_snap --findings, face_gate --out, bump_gate --out, strand_gate --json): findings within r of a circle
  BASE.npz:OUT.npz: mm2 changed within r of each circle"""
import json, sys
import numpy as np

CIRCLES = {
    "kurta": {"fringe_R": ((-8, -21, 126), 5.5), "fringe_L": ((6, -22, 127), 5.5), "temple_R": ((-19.5, -14, 114), 5.0),
              "hand_R_pocket": ((-11, -6, 45), 5.0), "hand_L_pocket": ((16, -3, 45), 5.0)},
    "krishna": {"eyes_brows": ((-6.9, -11, 88), 11.0), "beard_lobe_R": ((-9, -10.5, 75), 4.0), "beard_lobe_L": ((2, -10.5, 78), 4.0),
                "beard_moustache_r1e": ((-3.5, -12, 74), 9.0), "strand_L_shoulder": ((9.5, -2, 66), 8.0),
                "strands_R_chest": ((-5, -6, 49), 9.0)},
}


def pts_of(d):
    """every [x,y,z] under an 'at' key anywhere in the json"""
    out = []
    def walk(o, area=None):
        if isinstance(o, dict):
            a = o.get("area_mm2", o.get("mm2", area))
            if "at" in o and isinstance(o["at"], list) and len(o["at"]) == 3 and all(isinstance(x, (int, float)) for x in o["at"]):
                out.append((np.array(o["at"], float), a if isinstance(a, (int, float)) else 0.0))
            for v in o.values():
                walk(v, a)
        elif isinstance(o, list):
            for v in o:
                walk(v, area)
    walk(d)
    return out


def main():
    job = sys.argv[1]; C = CIRCLES[job]
    for arg in sys.argv[2:]:
        if ":" in arg and arg.endswith(".npz") and arg.count(".npz") == 2:
            b, o = arg.split(".npz:"); b += ".npz"
            zb, zo = np.load(b), np.load(o)
            from scipy.spatial import cKDTree
            Vb, Fb, Vo, Fo = zb["v"].astype(float), zb["f"], zo["v"].astype(float), zo["f"]
            cb, co = Vb[Fb].mean(1), Vo[Fo].mean(1)
            Lref = zb["l"] if len(Fb) == len(Fo) else zb["l"][cKDTree(cb).query(co, workers=-1)[1]]
            ch = Lref != zo["l"]
            ao = 0.5 * np.linalg.norm(np.cross(Vo[Fo[:, 1]] - Vo[Fo[:, 0]], Vo[Fo[:, 2]] - Vo[Fo[:, 0]]), axis=1)
            res = {n: round(float(ao[ch & (np.linalg.norm(co - np.array(c), axis=1) < r)].sum()), 2) for n, (c, r) in C.items()}
            print(f"{o}: mm2 changed per circle {res}")
            continue
        d = json.load(open(arg, encoding="utf-8"))
        P = pts_of(d)
        res = {}
        for n, (c, r) in C.items():
            hit = [a for p, a in P if np.linalg.norm(p - np.array(c)) < r]
            res[n] = f"{len(hit)} ({sum(hit):.2f} mm2)"
        print(f"{arg}: {len(P)} findings; per circle {res}")


if __name__ == "__main__":
    main()
