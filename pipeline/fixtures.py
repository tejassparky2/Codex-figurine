"""Owner circles as regression fixtures (docs/WORKFLOW_V2.md S6; docs/RULES.md 4.8).

A fixture is a 3D point, a radius and an expectation.  It is stored in model millimetres, not as face ids or
pixels, so it survives every rebuild of the mesh and can be checked on the exported 3MF.

circles.json
{
  "job": "<job id>",
  "palette": {"skin": ["#DEA485", "#E6BAA8"], "black": "#141414", ...},     # colour names -> hex(es)
  "fixtures": [
    {"id": "r10-gp-temple", "round": 10, "note": "temple arm near the hinge",
     "at": [x, y, z], "radius": 2.5,
     "view_dir": [0, 1, 0],            # camera forward when it was circled: only faces turned to it are judged
     "expect": {"kind": "colour", "colour": "black", "min_share": 0.98}
             | {"kind": "not", "colour": "black", "max_mm2": 0.05}
             | {"kind": "clean_boundary", "colours": ["skin", "black"], "allow": [], "max_islands": 0}
             | {"kind": "todo"}        # a circle nobody has given an expectation yet: always fails
    }
  ]
}

Kinds
  colour          at least min_share of the judged area has that colour
  not             at most max_mm2 of that colour inside the circle
  clean_boundary  only the named colours (+ allow) are present, there is no island under ISLAND_MM2 of any colour,
                  and every boundary between the named colours is smooth (boundary.RAGGED).  This is the owner's
                  "do how you do in Blender": a designed edge, not a texture guess.
Solver inputs (corrections.json) and these checks are separate files on purpose, so a correction cannot make its
own test pass by construction.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from . import boundary as B
from .model import colour_index

ISLAND_MM2 = 1.5
SPECK_FLOOR_MM2 = 0.01
FACING = 0.2          # a face is judged when normal . view_dir < FACING (turned towards the camera)
KINDS = ("colour", "not", "clean_boundary", "todo")


def load(path, names=None):
    """names: colour names from the command line (model.read_names); they fill what the file's palette lacks."""
    from .model import merge_names
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    d.setdefault("fixtures", [])
    d["palette"] = merge_names(d.get("palette"), names)
    for fx in d["fixtures"]:
        validate(fx, d["palette"])
    return d


def save(d, path):
    Path(path).write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")


def validate(fx, names):
    for k in ("id", "at", "radius", "expect"):
        if k not in fx:
            raise ValueError(f"fixture {fx.get('id', '?')}: missing '{k}'")
    e = fx["expect"]
    if e.get("kind") not in KINDS:
        raise ValueError(f"fixture {fx['id']}: kind must be one of {KINDS}")
    cols = [e["colour"]] if "colour" in e else list(e.get("colours", [])) + list(e.get("allow", []))
    for c in cols:
        if c not in names:
            raise ValueError(f"fixture {fx['id']}: colour '{c}' is not in the palette names")
    if e["kind"] == "clean_boundary" and len(e.get("colours", [])) < 2:
        raise ValueError(f"fixture {fx['id']}: clean_boundary needs two or more colours")


def _judged(model, fx):
    """Faces inside the circle that face the camera it was drawn from."""
    wide = B.faces_near(model.V, model.F, fx["at"], float(fx["radius"]))
    for q in fx.get("more_at", []):                           # one hand-drawn loop tiled by several circles
        wide = np.union1d(wide, B.faces_near(model.V, model.F, q, float(fx["radius"])))
    if len(wide) and fx.get("view_dir") is not None:
        P = model.V[model.F[wide]].astype(np.float64)
        n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        keep = (n @ np.asarray(fx["view_dir"], float)) < FACING
        wide = wide[keep]
    return wide


