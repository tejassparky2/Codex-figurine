"""disagreement.py: where do two labellings of the same figurine differ?  (Fable kill test #3: the places where the
rule-based colouring and the learned one disagree are an uncertainty map; do they contain the owner's circles?)

The differing faces are cleaned at print resolution: a connected piece counts only when it is >= --min-mm2 and at
least --min-w mm wide (width = 2 x area / perimeter), because a 0.4 mm nozzle prints nothing smaller.

usage:
  python scripts/qa/disagreement.py A.npz B.npz [--circles CIRCLES.json [--prefix r8. --part bride]] [--out D.npz]
         [--json REPORT.json] [--min-mm2 0.5 --min-w 0.3 --hit-mm 1.0] [--map 0=0,1=1,...]
A.npz, B.npz: v, f, l.  The same faces, or two meshes of the same surface (B is read at A's centroids).
--map: B's label ids -> A's (when the two palettes are ordered differently).
CIRCLES.json: a list [{"name"|"id", "at": [x,y,z], "radius"}] or {"fixtures": [...]}; --prefix / --part filter it.
Report: the share of the surface inside the cleaned disagreement; per circle: HIT (a disagreement face within
max(radius, --hit-mm) of the centre) and the share of the circle's own area that disagrees.
Kill test #3 passes when the hit circles hold >= 70 % of the circle area while the disagreement covers <= 10 % of the
surface.  --out writes the per-face mask (dis) and the piece ids.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts" / "qa"))
from qa_az.core import components  # noqa: E402
import clay_parts as CP  # noqa: E402


def clean_mask(P, dis, min_mm2=0.5, min_w=0.3):
    """keep the connected pieces of `dis` that a nozzle would print -> (mask, piece id per face or -1, table)."""
    E = P.edges(); fa, fb = E["fa"], E["fb"]
    el = np.linalg.norm(P.V[E["e"][:, 0]] - P.V[E["e"][:, 1]], axis=1)
    both = dis[fa] & dis[fb]
    nc, comp = components(len(P.F), fa[both], fb[both])
    area = np.bincount(comp[dis], P.area[dis], nc)
    rim = dis[fa] ^ dis[fb]
    per = np.bincount(np.where(dis[fa[rim]], comp[fa[rim]], comp[fb[rim]]), el[rim], nc)
    width = 2 * area / np.maximum(per, 1e-9)
    ok = (area >= min_mm2) & (width >= min_w)
    keep = dis & ok[comp]
    ids = np.full(len(P.F), -1, np.int64)
    new = np.cumsum(ok) - 1
    ids[keep] = new[comp[keep]]
    return keep, ids, dict(area=area[ok], width=width[ok])


def load_circles(path, prefix=None, part=None):
    d = json.loads(Path(path).read_text())
    fx = d.get("fixtures", d.get("circles", [])) if isinstance(d, dict) else d
    out = []
    for c in fx:
        nm = str(c.get("id", c.get("name", "")))
        if prefix and not any(nm.startswith(p) for p in prefix.split(",")):
            continue
        if part and c.get("part", part) != part:
            continue
        if "at" in c:
            out.append((nm, np.asarray(c["at"], float), float(c.get("radius", 1.5))))
    return out


def circle_report(P, keep, circles, hit_mm=1.0):
    rows = []
    if not circles:
        return rows
    tree = cKDTree(P.cent)
    for nm, at, r in circles:
        inn = np.asarray(tree.query_ball_point(at, r), np.int64)
        near = np.asarray(tree.query_ball_point(at, max(r, hit_mm)), np.int64)
        a = float(P.area[inn].sum()) if len(inn) else float(np.pi * r * r)
        rows.append(dict(name=nm, radius=r, area_mm2=a, hit=bool(len(near) and keep[near].any()),
                         share=float(P.area[inn][keep[inn]].sum() / a) if len(inn) and a > 0 else 0.0,
                         on_model=bool(len(near))))
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("a"); ap.add_argument("b")
    ap.add_argument("--circles"); ap.add_argument("--prefix"); ap.add_argument("--part")
    ap.add_argument("--min-mm2", type=float, default=0.5); ap.add_argument("--min-w", type=float, default=0.3)
    ap.add_argument("--hit-mm", type=float, default=1.0)
    ap.add_argument("--map", help="B label -> A label, e.g. 0=0,1=2,2=1")
    ap.add_argument("--out"); ap.add_argument("--json")
    a = ap.parse_args(argv)
    P = CP.load_part(a.a)
    zb = np.load(a.b, allow_pickle=False)
    kb = {x.lower(): x for x in zb.files}
    Lb = zb[kb["l"]].astype(np.int64)
    valid = np.ones(len(P.F), bool)
    if len(Lb) != len(P.F) or not np.array_equal(zb[kb["f"]][:100], P.F[:100]):
        Vb = zb[kb["v"]].astype(np.float64); Fb = zb[kb["f"]].astype(np.int64)
        d, j = cKDTree(Vb[Fb].mean(1)).query(P.cent, workers=-1)
        Lb = Lb[j]; valid = d <= 0.3
    if a.map:
        m = np.arange(int(Lb.max()) + 1)
        for kv in a.map.split(","):
            k, v = kv.split("="); m[int(k)] = int(v)
        Lb = m[Lb]
    if "ignore" in P.extra:
        valid &= ~P.extra["ignore"].astype(bool)
    raw = (P.L != Lb) & valid
    keep, ids, tab = clean_mask(P, raw, a.min_mm2, a.min_w)
    tot = float(P.area[valid].sum())
    rep = dict(a=str(a.a), b=str(a.b), surface_mm2=tot, raw_share=float(P.area[raw].sum() / tot),
               share=float(P.area[keep].sum() / tot), pieces=int(len(tab["area"])),
               pieces_mm2=float(tab["area"].sum()))
    print(f"  disagreement: raw {rep['raw_share']:.4f} of the surface, printable pieces {rep['share']:.4f} "
          f"({rep['pieces']} pieces, {rep['pieces_mm2']:.1f} mm2)")
    if a.circles:
        rows = [r for r in circle_report(P, keep, load_circles(a.circles, a.prefix, a.part), a.hit_mm) if r["on_model"]]
        ca = sum(r["area_mm2"] for r in rows)
        hit_area = sum(r["area_mm2"] for r in rows if r["hit"])
        rep["circles"] = rows
        rep["circle_summary"] = dict(n=len(rows), hit=sum(r["hit"] for r in rows),
                                     hit_area_share=hit_area / ca if ca else None,
                                     literal_area_share=sum(r["area_mm2"] * r["share"] for r in rows) / ca if ca else None)
        s = rep["circle_summary"]
        if rows:
            rep["pass"] = bool(s["hit_area_share"] >= 0.70 and rep["share"] <= 0.10)
            print(f"  circles: {s['hit']}/{s['n']} hit, holding {s['hit_area_share']:.2f} of the circle area "
                  f"(literal disagreeing share of the circle area {s['literal_area_share']:.2f})  ->  "
                  f"{'PASS' if rep['pass'] else 'FAIL'} (need >= 0.70 at <= 0.10 of the surface)")
            for r in rows:
                print(f"     {'HIT ' if r['hit'] else 'miss'} {r['name'][:60]:60s} r {r['radius']:.2f}  share {r['share']:.2f}")
    if a.out:
        np.savez_compressed(a.out, dis=keep, piece=ids.astype(np.int32))
    if a.json:
        Path(a.json).write_text(json.dumps(rep, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
