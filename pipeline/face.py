"""Face primitives per style, from data only: measure.json (intake) + JOB.yaml + pipeline/rules.py -> contacts.json.

No millimetre is typed: every size is the measured opening times a ratio from docs/RULES.md 4.9 / 4.10, and every
shape is placed in the head's FACE frame, so a turned head gets the same eye as a frontal one.

Per head (all "post" stage, i.e. AFTER the crease cut; scripts/contacts.py applies them on the front shell):
  eye white     the traced sculpted opening as a smooth almond (top and bottom quartics pinned at the corners); never
                an ellipse, never the texture.  semi_real with eyes that differ by more than 10 %: ONE almond (the
                smaller eye's), mirrored (RULES 4.10)
  iris          black circle, r = ratio x opening (pixar 0.52, semi_real 0.80), the SAME r in both eyes, at the same
                place in each opening, clipped by the lids
  catchlight    pixar only: white dot, 0.3 r, upper right of the iris in both eyes
  lash          black band on the upper lid, rule width (pixar 0.45, semi_real 0.22 mm), no lower line
  brows         "refit" (grow + refit) of the rough brow piece into one tapered band
  teeth         when JOB.yaml says mouth.teeth: one crescent filling the traced mouth opening up to the lip crease,
                pinned at its corners; lips stay skin
  moustache     "refit" of the rough piece when the person has one
  dots          flat dots (bindi, tilak) from JOB.yaml details: {kind: dot, colour, r_mm, uv: [u, v] in eye-distances}
Brows and moustache need the rough colour to exist (art transfer / texture labels); they are skipped with a note
when the model has none there.
"""
from __future__ import annotations

import numpy as np

from . import rules as R


def _curve(pts, pin_l, pin_r, n=28):
    """Quartic through outline points, pinned at both corners -> sampled (u, v)."""
    P = np.asarray(pts, float)
    x = np.r_[pin_l[0], P[:, 0], pin_r[0]]
    y = np.r_[pin_l[1], P[:, 1], pin_r[1]]
    w = np.r_[50.0, np.ones(len(P)), 50.0]
    co = np.polyfit(x, y, min(4, len(P) - 1), w=w)
    u = np.linspace(pin_l[0], pin_r[0], n)
    return np.stack([u, np.polyval(co, u)], 1)


def almond(eye):
    """Traced opening -> (top curve, bottom curve), both left to right, sharing their end points."""
    O = np.asarray(eye["outline_uv"], float)
    h = len(O) // 2
    top, bot = O[:h], O[h:][::-1]
    l = np.array([min(top[0, 0], bot[0, 0]), (top[0, 1] + bot[0, 1]) / 2])
    r = np.array([max(top[-1, 0], bot[-1, 0]), (top[-1, 1] + bot[-1, 1]) / 2])
    return _curve(top, l, r), _curve(bot, l, r)


def _poly(top, bot):
    return np.r_[top, bot[::-1][1:-1]].round(4).tolist()


def _zone(org, eu, ev, en, cu, cv, hu, hv, depth):
    c = np.asarray(org) + cu * np.asarray(eu) + cv * np.asarray(ev)
    pts = [c + a * hu * np.asarray(eu) + b * hv * np.asarray(ev) + k * depth * np.asarray(en)
           for a in (-1, 1) for b in (-1, 1) for k in (-1, 1)]
    lo, hi = np.min(pts, 0), np.max(pts, 0)
    return [round(float(x), 2) for x in (lo[0], hi[0], lo[1], hi[1], lo[2], hi[2])]


