"""Owner-directed corrections, applied last (a programmatic Bambu-Studio bucket fill / brush).
corrections.json: a list of
  {"note": "...", "person": "grandpa", "at": [x, y, z], "radius": mm, "to": "silver",
   "mode": "fill" | "brush", "from": ["skin"]  (optional; default: the colour of the face nearest to "at")}
  fill   the connected same-colour region that contains the face nearest to "at", limited to the sphere (bucket fill)
  brush  every face of that person inside the sphere whose colour is in "from"
  art    every face of that person inside the sphere (colour in "from") takes the APPROVED ART's colour there
         (labels_art.npy, per base face), when that person owns it
  optional "min_height": only faces raised at least this much above the local surface (relief_objects.py heights),
           so a fill on a hair lock or a hinge cannot run onto the forehead or temple
Every correction is printed with its area so it can be checked.
usage: python corrections.py in.npz out.npz [corrections.json]
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[2] / "scripts"))
import meshops  # noqa: E402

NAMES = ["grandpa", "grandma", "dad", "girl", "mom", "boy"]
COL = ["skin", "black", "white", "lblue", "silver", "brown", "red", "gold", "tan", "pink"]

if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    cfg = Path(sys.argv[3]) if len(sys.argv) > 3 else H / "corrections.json"
    items = json.loads(cfg.read_text()) if cfg.exists() else []
    z = np.load(src)
    V, F = np.asarray(z["v"], float), np.asarray(z["f"], np.int64)
    L = np.asarray(z["l"]).astype(int); par = np.asarray(z["parent"])
    person = np.load(H / "person.npy").astype(int)[par]
    _, area = meshops.face_normals_areas(V, F)
    c = V[F].mean(1)
    tree = cKDTree(c)
    fa = fb = None
    zp = np.load(H / "printable.npz"); Fb = zp["f"].astype(np.int64)
    hcache = H / "views" / "relief_height.npy"
    hface = np.load(hcache)[Fb].mean(1)[par] if hcache.exists() else np.zeros(len(F))
    art = np.load(H / "labels_art.npy").astype(int)[par] if (H / "labels_art.npy").exists() else None
    OWN = {0: [0, 1, 2, 3, 4], 1: [0, 1, 2, 4, 6, 7], 2: [0, 1, 2, 8], 3: [0, 1, 2, 5, 9], 4: [0, 1, 2, 5, 6],
           5: [0, 1, 2, 3, 8]}
    for it in items:
        p = NAMES.index(it["person"]); to = COL.index(it["to"]); at = np.array(it["at"], float); r = float(it["radius"])
        ids = np.array(tree.query_ball_point(at, r), dtype=np.int64)
        ids = ids[person[ids] == p]
        if "min_height" in it:
            ids = ids[hface[ids] >= float(it["min_height"])]
        if not len(ids):
            print(f"  {it.get('note', '')}: nothing of {it['person']} within {r} mm"); continue
        if it.get("mode", "fill") == "art":
            frm = [COL.index(x) for x in it.get("from", COL)]
            m = ids[np.isin(L[ids], frm) & np.isin(art[ids], OWN[p]) & (art[ids] != L[ids])]
            L[m] = art[m]
            print(f"  {it.get('note', '')}: {it['person']} art: {len(m)} faces, {area[m].sum():.2f} mm2")
            continue
        if it.get("mode", "fill") == "brush":
            frm = [COL.index(x) for x in it.get("from", COL)]
            m = ids[np.isin(L[ids], frm)]
        else:
            seed = ids[np.argmin(np.linalg.norm(c[ids] - at, axis=1))]
            frm = [COL.index(x) for x in it["from"]] if "from" in it else [L[seed]]
            inside = np.zeros(len(F), bool); inside[ids] = True
            if fa is None:
                fa, fb, _ = meshops.face_adjacency(F, len(V))
            ok = inside[fa] & inside[fb] & np.isin(L[fa], frm) & np.isin(L[fb], frm)
            n, cc = connected_components(coo_matrix((np.ones(ok.sum()), (fa[ok], fb[ok])), shape=(len(F), len(F))),
                                         directed=False)
            m = ids[(cc[ids] == cc[seed]) & np.isin(L[ids], frm)]
        L[m] = to
        print(f"  {it.get('note', '')}: {it['person']} {it.get('mode', 'fill')} -> {it['to']}: {len(m)} faces, "
              f"{area[m].sum():.2f} mm2")
    np.savez(dst, v=V, f=F.astype(np.int32), l=L.astype(np.uint8), parent=par)
    print("wrote", dst, f"({len(items)} corrections)")
