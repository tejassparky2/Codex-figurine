"""Fast fixture check: each fixture on a crop of the parts (radius + 2 mm) instead of the whole 3.4 M-face part;
centroids on the GPU (scripts/speed.py).  Same verdicts as circles.py check (same pipeline.fixtures.check_one).
usage: fxq.py part_dir [ID_PREFIX,ID_PREFIX...|all] [--circles circles.json]   (prints PASS/FAIL rows + seconds)"""
import sys, json, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
from pipeline import fixtures as FX
from pipeline.model import Model
import speed

HERE = Path(__file__).resolve().parent


def load_parts(d):
    out = []
    for p in ("bride", "groom"):
        z = np.load(Path(d) / f"{p}.npz")
        V = z["v"].astype(np.float64); F = z["f"].astype(np.int64)
        out.append((p, V, F, z["l"].astype(np.int16), speed.face_geometry(V, F)[0]))
    return out


def check(parts, circ, pref=None):
    names = circ["palette"]; hexes = list(names.values())
    rows, fail = [], 0
    for fx in circ["fixtures"]:
        if pref and not any(fx["id"].startswith(q) for q in pref):
            continue
        res = []
        for p, V, F, L, cen in parts:
            pts = [fx["at"]] + list(fx.get("more_at", []))
            m = np.zeros(len(F), bool)
            for q in pts:
                m |= np.linalg.norm(cen - np.asarray(q, float), axis=1) < float(fx["radius"]) + 2.0
            fid = np.flatnonzero(m)
            if not len(fid):
                res.append({"id": fx["id"], "status": "ABSENT", "kind": fx["expect"]["kind"], "detail": "", "file": p}); continue
            vid, inv = np.unique(F[fid].ravel(), return_inverse=True)
            mod = Model(V[vid].astype(np.float32), inv.reshape(-1, 3).astype(np.int32), L[fid], hexes, source=p)
            res.append(dict(FX.check_one(mod, fx, names), file=p))
        present = [r for r in res if r["status"] != "ABSENT"]
        if not present:
            row = {"id": fx["id"], "status": "FAIL", "detail": "ABSENT in every file given", "kind": fx["expect"]["kind"]}
        else:
            bad = [r for r in present if r["status"] == "FAIL"]
            row = bad[0] if bad else present[0]
        fail += row["status"] == "FAIL"; rows.append(row)
    return rows, fail


if __name__ == "__main__":
    a = sys.argv; t0 = time.time()
    cp = a[a.index("--circles") + 1] if "--circles" in a else str(HERE.parent / "circles.json")
    circ = FX.load(cp)
    pref = None if len(a) < 3 or a[2] in ("all", "--circles") else a[2].split(",")
    parts = load_parts(a[1]); t1 = time.time()
    rows, fail = check(parts, circ, pref)
    w = max([len(r["id"]) for r in rows] + [4])
    for r in rows:
        print(f"{r['status']:6s} {r['id']:<{w}s}  {r['detail']}")
    print(f"{len(rows) - fail} of {len(rows)} pass   (load {t1 - t0:.1f} s, check {time.time() - t1:.1f} s)")