def design_head(pid, hd, person, style, nozzle=R.NOZZLE_MM):
    """-> (contacts, notes, sizes) for one measured head."""
    notes, out, first = [], [], []                            # `first`: refits of rough pieces, BEFORE the eyes are
    obj = (person or {}).get("objects") or {}
    col = lambda k, d: (obj.get(k) if isinstance(obj.get(k), str) else (obj.get(k) or {}).get("colour")) or d  # noqa: E731
    skin, white, black = col("skin", "skin"), "white", "black"
    if style not in R.EYES:
        return [], [f"{pid}: style '{style}' has no eye rule; nothing designed (statue: flat art regions)"], {}
    if "eye_l" not in hd or "outline_uv" not in hd.get("eye_l", {}) or "outline_uv" not in hd.get("eye_r", {}):
        return [], [f"{pid}: eyes not traced; run intake with overrides.eyes first"], {}
    org, eu, ev, en, d = hd["origin"], hd["right"], hd["up"], hd["normal"], hd["interocular_mm"]
    frame = {"at": org, "normal": en, "right": eu}
    rule = R.EYES[style]
    eyes = {k: hd[k] for k in ("eye_l", "eye_r")}
    alm = {k: almond(e) for k, e in eyes.items()}

    def height(k):
        t, b = alm[k]
        return float((t[:, 1] - b[:, 1]).max())

    hts = {k: height(k) for k in eyes}
    small = min(hts, key=hts.get)
    asym = abs(hts["eye_l"] - hts["eye_r"]) / max(hts.values())
    wid = {k: float(alm[k][0][-1, 0] - alm[k][0][0, 0]) for k in eyes}
    asym_w = abs(wid["eye_l"] - wid["eye_r"]) / max(wid.values())
    if rule.get("equal_openings") and max(asym, asym_w) > 0.10:
        other = "eye_r" if small == "eye_l" else "eye_l"       # ONE almond, mirrored onto the other eye
        t, b = alm[small]
        c_s = (t[0, 0] + t[-1, 0]) / 2
        to, bo = alm[other]
        c_o = (to[0, 0] + to[-1, 0]) / 2
        dv = float(np.mean([to[0, 1], to[-1, 1]]) - np.mean([t[0, 1], t[-1, 1]]))
        mir = lambda q: np.stack([c_o - (q[::-1, 0] - c_s), q[::-1, 1] + dv], 1)  # noqa: E731
        alm[other] = (mir(t), mir(b))
        notes.append(f"{pid}: openings differ ({hts['eye_l']:.2f} vs {hts['eye_r']:.2f} mm high, {wid['eye_l']:.2f} vs "
                     f"{wid['eye_r']:.2f} wide): the smaller eye's almond is mirrored onto the other (RULES 4.10)")
        hts[other] = hts[small]
    opening = min(hts.values())                               # one radius for both eyes, from the smaller opening
    size, warn = R.eye_design(style, opening, nozzle)
    notes += [f"{pid}: {w}" for w in warn]
    r = size["iris_radius_mm"]
    for k in ("eye_l", "eye_r"):
        if eyes[k].get("status") != "ok":
            notes.append(f"{pid}.{k}: the trace is marked '{eyes[k].get('status')}': look at the measure sheet")
        t, b = alm[k]
        cu = float((t[0, 0] + t[-1, 0]) / 2)
        i = int(np.argmin(np.abs(t[:, 0] - cu)))
        cv = float((t[i, 1] + b[i, 1]) / 2)
        poly = _poly(t, b)
        zone = _zone(org, eu, ev, en, cu, cv, 0.42 * d, 0.34 * d, 0.45 * d)
        base = {"method": "primitive", "zone": zone, **frame, "shell_mm": 1.0}
        out.append({"id": f"{pid}.{k}.white", **base, "shape": {"kind": "polygon", "points": poly}, "colour": white,
                    "outside": skin, "reach_mm": round(min(0.6, 0.04 * d), 2), "only": [skin, white, black]})
        out.append({"id": f"{pid}.{k}.iris", **base, "colour": black,
                    "shape": {"kind": "ellipse", "ru": r, "rv": r, "cu": cu, "cv": cv,
                              "clip": {"kind": "polygon", "points": poly}}})
        if size.get("catchlight_radius_mm"):
            rc = size["catchlight_radius_mm"]
            out.append({"id": f"{pid}.{k}.catchlight", **base, "colour": white,
                        "shape": {"kind": "ellipse", "ru": rc, "rv": rc, "cu": round(cu + 0.42 * r, 4),
                                  "cv": round(cv + 0.42 * r, 4), "clip": {"kind": "polygon", "points": poly}}})
        lw = size["lash_mm"]
        lash = np.r_[t, (t + [0, lw])[::-1]].round(4).tolist()
        out.append({"id": f"{pid}.{k}.lash", **base, "colour": black, "shape": {"kind": "polygon", "points": lash}})
        bk = "brow_l" if k == "eye_l" else "brow_r"
        if obj.get("brows", True):
            band = (hd.get(bk) or {}).get("band")
            if band:
                a_, c_ = np.asarray(band["axis"]), np.asarray(band["centre"])
                um = (band["u0"] + band["u1"]) / 2
                bu, bv = c_ + um * a_ + np.polyval(band["cc"], um) * np.array([-a_[1], a_[0]])
            else:
                bu, bv = cu, float(t[:, 1].max() + 0.18 * d)
                notes.append(f"{pid}.{bk}: not traced on the sculpt; `at` is a guess above the eye")
            at = (np.asarray(org) + bu * np.asarray(eu) + bv * np.asarray(ev)).round(3).tolist()
            hv_b = float(max(0.6, min(0.30 * d, bv - (t[:, 1].max() + lw + 0.3))))   # never reach down to the lash
            first.append({"id": f"{pid}.{bk}", "method": "refit", "kind": "brow", **frame, "at": at,
                        "zone": _zone(org, eu, ev, en, bu, bv, 0.55 * d, hv_b, 0.5 * d),
                        "colour": col("brows", black), "outside": skin, "snap_mm": 2.5, "join_mm": round(0.3 * d, 2),
                        "grow": {"dist_mm": 0.35, "crease_deg": 12, "over": [skin]}, "reach_mm": 1.0,
                        "frame_origin": org})
    mo = hd.get("mouth") or {}
    want_teeth = (obj.get("mouth") or {}).get("teeth")
    if want_teeth and "opening_top_uv" in mo:
        top, bot = np.asarray(mo["opening_top_uv"], float), np.asarray(mo["opening_bottom_uv"], float)
        l = np.array([top[0, 0], (top[0, 1] + bot[0, 1]) / 2])
        rgt = np.array([top[-1, 0], (top[-1, 1] + bot[-1, 1]) / 2])
        tc, bc = _curve(top, l, rgt, 40), _curve(bot, l, rgt, 40)
        cu, cv = float((l[0] + rgt[0]) / 2), float((tc[20, 1] + bc[20, 1]) / 2)
        hair = {col(x, None) for x in ("moustache", "beard")} - {None}
        c = {"id": f"{pid}.teeth", "method": "primitive", **frame, "colour": white,
             "zone": _zone(org, eu, ev, en, cu, cv, (rgt[0] - l[0]) / 2 + 0.15 * d, 0.3 * d, 0.5 * d),
             "shape": {"kind": "polygon", "points": _poly(tc, bc)}, "shell_mm": 1.0}
        if black not in hair:                                  # never black (or pink, grey) left inside a mouth
            c.update(outside=skin, reach_mm=0.4, only=sorted({skin, white, black} - hair))
        else:
            notes.append(f"{pid}.teeth: moustache / beard is black, so the ring around the teeth is not cleared "
                         f"automatically; check for black inside the mouth (RULES 4.3)")
        out.append(c)
        if float((tc[:, 1] - bc[:, 1]).max()) < R.MIN_LINE_MM:
            notes.append(f"{pid}.teeth: the opening is under one nozzle line high; teeth may not print")
    elif want_teeth:
        notes.append(f"{pid}: JOB.yaml asks for teeth but no mouth opening was traced (closed mouth on the sculpt?)")
    elif mo.get("teeth_seen") and want_teeth is None:
        notes.append(f"{pid}: the texture shows teeth; set mouth.teeth true / false in JOB.yaml")
    if obj.get("moustache"):
        mv = -0.5 * (abs(mo["left_uv"][1]) + abs(mo["right_uv"][1])) * 0.8 if "left_uv" in mo else -0.8 * d
        at = (np.asarray(org) + mv * np.asarray(ev)).round(3).tolist()
        first.append({"id": f"{pid}.moustache", "method": "refit", "kind": "stroke", **frame, "at": at,
                    "zone": _zone(org, eu, ev, en, 0.0, mv, 0.8 * d, 0.3 * d, 0.6 * d), "colour": col("moustache", black),
                    "outside": skin, "snap_mm": 3.0, "join_mm": round(0.6 * d, 2), "reach_mm": 1.0, "max_half": 3.0})
    for det in obj.get("details") or []:
        if isinstance(det, dict) and det.get("kind") == "dot":
            u, v = (float(x) * d for x in det.get("uv", [0.0, 0.55]))
            rr = float(det.get("r_mm", max(0.5, 0.04 * d)))
            out.append({"id": f"{pid}.{det.get('name', 'dot')}", "method": "primitive", **frame, "colour": det["colour"],
                        "zone": _zone(org, eu, ev, en, u, v, rr + 1, rr + 1, 0.5 * d),
                        "shape": {"kind": "ellipse", "ru": rr, "rv": rr, "cu": round(u, 3), "cv": round(v, 3)}})
            if 2 * rr < 2 * nozzle:
                notes.append(f"{pid}.{det.get('name', 'dot')}: {2 * rr:.2f} mm across is under two nozzle lines")
    out = first + out
    for c in out:                                             # refits take `at` as a model point; keep it that way
        c.pop("frame_origin", None)
        if c["method"] == "refit":
            c.pop("shell_mm", None)
    return out, notes, {**size, "opening_used_mm": round(opening, 3)}


def design(measure, job):
    """-> ({"palette": names, "contacts": [...]}, notes, sizes per person)."""
    from . import job as JB
    people = {p.get("id"): p for p in (job.get("people") or [])}
    contacts, notes, sizes = [], [], {}
    nozzle = float((job.get("printer") or {}).get("nozzle", R.NOZZLE_MM))
    for pid, hd in (measure.get("heads") or {}).items():
        c, n, s = design_head(pid, hd, people.get(pid), job.get("style"), nozzle)
        contacts += c
        notes += n
        sizes[pid] = s
        if pid not in people:
            notes.append(f"{pid}: not listed under people in JOB.yaml; default colours used")
    return {"palette": JB.palette_hexes(job), "contacts": contacts}, notes, sizes
