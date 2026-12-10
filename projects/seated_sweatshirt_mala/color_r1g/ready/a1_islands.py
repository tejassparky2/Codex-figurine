"""bust READY a1: islands < 0.5 mm2 per label, inside / outside the accepted face zone, and (with a 2nd file) the
label diff against final_r1i.npz.  Face zone = the npz 'protect' mask (designed eyes, lashes, bindi, ...) PLUS every
front-facing face inside the r1 face box (brows, moustache, lips: owner-accepted r1i, never changed here).
usage: a1_islands.py final_r1i.npz [other.npz]   -> prints JSON (also ready/a1_<stem>.json)"""
import sys, json
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[1] / "color_r1"))
import job, meshops  # noqa: E402
from scipy.sparse import coo_matrix  # noqa: E402
from scipy.sparse.csgraph import connected_components  # noqa: E402

FACE_BOX = json.load(open(H.parents[1] / "color_r1/work/cleanup.json"))["specks"]["face_boxes"][0]  # x0 x1 z0 z1


def zone(V, F, prot):
    c = V[F].mean(1)
    hd = job.head()
    o = hd["origin"]
    front = (c - o) @ hd["normal"] > -4.0          # face side of the head (normal points out of the face)
    inbox = (c[:, 0] > FACE_BOX[0]) & (c[:, 0] < FACE_BOX[1]) & (c[:, 2] > FACE_BOX[2]) & (c[:, 2] < FACE_BOX[3])
    return prot | (inbox & front & (c[:, 2] > o[2] - 30))


def islands(V, F, L, Z, lim=0.5):
    A = meshops.face_areas(V, F)
    fa, fb, _ = meshops.face_adjacency(F, len(V))
    s = L[fa] == L[fb]
    n, c = connected_components(coo_matrix((np.ones(s.sum()), (fa[s], fb[s])), shape=(len(F),) * 2), directed=False)
    ca = np.bincount(c, A, n)
    cl = np.zeros(n, np.int64); cl[c] = L
    cz = np.bincount(c, Z.astype(float), n) > 0
    cen = np.stack([np.bincount(c, V[F].mean(1)[:, k] * A, n) for k in range(3)], 1) / np.maximum(ca, 1e-12)[:, None]
    small = ca < lim
    out = {"pieces_total": int(n), "pieces_per_label": np.bincount(cl, minlength=4).tolist()}
    for tag, m in (("outside_zone", small & ~cz), ("inside_zone", small & cz)):
        idx = np.where(m)[0]
        out[tag] = {"count": int(m.sum()), "mm2": round(float(ca[m].sum()), 4),
                    "by_label": np.bincount(cl[m], minlength=4).tolist(),
                    "list": [{"label": job.NAMES[cl[i]], "mm2": round(float(ca[i]), 4),
                              "at": [round(float(x), 2) for x in cen[i]]} for i in idx[np.argsort(-ca[idx])][:25]]}
    return out


def main():
    a = np.load(sys.argv[1])
    V = a["v"].astype(float); F = a["f"].astype(np.int64); L = a["l"].astype(np.int64)
    Z = zone(V, F, a["protect"].astype(bool))
    A = meshops.face_areas(V, F)
    rep = {"file": sys.argv[1], "faces": int(len(F)), "zone_faces": int(Z.sum()), "zone_mm2": round(float(A[Z].sum()), 2),
           "protect_faces": int(a["protect"].sum()),
           "label_pct": [round(float(x), 3) for x in np.bincount(L, minlength=4) / len(L) * 100],
           "label_area_mm2": [round(float(x), 1) for x in np.bincount(L, A, 4)]}
    rep["islands"] = islands(V, F, L, Z)
    if len(sys.argv) > 2:
        b = np.load(sys.argv[2])
        if len(b["f"]) != len(F):          # weld_safe keeps face rows (147 rows re-indexed, labels per row kept)
            rep["diff"] = "different triangles: diff by face not possible"
        else:
            Lb = b["l"].astype(np.int64)
            ch = Lb != L
            pr = a["protect"].astype(bool)
            rep["diff"] = {"changed_faces": int(ch.sum()), "changed_mm2": round(float(A[ch].sum()), 4),
                           "changed_in_protect": int((ch & pr).sum()), "changed_in_face_zone": int((ch & Z).sum()),
                           "changed_in_face_zone_mm2": round(float(A[ch & Z].sum()), 4)}
            rep["islands_after"] = islands(V, F, Lb, Z)
    out = H / f"a1_{Path(sys.argv[-1]).stem}.json"
    json.dump(rep, open(out, "w"), indent=1)
    print(json.dumps({k: v for k, v in rep.items() if k not in ("islands", "islands_after")}, indent=1))
    for k in ("islands", "islands_after"):
        if k in rep:
            r = rep[k]
            print(k, "outside", {x: r["outside_zone"][x] for x in ("count", "mm2", "by_label")},
                  "inside", {x: r["inside_zone"][x] for x in ("count", "mm2", "by_label")})
            for e in r["outside_zone"]["list"][:12]:
                print("   ", e)


if __name__ == "__main__":
    main()
