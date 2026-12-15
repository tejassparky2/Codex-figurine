"""eval_1215 score: one tool output vs its input (same job), no rendering.
usage: python score.py BASE.npz OUT.npz --face ox,oy,oz,R --palette "skin=#..,black=#..,..." [--json J]
 - share of the skin|black and skin|white edge (and every pair given in --pairs) on a clay valley (clay_lines.curvature,
   sigma 0.12, ke < -0.6 1/mm = the clay_snap definition), inside the face sphere (centre o, radius R), BASE and OUT
 - mm2 changed (OUT face label != label of the nearest BASE face centre), inside / outside the face sphere, by pair
   from -> to"""
import argparse, json, sys, time
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[4]
for p in (ROOT / "scripts", ROOT, ROOT / "scripts" / "qa", ROOT / "scripts" / "auto"):
    sys.path.insert(0, str(p))
import clay_lines as CL
from qa_az.core import Part, Palette


def load(p):
    z = np.load(p)
    return z["v"].astype(np.float64), z["f"].astype(np.int64), z["l"].astype(np.int64)


def valley_share(V, F, L, o, R, pairs, k0=0.6, sigma=0.12):
    P = Part(V, F, L)
    Q, box = CL.crop(P, o - R - 1.5, o + R + 1.5)
    kf, ke, E = CL.curvature(Q, sigma)
    fa, fb = E["fa"], E["fb"]
    el = np.linalg.norm(Q.V[E["e"][:, 0]] - Q.V[E["e"][:, 1]], axis=1)
    mid = (Q.V[E["e"][:, 0]] + Q.V[E["e"][:, 1]]) / 2
    inside = np.linalg.norm(mid - o, axis=1) < R
    out = {}
    for a, b in pairs:
        m = inside & (((Q.L[fa] == a) & (Q.L[fb] == b)) | ((Q.L[fa] == b) & (Q.L[fb] == a)))
        tot = el[m].sum()
        out[f"{a}|{b}"] = dict(edge_mm=round(float(tot), 1), on_valley=round(float(el[m & (ke < -k0)].sum() / max(tot, 1e-9)), 3))
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("base"); ap.add_argument("out"); ap.add_argument("--face", required=True)
    ap.add_argument("--palette", required=True); ap.add_argument("--pairs", default="skin:black,skin:white"); ap.add_argument("--json")
    ap.add_argument("--no-valley-base", action="store_true")
    a = ap.parse_args(); t0 = time.time()
    names = list(Palette.parse(a.palette).names)
    fz = np.array([float(x) for x in a.face.split(",")]); o, R = fz[:3], fz[3]
    pairs = [tuple(names.index(x) for x in p.split(":")) for p in a.pairs.split(",")]
    Vb, Fb, Lb = load(a.base); Vo, Fo, Lo = load(a.out)
    cb = Vb[Fb].mean(1); co = Vo[Fo].mean(1)
    ao = 0.5 * np.linalg.norm(np.cross(Vo[Fo[:, 1]] - Vo[Fo[:, 0]], Vo[Fo[:, 2]] - Vo[Fo[:, 0]]), axis=1)
    if len(Fb) == len(Fo) and np.allclose(cb[:1000], co[:1000]):
        Lref = Lb
    else:
        _, nn = cKDTree(cb).query(co, workers=-1); Lref = Lb[nn]
    ch = Lref != Lo
    ins = np.linalg.norm(co - o, axis=1) < R
    rep = dict(base=a.base, out=a.out, faces_base=int(len(Fb)), faces_out=int(len(Fo)),
               changed_mm2_face=round(float(ao[ch & ins].sum()), 2), changed_mm2_outside=round(float(ao[ch & ~ins].sum()), 2))
    by = {}
    for fr, to in set(zip(Lref[ch].tolist(), Lo[ch].tolist())):
        m = ch & (Lref == fr) & (Lo == to)
        by[f"{names[fr]}->{names[to]}"] = [round(float(ao[m & ins].sum()), 2), round(float(ao[m & ~ins].sum()), 2)]
    rep["by_pair_face_outside_mm2"] = dict(sorted(by.items(), key=lambda kv: -sum(kv[1])))
    nm = {f"{i}|{j}": f"{names[i]}|{names[j]}" for i, j in pairs}
    if not a.no_valley_base:
        rep["valley_base"] = {nm[k]: v for k, v in valley_share(Vb, Fb, Lb, o, R, pairs).items()}
    rep["valley_out"] = {nm[k]: v for k, v in valley_share(Vo, Fo, Lo, o, R, pairs).items()}
    rep["seconds"] = round(time.time() - t0, 1)
    s = json.dumps(rep, indent=1); print(s)
    if a.json:
        Path(a.json).write_text(s)


if __name__ == "__main__":
    main()