def check_one(model, fx, names):
    """-> dict(id, status PASS|FAIL|ABSENT, detail, ...).  ABSENT = this file has no surface at the fixture."""
    e = fx["expect"]
    out = {"id": fx["id"], "kind": e["kind"], "note": fx.get("note", "")}
    if e["kind"] == "todo":
        return {**out, "status": "FAIL", "detail": "no expectation written yet (kind: todo)"}
    ids = _judged(model, fx)
    if not len(ids):
        return {**out, "status": "ABSENT", "detail": "no surface within the radius in this file"}
    P = model.V[model.F[ids]].astype(np.float64)
    area = 0.5 * np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1)
    L = model.L[ids].astype(np.int64)
    tot = float(area.sum())
    seen = {}
    for nm in names:
        k = colour_index(model, names, nm)
        if k is not None:
            a = float(area[L == k].sum())
            if a > 0:
                seen[nm] = round(a, 3)
    out["area_mm2"] = round(tot, 3)
    out["colours_mm2"] = seen
    if model.share is not None and (model.share[ids] < 0.999).any():
        out["warning"] = "partly painted triangles inside the circle (brush-split paint)"

    if e["kind"] == "colour":
        k = colour_index(model, names, e["colour"])
        share = float(area[L == k].sum()) / tot if k is not None else 0.0
        ok = share >= e.get("min_share", 0.98)
        return {**out, "status": "PASS" if ok else "FAIL", "detail": f"{e['colour']} {share * 100:.1f} % of the circle"}

    if e["kind"] == "not":
        k = colour_index(model, names, e["colour"])
        a = float(area[L == k].sum()) if k is not None else 0.0
        ok = a <= e.get("max_mm2", 0.05)
        return {**out, "status": "PASS" if ok else "FAIL", "detail": f"{e['colour']} {a:.3f} mm2 inside the circle"}

    # clean_boundary ---------------------------------------------------------------------------------------
    cols = list(e["colours"])
    idx = {nm: colour_index(model, names, nm) for nm in cols + list(e.get("allow", []))}
    problems = []
    missing = [nm for nm in cols if idx[nm] is None or not (L == idx[nm]).any()]
    if missing:
        problems.append(f"expected colour(s) not present: {', '.join(missing)}")
    allowed = np.isin(L, [v for v in idx.values() if v is not None])
    foreign = float(area[~allowed].sum())
    if foreign > max(0.02 * tot, 0.02):
        problems.append(f"{foreign:.2f} mm2 of other colours")
    topo = B.Topo(model.V, model.F, ids)
    cc, ca, _col = B.components(topo, L)
    nb = np.bincount(np.r_[topo.fa, topo.fb], minlength=topo.nf)
    edge_comp = np.unique(cc[nb < 3])                          # pieces cut by the circle are not islands
    small = (ca < ISLAND_MM2) & (ca > SPECK_FLOOR_MM2)
    small[edge_comp] = False
    n_isl = int(small.sum())
    out["islands"] = n_isl
    out["islands_mm2"] = round(float(ca[small].sum()), 3)
    if n_isl > e.get("max_islands", 0):
        problems.append(f"{n_isl} island(s), {ca[small].sum():.2f} mm2")
    out["boundaries"] = {}
    any_boundary = False
    for i in range(len(cols)):
        for j in range(i + 1, len(cols)):
            a_, b_ = idx[cols[i]], idx[cols[j]]
            if a_ is None or b_ is None:
                continue
            r = B.raggedness(topo, L, a_, b_, max_wiggle=e.get("max_wiggle"), max_rms=e.get("max_rms"))
            if r["length_mm"] <= 0:
                continue
            any_boundary = True
            out["boundaries"][f"{cols[i]}|{cols[j]}"] = r
            if r["ragged"]:
                problems.append(f"{cols[i]}|{cols[j]} ragged (rms {r['rms_mm']:.3f} mm, wiggle {r['wiggle']:.2f} "
                                f"rad/mm, {r['fragments']} fragments over {r['length_mm']:.1f} mm)")
    if not any_boundary and not missing:
        problems.append("the named colours do not touch inside the circle")
    return {**out, "status": "FAIL" if problems else "PASS", "detail": "; ".join(problems) or "clean"}


def check(models, circles):
    """Check every fixture on every model (several part files are fine).  A fixture passes when it is present in at
    least one file and passes in every file where it is present.  -> (rows, n_fail)."""
    names = circles["palette"]
    rows, fail = [], 0
    for fx in circles["fixtures"]:
        res = [dict(check_one(m, fx, names), file=m.source) for m in models]
        present = [r for r in res if r["status"] != "ABSENT"]
        if not present:
            row = {"id": fx["id"], "status": "FAIL", "detail": "ABSENT in every file given", "kind": fx["expect"]["kind"],
                   "note": fx.get("note", "")}
        else:
            bad = [r for r in present if r["status"] == "FAIL"]
            row = bad[0] if bad else present[0]
        fail += row["status"] == "FAIL"
        rows.append(row)
    return rows, fail
