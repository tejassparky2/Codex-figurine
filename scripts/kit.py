#!/usr/bin/env python3
"""Shared builders for the end of a job, driven by JOB.yaml: flat soles, per-person parts, base + plaque, and the
per-part printer files with their pause plans.  Also reachable as `fig.py soles | parts | base | export`.

    python scripts/kit.py soles  JOB.yaml whole/final.npz whole/final_flat.npz [--cut 1.2] [--max-cut 1.5]
    python scripts/kit.py split  JOB.yaml whole/final_flat.npz parts/ --person person.npy [--names a,b,c]
                                 [--own-colours] [--drop-duplicate-slivers]
    python scripts/kit.py base   JOB.yaml base/ --figure parts/*.npz [--render] [--name "..."]
    python scripts/kit.py export JOB.yaml models/parts/ parts/a.npz parts/b.npz [--names skin,black,...]
                                 [--tilt -34.5 | --upright] [--merge gold=white] [--prefix Job] [--slice]

Order: colour the whole model -> soles (so every person stands on one floor) -> split -> export, base last.
soles   exact plane cut of the bottom (owner: 1-1.5 mm) when under 80 % of the footprint touches the floor.
split   one closed part per person with shared glue membranes.  FAILS (exit 1, nothing written for that part) on
        open edges, extra bodies, duplicate faces/slivers.  --person: part index per face, in the order of JOB.yaml
        `people` (or --names); it may index the faces of an earlier mesh when the .npz carries `parent`.
base    wedge base + plaque from the parts' own footprint; JOB.yaml `base:` (text lines, heart, flat_top, ...).
export  per part: the 4-head plan at the print tilt first; when none exists there, upright (owner 2026-12-01); when
        none exists either way it stops with the colliding colours and the owner's options (exit 2).  Writes the
        paint_color 3MF through export_paint.py (+ print_gate), <name>.plan.json and <name>.print-notes.txt.
Labels in a .npz index the JOB.yaml palette in its written order, unless --names gives the order.
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import pause_plan as pp  # noqa: E402
from pipeline import job as JB  # noqa: E402
from pipeline import rules as R  # noqa: E402

PY = sys.executable


def _job(path):
    d = JB.load(path)
    d.setdefault("printer", {})
    return d


def _load_mesh(path):
    path = Path(path)
    if path.suffix.lower() == ".npz":
        z = np.load(path)
        return {k: z[k] for k in z.files}
    V, F, S, hexes = pp.load_painted(path)
    return {"v": V, "f": F, "l": np.asarray(S) - 1, "_hexes": hexes}


def _palette(job, names_arg=None):
    """[(colour name, spool, slicer hex)] in label order."""
    pal = job.get("palette") or {}
    order = [n.strip() for n in names_arg.split(",")] if names_arg else list(pal)
    out = []
    for n in order:
        if n in ("-", ""):
            out.append(("-", "-", "#808080"))
            continue
        if n not in pal:
            raise SystemExit(f"colour {n!r} is not in the JOB.yaml palette ({', '.join(pal)})")
        sp = pal[n]["spool"] if isinstance(pal[n], dict) else pal[n]
        hx = (pal[n].get("hex") if isinstance(pal[n], dict) else None) or R.SHELF.get(sp)
        if not hx:
            raise SystemExit(f"spool {sp!r} (colour {n}) is not on the shelf (pipeline/rules.py SHELF) and has no hex")
        out.append((n, sp, hx))
    return out


# ------------------------------------------------------------------ soles
def _one_sole(out, spec):
    """after the plane cut: arch, heel step and hollow heel of every shoe are filled to ONE flat sole (owner 2026-12-19, 2026-12-23; RULES 5.7b).  JOB.yaml soles: {fill: false} turns it off."""
    if spec.get("fill", True) is False or "l" not in out: return out
    from pipeline import solecut as SC; from scipy.spatial import cKDTree
    V, F = np.asarray(out["v"], float), np.asarray(out["f"], np.int64)
    try: V2, F2, L2, rep = SC.flat_soles(V, F, out["l"], high=float(spec.get("fill_mm", 3.2)))
    except Exception as e:  # noqa: BLE001
        print("SOLES NOT FILLED:", type(e).__name__, e); return out
    if not rep or all(r["after"] - r["before"] < 2 for r in rep): return out
    near = cKDTree(V[F].mean(1)).query(V2[F2].mean(1), workers=-1)[1]; new = {"v": V2, "f": F2, "l": np.asarray(L2).astype(np.asarray(out["l"]).dtype)}
    for k, q in out.items():
        if k in new: continue
        q = np.asarray(q); new[k] = q[near] if q.ndim and len(q) == len(F) else q
    if "cap" in new:      # the floor faces of the new mesh
        z = V2[F2][:, :, 2]; new["cap"] = (z.max(1) < V2[:, 2].min() + 1e-5)
        if "parent" in new: new["parent"] = np.where(new["cap"], -1, new["parent"])
    print("one flat sole per shoe: " + "; ".join(f"at {r['at']} {r['before']} -> {r['after']} mm2 on the floor" for r in rep)); return new


def cmd_soles(a):
    from pipeline import solecut as SC
    job = _job(a.job)
    spec = job.get("soles") or {}
    m = _load_mesh(a.mesh)
    arrays = {k: v for k, v in m.items() if k not in ("v", "f") and not k.startswith("_")}
    cut = a.cut if a.cut is not None else spec.get("cut_mm")
    max_cut = a.max_cut if a.max_cut is not None else spec.get("max_cut_mm", SC.MAX_CUT_MM)
    out, rep = SC.flatten(m["v"], m["f"], arrays, cut_mm=cut, max_cut=max_cut)
    out = _one_sole(out, spec)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    np.savez(a.out, **out)
    Path(str(a.out) + ".soles.json").write_text(json.dumps(rep, indent=1))
    if rep["cut_mm"] == 0 and rep["ok"]:
        print(f"soles: already flat ({rep['before']['contact_share']:.0%} of the footprint touches); copied unchanged")
    if not rep["ok"]:
        print(f"SOLES NOT FLAT: {rep['after'].get('contact_share', 0):.0%} of the footprint touches after a "
              f"{rep['cut_mm']} mm cut (need {R.SOLE_CONTACT_MIN:.0%}). Owner's call: a deeper cut (--cut), or a "
              f"flat-top base and sanding.")
        return 1
    return 0


# ------------------------------------------------------------------ split
def cmd_split(a):
    from pipeline import parts as PT
    job = _job(a.job)
    people = job.get("people") or []
    names = [n.strip() for n in a.names.split(",")] if a.names else [p["id"] for p in people]
    m = _load_mesh(a.mesh)
    V, F, L = m["v"], np.asarray(m["f"], np.int64), np.asarray(m["l"]).astype(int)
    person = np.load(a.person).astype(int)
    if len(person) != len(F):
        if "parent" in m and person.shape[0] > int(np.max(m["parent"])):
            par = np.asarray(m["parent"]).astype(np.int64)
            # `parent` points into the mesh the person map was made for; a person map of ANOTHER mesh (e.g. the
            # contour-split one when parent points to the pre-split mesh) indexes garbage and mixes the people
            # (couple 2026-12-03: one part took 4.0 M of 4.1 M faces and ran 25 min).  Same length or refuse.
            if int(par.max()) + 1 < 0.98 * len(person):
                raise SystemExit(f"{a.person}: {len(person)} entries, but `parent` points into a mesh of about "
                                 f"{int(par.max()) + 1} faces. Pass the person map of THAT mesh")
            if (par < 0).any():                                    # caps of a sole cut: nearest real face
                from pipeline import solecut as SC
                tmp = np.where(par >= 0, person[np.maximum(par, 0)], -1)
                person = SC.cap_labels(np.asarray(V, float), F, par < 0, tmp)
            else:
                person = person[par]
        else:
            raise SystemExit(f"{a.person}: {len(person)} entries, the mesh has {len(F)} faces and no usable `parent`")
    if a.soles:                                    # one floor for everybody: cut the whole model, then split
        from pipeline import solecut as SC
        cutm, srep = SC.flatten(V, F, {"l": L, "person": person},
                                max_cut=(job.get("soles") or {}).get("max_cut_mm", SC.MAX_CUT_MM))
        cutm = _one_sole(cutm, job.get("soles") or {})
        V, F, L, person = cutm["v"], np.asarray(cutm["f"], np.int64), cutm["l"].astype(int), cutm["person"].astype(int)
    allow = None
    if a.own_colours:
        order = [n for n, _, _ in _palette(job, a.palette_names)]
        allow = {}
        for i, p in enumerate(people):
            cs = {c for _, c in JB._colours_of(p.get("objects"))} | set(p.get("extra_colours") or [])
            allow[i] = [order.index(c) for c in cs if c in order]
    try:
        parts, rep = PT.split(V, F, L, person, names, allow=allow,
                              island_share=(job.get("parts") or {}).get("island_share", PT.ISLAND_SHARE))
    except PT.SplitError as e:
        print(f"SPLIT FAILED: {e}")
        return 1
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    rc = 0
    for i, (pt, r) in enumerate(zip(parts, rep["parts"])):
        if pt is not None and not r["ok"] and a.drop_duplicate_slivers:
            pt2, dropped = PT.drop_extra_bodies(pt)
            if dropped:
                r2 = PT.check_part(pt2)
                r2["dropped_duplicate_faces"] = dropped
                pt, r = pt2, r2
                rep["parts"][i] = r
        line = (f"{r['name']:10s} {r.get('faces', 0):9,d} faces  open edges {r.get('open_edges')}  bodies "
                f"{r.get('bodies')}  manifold {r.get('manifold')}  vol {r.get('volume_mm3', 0):9.0f} mm3  glue "
                f"{r.get('glue_mm2', 0):7.1f} mm2")
        sole = r.get("sole")
        if sole and sole["footprint_mm2"] > 20:
            line += f"  soles {sole['contact_share']:.1%}"
            if sole["contact_share"] < R.SOLE_CONTACT_MIN and not a.no_sole_check:
                r["ok"] = False
                r["problems"].append(f"soles: {sole['contact_share']:.1%} of the footprint touches the floor, under "
                                     f"{R.SOLE_CONTACT_MIN:.0%}: run with --soles (plane cut) or `kit.py soles`")
        if r["ok"]:
            np.savez(out / f"{r['name']}.npz", v=pt["v"], f=pt["f"], l=pt["l"], cap=pt["cap"], src=pt["src"])
            print(line + "  OK")
        else:
            rc = 1
            print(line + "  FAIL: " + "; ".join(r["problems"]))
    from pipeline.parts import MEMBRANE_OUT_MAX
    if rep.get("membrane_outside_after"):
        bad = rep["membrane_outside_share"] > MEMBRANE_OUT_MAX
        print(f"{'FAIL' if bad else 'note'}: {rep['membrane_outside_after']} of {rep['membrane_vertices']} glue-face "
              f"vertices still poke out of the solid ({rep['membrane_outside_share']:.2%}; limit {MEMBRANE_OUT_MAX:.1%})")
        rc = 1 if bad else rc
    rep["ok"] = rc == 0
    (out / "parts_report.json").write_text(json.dumps(rep, indent=1))
    print(f"volume: whole {rep['volume_in_mm3']:.0f} mm3, parts together {rep['volume_parts_mm3']:.0f} mm3; "
          f"{rep['faces_changed_part']} faces changed part (islands, pinches)")
    return rc


# ------------------------------------------------------------------ base
def cmd_base(a):
    from pipeline import basekit as BK
    job = _job(a.job)
    spec = dict(job.get("base") or {})
    if a.text:
        spec["text"] = a.text
    if a.flat_top:
        spec["flat_top"] = True
    Vs, Fs, n = [], [], 0
    for f in a.figure:
        m = _load_mesh(f)
        Vs.append(np.asarray(m["v"], float))
        Fs.append(np.asarray(m["f"], np.int64) + n)
        n += len(Vs[-1])
    V, F = np.vstack(Vs), np.vstack(Fs)
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    fit = BK.measure_fit(V, F, low_mm=a.low)
    (out / "fit.json").write_text(json.dumps(fit))
    try:
        built = BK.build(fit, spec)
    except BK.BaseError as e:
        print(f"BASE FAILED: {e}")
        return 1
    info = built["info"]
    name = a.name or f"{job.get('job', 'figure')}-base"
    path = out / f"{name}{'-flat-top' if info['flat_top'] else ''}-U1.3mf"
    rb = BK.write_3mf(path, built, name=name)
    info["file"], info["readback"] = str(path), rb
    info["foot_contact_mm2"] = fit.get("contact_mm2")
    if not rb["ok"]:
        info["problems"].append("3MF read-back differs from what was built")
        info["ok"] = False
    txt = BK.notes(info, job.get("job", "figure"))
    (out / f"{name}.print-notes.txt").write_text(txt, encoding="utf-8")
    if built["plaque"] is None:                                  # plain base (no text)
        np.savez(out / "assembled.npz", bv=built["base"][0], bf=built["base"][1], fig_off=np.array(info["figure_offset_mm"]))
    else:
        np.savez(out / "assembled.npz", bv=built["base"][0], bf=built["base"][1], pv=built["plaque_installed"],
                 pf=built["plaque"][1], pl=built["plaque"][2], fig_off=np.array(info["figure_offset_mm"]))
    if a.render:
        try:
            info["renders"] = BK.render(built, out, prefix=name)
        except Exception as e:                                   # noqa: BLE001  (no GL context: say so)
            info["renders"] = f"not rendered: {e}"
    (out / f"{name}.base.json").write_text(json.dumps(info, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {path}: {rb['faces']:,} faces, filaments {rb['filaments']}, read-back {'OK' if rb['ok'] else 'FAIL'}")
    print(txt.strip())
    for pr in info["problems"]:
        print("PROBLEM:", pr)
    return 0 if info["ok"] else 1


# ------------------------------------------------------------------ export
def plan_part(V, F, L, tilt, heads=R.HEADS, margin=R.COUNT_MARGIN_MM, min_gap=R.PAUSE_GAP_TARGET_MM, band=0.2):
    """4-head plan of one part at one tilt.  Returns dict(ok, plan | collide)."""
    Vt = pp.tilt(np.asarray(V, float), tilt)
    r, lo, hi = pp.slot_ranges(Vt, F, L + 1)
    slots, present = pp.band_counts(lo, hi, L + 1, band, margin, float(Vt[:, 2].max()))
    out = {"tilt": tilt, "height_mm": round(float(Vt[:, 2].max()), 2), "colours": [int(s) - 1 for s in slots],
           "area_mm2": {int(k) - 1: v["area_mm2"] for k, v in r.items()}}
    cnt = present.sum(1)
    if cnt.max() > heads:
        j = int(cnt.argmax())
        over = np.flatnonzero(cnt > heads)
        out.update(ok=False, collide=[int(slots[i]) - 1 for i in np.flatnonzero(present[j])],
                   collide_z_mm=[round(float(over.min() * band), 1), round(float((over.max() + 1) * band), 1)])
        return out
    plan = pp.assign_heads_min_pauses(r, heads, margin, min_gap)
    if plan is None:
        out.update(ok=False, collide=[], collide_z_mm=None)
        return out
    out.update(ok=True, plan=[[(float(a_), float(b_), int(k) - 1) for a_, b_, k in segs] for segs in plan if segs])
    return out


def _runs(seq):
    """A colour that returns on the same head in a later height band is one spool, not "Black -> Black"
    (benchmark on the cap bust, 2026-12-02: the print notes listed a swap that is not one)."""
    out = []
    for x in seq:
        if not out or out[-1] != x:
            out.append(x)
    return out


def _slots_and_swaps(plan, n_labels, margin):
    to_slot, swaps, cur = [0] * n_labels, [], {}
    for s_lo, h, k in sorted((s_lo, h, k) for h, segs in enumerate(plan) for (s_lo, _, k) in segs):
        if k not in cur:
            cur[k] = h
            to_slot[k] = h
        elif cur[k] != h:
            swaps.append(f"{k}:{h}@{s_lo - margin:.2f}")
            cur[k] = h
    pauses = []
    for h, segs in enumerate(plan):
        for (_, h1, k1), (l2, _, k2) in zip(segs[:-1], segs[1:]):
            if k1 != k2:
                pauses.append({"head": h, "from": k1, "to": k2, "gap_mm": round(l2 - h1, 2),
                               "window_mm": [round(h1 + margin, 2), round(l2 - margin, 2)],
                               # EARLIEST: 0.8 mm (5 layers) after the old colour ends, never past the middle (owner 2026-12-18,
                               # boy: silver ended at layer 136 but the swap came at 219; "sooner", moved later only to fit a night start)
                               "pause_at_mm": round(min(h1 + 0.8, (h1 + l2) / 2), 2)})
    return to_slot, swaps, sorted(pauses, key=lambda p: p["pause_at_mm"])


def cmd_export(a):
    job = _job(a.job)
    pr = job["printer"]
    pal = _palette(job, a.names)
    heads, layer = int(pr.get("heads", R.HEADS)), 0.16
    whole_group = len(job.get("people") or []) > 1 and len(a.parts) == 1
    tilt = a.tilt if a.tilt is not None else float(pr.get("tilt_deg", R.TILT_DEG))
    order = [0.0] if a.upright else [tilt] + ([0.0] if pr.get("allow_upright", True) and tilt != 0 else [])
    merge = {}
    for m_ in a.merge or []:
        x, y = m_.split("=")
        names = [n for n, _, _ in pal]
        merge[names.index(x)] = names.index(y)
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    prefix = a.prefix or str(job.get("job", "part"))
    rc_all, summary = 0, []
    for f in a.parts:
        nm = Path(f).stem
        z = np.load(f)
        V, F, L = np.asarray(z["v"], float), np.asarray(z["f"], np.int64), np.asarray(z["l"]).astype(int)
        if L.max() >= len(pal):
            raise SystemExit(f"{f}: label {L.max()} but only {len(pal)} colour names; pass --names in label order")
        src = Path(f)
        if merge:
            L = np.array([merge.get(i, i) for i in range(len(pal))])[L]
            src = out / f"{nm}.merged.npz"
            np.savez(src, v=V, f=F, l=L.astype(np.int16))
        tries = [plan_part(V, F, L, t, heads) for t in order]
        cap = int(pr.get("max_tilt_pauses", R.MAX_TILT_PAUSES))
        for t in tries:              # owner 2026-12-03: tilt only when the tilted print needs <= cap STOPS (RULES 5.2a);
            if t["ok"] and t["tilt"] != 0:   # swaps whose windows overlap share one stop
                n_stop = pp.count_stops(t["plan"], R.COUNT_MARGIN_MM)[0]
                if n_stop > cap:
                    t["ok"], t["too_many_pauses"] = False, n_stop
        good = next((t for t in tries if t["ok"]), None)
        scanned = []
        if whole_group and not a.upright and not tries[0]["ok"]:
            from group_orientation import scan
            candidate, scanned = scan(V, F, L + 1, heads=heads, layer=layer, cap=min(2, cap),
                                      margin=R.COUNT_MARGIN_MM, gap=R.PAUSE_GAP_TARGET_MM,
                                      face_normals=pr.get("face_normals", ((0., -1., 0.),)),
                                      face_centres=pr.get("face_centres"))
            if candidate:
                good = {**candidate, "plan": [[(lo, hi, k - 1) for lo, hi, k in seq]
                                             for seq in candidate["plan"] if seq]}
        if good is None and not whole_group:  # legacy single-person fallback
            good = next((t for t in tries if t.get("too_many_pauses")), None)
        info = {"part": nm, "source": str(f), "size_mm": [round(float(x), 2) for x in np.ptp(V, 0)],
                "tried": [{"tilt": t["tilt"], "ok": t["ok"], "swaps": (pp.count_pauses(t["plan"]) if t.get("plan") else None),
                           "stops": (pp.count_stops(t["plan"], R.COUNT_MARGIN_MM)[0] if t.get("plan") else None),
                           "collide": [pal[k][0] for k in t.get("collide", [])], "collide_z_mm": t.get("collide_z_mm")}
                          for t in tries],
                "orientation_scan": scanned,
                "merged": {pal[k][0]: pal[v][0] for k, v in merge.items()}, "hand_paint_mm2": 0.0}
        if good is None:
            rc_all = max(rc_all, 2)
            print(f"{nm}: NO {heads}-HEAD PLAN")
            for t in tries:
                where = "upright" if t["tilt"] == 0 else f"tilted {t['tilt']} deg"
                if t.get("collide"):
                    cs = sorted(t["collide"], key=lambda k: t["area_mm2"].get(k, 0))
                    print(f"  {where}: {len(cs)} colours between {t['collide_z_mm'][0]} and {t['collide_z_mm'][1]} mm: "
                          + ", ".join(f"{pal[k][0]} ({t['area_mm2'].get(k, 0):.0f} mm2)" for k in cs))
                    info.setdefault("smallest_colliding", pal[cs[0]][0])
                else:
                    print(f"  {where}: at most {heads} colours per height, but no head order fits (colours interleave)")
            print("  Ask the owner to choose an orientation or approve a colour change for the intact model.")
            (out / f"{prefix}-{nm}.plan.json").write_text(json.dumps(info, indent=1))
            summary.append((nm, "NO PLAN"))
            continue
        t_used, plan = good["tilt"], good["plan"]
        turn_used = good.get("turn", 0)
        to_slot, swaps, pauses = _slots_and_swaps(plan, len(pal), R.COUNT_MARGIN_MM)
        thin = [p for p in pauses if p["gap_mm"] < R.PAUSE_GAP_MIN_MM]
        hexes = [pal[segs[0][2]][2] for segs in plan]
        three = out / f"{prefix}-{nm}-U1.3mf"
        info.update({
            "file": str(three), "tilt_deg": t_used, "turn_deg": turn_used, "layer_mm": layer,
            "print": "upright (straight)" if t_used == 0 else f"turn {turn_used} deg about Z, tilt {t_used} deg about X",
            "why": ("ranked intact group orientation" if "turn" in good else
                    ("planned at the print tilt" if not good.get("too_many_pauses") else
                     f"{good['too_many_pauses']} stops at the tilt (owner tilts only with <= {cap}) but no upright plan")
                    if t_used == order[0] else
                    (f"{tries[0]['too_many_pauses']} stops at {order[0]} deg, more than {cap}, so upright "
                     f"(owner rule 2026-12-03)" if tries[0].get("too_many_pauses") else
                     f"no {heads}-head plan at {order[0]} deg ({', '.join(info['tried'][0]['collide']) or 'interleaved'}"
                     f"), so upright (owner rule 2026-12-01)")),
            "height_at_tilt_mm": good["height_mm"],
            "heads": [{"tool": f"T{h + 1}", "hex": hexes[h], "spools": _runs([pal[k][1] for _, _, k in segs]),
                       "colours": _runs([pal[k][0] for _, _, k in segs])} for h, segs in enumerate(plan)],
            "pauses": [{"tool": f"T{p['head'] + 1}", "from": pal[p["from"]][1], "to": pal[p["to"]][1],
                        "pause_at_mm": p["pause_at_mm"], "layer": int(math.ceil(p["pause_at_mm"] / layer)),
                        "window_mm": p["window_mm"], "gap_mm": p["gap_mm"]} for p in pauses],
            "to_slot": to_slot, "swaps": swaps,
            "glue_faces": int(np.asarray(z["cap"]).sum()) if not whole_group and "cap" in z.files else 0})
        if thin:
            rc_all = max(rc_all, 1)
            print(f"{nm}: FAIL: pause gap {min(p['gap_mm'] for p in thin)} mm is under {R.PAUSE_GAP_MIN_MM} mm (RULES 9.3)")
            (out / f"{prefix}-{nm}.plan.json").write_text(json.dumps(info, indent=1))
            summary.append((nm, "PAUSE GAP TOO THIN"))
            continue
        cmd = [PY, str(HERE / "export_paint.py"), str(src), str(three), "--palette", ",".join(hexes), "--to-slot",
               ",".join(map(str, to_slot)), "--tilt-x", str(t_used), "--turn", str(turn_used),
               "--layer", str(layer), "--name", f"{prefix}-{nm}",
               "--finish-palette", ",".join(h for _, _, h in pal)]
        for s in swaps:
            cmd += ["--swap", s]
        if whole_group:
            cmd += ["--intact"]
        for p in pauses:      # every export, not only groups: a single figure lost its planned pause silently (2026-12-17)
            cmd += ["--pause", f"{p['pause_at_mm']}:{p['head'] + 1}"]
        decl = a.declared or (Path(a.job).with_name((job.get("files") or {}).get("declared", "declared.json")))
        gate_args = (a.gate_args + (" --slice" if a.slice else "")
                     + (f" --declared {decl}" if decl and Path(decl).is_file() else "")).strip()
        cmd += ["--no-gate"] if a.no_gate else (["--gate-args=" + gate_args] if gate_args else [])
        r_ = subprocess.run(cmd, capture_output=True, text=True)
        tail = (r_.stdout + r_.stderr).strip().splitlines()
        info["export_rc"] = r_.returncode
        info["gate"] = "not run (--no-gate)" if a.no_gate else ("PASS" if r_.returncode == 0 else "FAIL")
        info["gate_tail"] = tail[-6:]
        if r_.returncode != 0:
            rc_all = max(rc_all, 1)
        lines = [f"{prefix} / {nm}: Snapmaker U1, {info['print']}. {info['why']}.",
                 f"Size {info['size_mm'][0]} x {info['size_mm'][1]} x {info['size_mm'][2]} mm; height on the plate at this "
                 f"tilt {good['height_mm']} mm."]
        lines += [f"  {h['tool']} {h['hex']}: " + " -> ".join(h["spools"]) for h in info["heads"]]
        lines += [f"  PAUSE at {p['pause_at_mm']} mm (layer {p['layer']} at {layer} mm; any height from {p['window_mm'][0]} "
                  f"to {p['window_mm'][1]} mm): {p['tool']} {p['from']} -> {p['to']}" for p in info["pauses"]] or \
                 ["  No pauses."]
        lines.append("Hand-painting: 0 mm2." + (f" Printed in another colour by merge: {info['merged']}." if merge else ""))
        lines.append(f"Checks run: export_paint swap check; print_gate {info['gate']}"
                     + (" with --slice (OrcaSlicer CLI)." if a.slice and not a.no_gate else "; NOT sliced."))
        (out / f"{prefix}-{nm}.print-notes.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        (out / f"{prefix}-{nm}.plan.json").write_text(json.dumps(info, indent=1))
        print("\n".join(lines))
        if r_.returncode != 0:
            print("  EXPORT/GATE FAILED:\n    " + "\n    ".join(tail[-6:]))
        summary.append((nm, f"{info['print']}, {len(pauses)} pause(s), gate {info['gate']}"))
    print("\n" + "\n".join(f"{n:12s} {s}" for n, s in summary))
    return rc_all


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("soles")
    p.add_argument("job"); p.add_argument("mesh"); p.add_argument("out")
    p.add_argument("--cut", type=float); p.add_argument("--max-cut", type=float); p.set_defaults(fn=cmd_soles)
    p = sub.add_parser("split")
    p.add_argument("job"); p.add_argument("mesh"); p.add_argument("out_dir")
    p.add_argument("--person", required=True); p.add_argument("--names")
    p.add_argument("--own-colours", action="store_true"); p.add_argument("--palette-names")
    p.add_argument("--drop-duplicate-slivers", action="store_true")
    p.add_argument("--soles", action="store_true", help="plane-cut the soles of the whole model first")
    p.add_argument("--no-sole-check", action="store_true"); p.set_defaults(fn=cmd_split)
    p = sub.add_parser("base")
    p.add_argument("job"); p.add_argument("out_dir"); p.add_argument("--figure", nargs="+", required=True)
    p.add_argument("--text", nargs="*"); p.add_argument("--flat-top", action="store_true")
    p.add_argument("--low", type=float, help="size the base to the lowest MM of the figure only (raised leg or arm outside the feet)")
    p.add_argument("--render", action="store_true"); p.add_argument("--name"); p.set_defaults(fn=cmd_base)
    p = sub.add_parser("export")
    p.add_argument("job"); p.add_argument("out_dir"); p.add_argument("parts", nargs="+")
    p.add_argument("--names"); p.add_argument("--tilt", type=float); p.add_argument("--upright", action="store_true")
    p.add_argument("--merge", action="append"); p.add_argument("--prefix")
    p.add_argument("--no-gate", action="store_true"); p.add_argument("--slice", action="store_true")
    p.add_argument("--gate-args", default=""); p.add_argument("--declared"); p.set_defaults(fn=cmd_export)
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):
        if hasattr(_s, "reconfigure"):
            _s.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
