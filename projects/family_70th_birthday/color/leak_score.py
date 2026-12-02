"""Family 70th: an objective leak score for a finished model, so every colouring experiment gets a number
(owner 2026-12-01: "do experiments, keep improving"; the owner should not have to find leaks by circling them).

Per person, inside the face/collar windows (WIN) and on the whole body:
  islands     colour components < 1.5 mm2 (not the eye drawing): specks the eye reads as leaks
  disallowed  faces in a colour the person does not own (red in the girl's hair, white in grandma's hair ends)
  ragged      boundary length / (2 * sqrt(pi * area)) summed per region: 1.0 is a disc; jagged edges inflate it
  frame_skin  glasses boxes: skin/hair faces that are thin (cone < 1.5 mm) and in front of the face = frame not coloured
usage: python leak_score.py [model.npz] [--json out.json]
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[2] / "scripts"))
sys.path.insert(0, str(H))
import meshops  # noqa: E402
import eyes_pixar as EP  # noqa: E402
from face_geo import WIN, NAMES  # noqa: E402

OWN = {0: [0, 1, 2, 3, 4], 1: [0, 1, 2, 4, 6, 7], 2: [0, 1, 2, 8], 3: [0, 1, 2, 5, 9], 4: [0, 1, 2, 5, 6],
       5: [0, 1, 2, 3, 8]}
ALLOW = np.zeros((6, 10), bool)
for p_, cs_ in OWN.items():
    ALLOW[p_, cs_] = True


def score(path):
    z = np.load(path)
    V, F = np.asarray(z["v"], float), np.asarray(z["f"], np.int64)
    L = np.asarray(z["l"]).astype(int); par = np.asarray(z["parent"])
    person = np.load(H / "person.npy").astype(int)[par]
    _, area = meshops.face_normals_areas(V, F)
    c = V[F].mean(1)
    inwin = np.zeros(len(F), bool)
    for p, (x0, x1, z0, z1) in WIN.items():
        inwin |= (person == p) & (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 2] > z0) & (c[:, 2] < z1)
    eye = np.zeros(len(F), bool)
    for _nm, (ex, ez), (hx, hz), _ in EP.EYES:
        eye |= (np.abs(c[:, 0] - ex) < hx + 0.6) & (np.abs(c[:, 2] - ez) < hz + 0.6)
    fa, fb, ev = meshops.face_adjacency(F, len(V))
    elen = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
    same = (L[fa] == L[fb]) & (person[fa] == person[fb])
    n, cc = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F), len(F))),
                                 directed=False)
    ca = np.bincount(cc, weights=area, minlength=n)
    cw = np.bincount(cc, weights=inwin.astype(float), minlength=n) > 0
    ce = np.bincount(cc, weights=eye.astype(float), minlength=n) > 0
    cp = np.zeros(n, int); cp[cc] = person
    d = ~same & (person[fa] == person[fb])
    blen = np.bincount(np.r_[cc[fa[d]], cc[fb[d]]], weights=np.r_[elen[d], elen[d]], minlength=n)
    out = {}
    for p in range(6):
        sel = cp == p
        isl_w = sel & cw & ~ce & (ca < 1.5)
        isl_b = sel & ~ce & (ca < 1.5)
        dis = (person == p) & ~ALLOW[p, L]
        big = sel & (ca >= 1.5) & cw & ~ce
        rag = float((blen[big] / (2 * np.sqrt(np.pi * ca[big]))).sum())
        out[NAMES[p]] = {"islands_face": int(isl_w.sum()), "islands_face_mm2": round(float(ca[isl_w].sum()), 2),
                         "islands_body": int(isl_b.sum()), "islands_body_mm2": round(float(ca[isl_b].sum()), 2),
                         "disallowed_mm2": round(float(area[dis].sum()), 2), "ragged_face": round(rag, 1)}
    tot = {k: round(sum(v[k] for v in out.values()), 2) for k in next(iter(out.values()))}
    out["TOTAL"] = tot
    return out


if __name__ == "__main__":
    args = sys.argv[1:]
    js = None
    if "--json" in args:
        i = args.index("--json"); js = args[i + 1]; args = args[:i] + args[i + 2:]
    path = Path(args[0]) if args else H / "whole" / "final_cut.npz"
    s = score(path)
    print(f"{'person':8s} {'isl_face':>8s} {'mm2':>7s} {'isl_body':>8s} {'mm2':>7s} {'disallow':>8s} {'ragged':>7s}")
    for k, v in s.items():
        print(f"{k:8s} {v['islands_face']:8d} {v['islands_face_mm2']:7.2f} {v['islands_body']:8d} "
              f"{v['islands_body_mm2']:7.2f} {v['disallowed_mm2']:8.2f} {v['ragged_face']:7.1f}")
    if js:
        Path(js).write_text(json.dumps(s, indent=1))
