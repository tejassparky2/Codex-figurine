"""Parametric display base + plaque (promoted from projects/<job>/base/build_base.py, measure.py, render_base.py).

A low wedge with rounded corners: a flat top for the figure and a sloped front carrying a plaque.  The plaque
prints flat and separately (crisp raised letters) and is glued into a chamfered pocket on the slope.
  top      a locating pocket shaped like the figure's flat bottom (+ clearance), or a plain flat top
           (`flat_top`, owner 2026-11-30: feet glue on a plain top after the sole cut)
  text     any UTF-8 lines.  Latin goes through matplotlib TextPath with a font FILE; scripts that need shaping
           (Devanagari, Kannada, Telugu, Tamil, Bengali, Arabic ...) go through OpenSCAD's text() (HarfBuzz) with a
           font NAME, default "Nirmala UI:style=Bold"
  heart    off unless asked for (owner rule: text only by default)
  file     one paint_color 3MF for the U1: base and plaque side by side, T1 black, T2 white (letters), T3 red (heart)
Built with manifold3d.  Every number is a parameter (JOB.yaml `base:`); nothing here is a model coordinate.
"""
from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

from . import rules as R

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(_ROOT / "scripts"))
import meshops  # noqa: E402

FONT = _ROOT / "scripts" / "assets" / "fonts" / "Poppins-SemiBold.ttf"
FONT_SUP = _ROOT / "scripts" / "assets" / "fonts" / "Poppins-Bold.ttf"
OPENSCAD = [r"C:\Program Files\OpenSCAD\openscad.exe", r"C:\Program Files\OpenSCAD (Nightly)\openscad.exe",
            r"C:\Program Files (x86)\OpenSCAD\openscad.exe", "/usr/bin/openscad", "/usr/local/bin/openscad"]

DEFAULTS = dict(
    text=[], heart=False, flat_top=False, width_mm=None, height_mm=15.0, front_extra_mm=0.0, setback_mm=10.0, corner_r_mm=6.0,
    top_margin_mm=4.0, pocket_depth_mm=1.0, pocket_clear_mm=0.4, raise_mm=0.85, plaque_t_mm=1.5,
    ink_height_mm=7.5, font=None, shaped_font="Nirmala UI:style=Bold", ordinal_superscript=True,
    colours=["Black", "Pure White", "Red"], width_step_mm=1.0, bed=[270.0, 270.0])
# pocket on the slope: side inset, top/bottom inset, depth, entry chamfer, corner radius; plaque clearance
REC_SIDE, REC_TB, REC_DEPTH, REC_CHAMFER, REC_R, PLAQUE_CLEAR = 3.0, 0.9, 1.7, 0.8, 2.6, 0.35
LINE_GAP, LINE_MARGIN, TEXT_SIDE = 1.4, 1.6, 4.0
MIN_STROKE_MM = 0.45        # a letter stroke under about one nozzle line does not print


class BaseError(RuntimeError):
    pass


# ---------------------------------------------------------------- figure footprint

def _round_q(n):
    """manifold3d >= 4.0: offset(..., quality=CircularQuality); 3.x: circular_segments=n."""
    import manifold3d as m3
    if hasattr(m3, "CircularQuality"):
        return {"quality": m3.CircularQuality.for_divisions(n, 360.0)}
    return {"circular_segments": n}

def measure_fit(V, F, ppm=4.0, low_mm=None):
    """Bounds, the flat-bottom contact patch and the top-down silhouette of a standing figure (x right, y back).
    low_mm: silhouette of the lowest low_mm only, for a raised leg or arm far outside the feet (kick girl 2026-12-17:
    the whole figure gave a 198 mm base, hand + foot give 148).  Check the centre of mass then."""
    import cv2
    V = np.asarray(V, float)
    F = np.asarray(F, np.int64)
    z0 = V[:, 2].min()
    lo = V[:, :2].min(0) - 2
    W, H = np.ceil((V[:, :2].max(0) + 2 - lo) * ppm).astype(int)
    tz = V[:, 2][F].max(1)

    def raster(mask):
        im = np.zeros((H, W), np.uint8)
        P = ((V[F[mask]][:, :, :2] - lo) * ppm).round().astype(np.int32)
        for i in range(0, len(P), 20000):
            cv2.fillPoly(im, list(P[i:i + 20000]), 255)
        return im

    def polys(im, eps):
        cs, _ = cv2.findContours(im, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cs = [c for c in cs if cv2.contourArea(c) > 4 * ppm * ppm]
        return ([(cv2.approxPolyDP(c, eps * ppm, True)[:, 0] / ppm + lo).round(2).tolist() for c in cs],
                sum(cv2.contourArea(c) for c in cs) / ppm / ppm)

    out = {"z0": float(z0), "bounds_min": V.min(0).tolist(), "bounds_max": V.max(0).tolist()}
    for name, dz in (("contact", 0.6), ("feet1p5", 1.5), ("feet4", 4.0)):
        im = cv2.morphologyEx(raster(tz <= z0 + dz), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
        out[name], out[name + "_mm2"] = polys(im, 0.4)
        out[name + "_mm2"] = round(float(out[name + "_mm2"]), 1)
    out["silhouette"], _ = polys(raster(np.ones(len(F), bool) if low_mm is None else tz <= z0 + low_mm), 0.5)
    return out


# ---------------------------------------------------------------- text outlines
def needs_shaping(s):
    """True for scripts a plain glyph-by-glyph layout gets wrong (Indic conjuncts and matras, Arabic joining)."""
    return any(0x0590 <= ord(c) <= 0x1CFF or 0xA800 <= ord(c) <= 0xABFF or 0xFB1D <= ord(c) <= 0xFEFF for c in s)


def _openscad():
    for p in OPENSCAD:
        if Path(p).is_file():
            return p
    return None


def _shaped_polygons(line, font_name):
    exe = _openscad()
    if not exe:
        raise BaseError(f"text {line!r} needs script shaping, and OpenSCAD is not installed")
    with tempfile.TemporaryDirectory() as td:
        scad, svg = Path(td) / "t.scad", Path(td) / "t.svg"
        esc = line.replace("\\", "\\\\").replace('"', '\\"')
        scad.write_text(f'text("{esc}", font="{font_name}", size=10, halign="left", valign="baseline");\n',
                        encoding="utf-8")
        r = subprocess.run([exe, "-o", str(svg), str(scad)], capture_output=True, text=True)
        if not svg.is_file():
            raise BaseError(f"OpenSCAD could not render {line!r}: {r.stderr[-300:]}")
        s = svg.read_text(encoding="utf-8")
    polys = []
    for d in re.findall(r'\bd="([^"]+)"', s):
        for sub in re.split(r"[zZ]", d):
            nums = np.array(re.findall(r"-?\d+\.?\d*(?:e-?\d+)?", sub), float)
            if len(nums) >= 6:
                p = nums.reshape(-1, 2)
                polys.append(np.c_[p[:, 0], -p[:, 1]] / 10.0)       # SVG y runs down; size 10 -> em 1
    if not polys:
        raise BaseError(f"OpenSCAD drew nothing for {line!r} with font {font_name!r} (font missing a glyph?)")
    return polys


def line_polygons(line, font=None, shaped_font="Nirmala UI:style=Bold", ordinal_superscript=True):
    """Outline polygons (even-odd) of one line at em size 1.  Returns (polygons, how)."""
    if needs_shaping(line):
        return _shaped_polygons(line, shaped_font), "openscad"
    from matplotlib.font_manager import FontProperties
    from matplotlib.path import Path as MPath
    from matplotlib.textpath import TextPath
    from matplotlib.transforms import Affine2D
    font = Path(font or FONT)
    if not font.is_file():
        raise BaseError(f"font file not found: {font}")
    fp = FontProperties(fname=str(font))
    cmap = None
    try:
        from fontTools.ttLib import TTFont
        cmap = TTFont(str(font), lazy=True).getBestCmap()
    except Exception:                                   # noqa: BLE001  (coverage check is best effort)
        pass
    if cmap is not None:
        miss = [c for c in line if not c.isspace() and ord(c) not in cmap]
        if miss:
            raise BaseError(f"font {font.name} has no glyph for {''.join(sorted(set(miss)))!r} in {line!r}")
    tp = lambda t: TextPath((0, 0), t, size=1.0, prop=fp)   # noqa: E731
    m = re.match(r"^(.*?\d+)(st|nd|rd|th)(.*)$", line) if ordinal_superscript else None
    if not m:
        path = tp(line)
    else:                                               # owner 2026-11-27: 'th' after a number small and raised
        a, rest = tp(m.group(1)), m.group(3).lstrip()
        sup = Path(FONT_SUP) if FONT_SUP.is_file() else font
        b = TextPath((0, 0), m.group(2), size=1.0, prop=FontProperties(fname=str(sup)))
        k, top = 0.64, tp("10").get_extents().y1
        xb = a.get_extents().x1 + 0.04
        bt = b.transformed(Affine2D().scale(k).translate(xb - b.get_extents().x0 * k, top - b.get_extents().y1 * k))
        parts = [a, bt]
        if rest:
            c = tp(rest)
            xc = bt.get_extents().x1 + (0.28 if m.group(3).startswith(" ") else 0.04)
            parts.append(c.transformed(Affine2D().translate(xc - c.get_extents().x0, 0)))
        path = MPath.make_compound_path(*[MPath(np.array(q.vertices), np.array(q.codes)) for q in parts])
    return [np.asarray(q, float) for q in path.to_polygons(closed_only=True)], "textpath"


def min_stroke_mm(cs, step=0.05, limit=1.5, loss=0.05):
    """Thinnest stroke of a 2-D shape, by morphological opening: the smallest width 2d at which eroding by d and
    growing back loses more than `loss` of the area (strokes thinner than 2d vanish)."""
    import manifold3d as m3
    a0 = cs.area()
    if a0 <= 0:
        return 0.0
    d = step
    while d < limit:
        op = cs.offset(-d, m3.JoinType.Round, **_round_q(16)).offset(d, m3.JoinType.Round, **_round_q(16))
        if op.area() < (1 - loss) * a0:
            return round(2 * d, 2)
        d += step
    return round(2 * limit, 2)


# ---------------------------------------------------------------- the build
def _mesh(man, label=None, ids=None):
    g = man.to_mesh()
    V = np.asarray(g.vert_properties)[:, :3].astype(float)
    F = np.asarray(g.tri_verts).reshape(-1, 3).astype(np.int64)
    lab = np.zeros(len(F), int)
    if ids:
        ri, ro = np.asarray(g.run_index), np.asarray(g.run_original_id)
        for i, oid in enumerate(ro):
            lab[ri[i] // 3:ri[i + 1] // 3] = ids[int(oid)]
    elif label:
        lab[:] = label
    return V, F, lab


def _labelled(parts):
    import manifold3d as m3
    ids, ms = {}, []
    for lab, m in parts:
        m = m.as_original()
        ids[m.original_id()] = lab
        ms.append(m)
    u = m3.Manifold.batch_boolean(ms, m3.OpType.Add) if len(ms) > 1 else ms[0]
    return _mesh(u, ids=ids)


def build(fit, spec=None, log=print):
    """fit: measure_fit() of the figure (or of all parts standing together).  spec: JOB.yaml `base:` block.
    Returns dict(base=(V, F, labels), plaque=(V, F, labels), assembled=..., info=...)."""
    import manifold3d as m3
    p = dict(DEFAULTS)
    unknown = sorted(set(spec or {}) - set(DEFAULTS))
    if unknown:
        raise BaseError(f"unknown base setting(s): {', '.join(unknown)}; known: {', '.join(sorted(DEFAULTS))}")
    p.update({k: v for k, v in (spec or {}).items() if v is not None})
    lines = [str(s) for s in ([p["text"]] if isinstance(p["text"], str) else p["text"]) if str(s).strip()]
    # emojis in the website text are DRAWN as clean shapes after the text, never taken from an emoji font (owner 2026-12-17:
    # a font emoji at 7 mm "looks weird"): crown -> gold crown, heart -> red heart (2026-12-18, "Queen with Her <crown>")
    # an icon BETWEEN two words stays between them ("A <heart> B", order 53, 2026-12-22); one at the end or on several lines goes after the text
    mid = None
    for ch, icon in (("\U0001F451", "crown"), ("\u2764\ufe0f", "heart"), ("\u2764", "heart"), ("\u2665", "heart")):
        if any(ch in L for L in lines):
            if len(lines) == 1 and lines[0].count(ch) == 1 and all(q.strip() for q in lines[0].split(ch)):
                mid = [q.strip() for q in lines[0].split(ch)]
            lines = [L.replace(ch, "").strip() for L in lines]; lines = [L for L in lines if L]
            p["heart"] = icon if p["heart"] in (False, None, True, icon) else p["heart"]
            if icon == "crown" and p["colours"] == DEFAULTS["colours"]:
                p["colours"] = ["Black", "Pure White", "Silk Gold"]
    # no text = a PLAIN base (owner 2026-12-04, couple: "no note just plain base"): wedge + locating pocket, no plaque
    # recess, no plaque, one black object
    # heart without text (family of 4, 2026-12-17: the customer's art has one red heart on the plaque) = plaque + centred heart
    plain = not lines and not p["heart"]
    Hh, SB, CR = float(p["height_mm"]), float(p["setback_mm"]), float(p["corner_r_mm"])
    flat_top = bool(p["flat_top"])
    SL = float(np.hypot(SB, Hh))

    def rrect(w, h, r):
        r = max(min(r, w / 2 - 0.01, h / 2 - 0.01), 0.05)
        return m3.CrossSection.square([w - 2 * r, h - 2 * r], True).offset(r, m3.JoinType.Round, **_round_q(64))

    def slab(cs, z0, z1):
        return cs.extrude(z1 - z0).translate([0, 0, z0])

    # ---- text at em size 1, one common ink band for all lines
    outl = [line_polygons(L, p["font"], p["shaped_font"], p["ordinal_superscript"]) for L in lines]
    if mid:                                             # left and right word as one line, the icon's room opened between them at drawing time
        (ql, how), (qr, _) = (line_polygons(q, p["font"], p["shaped_font"], p["ordinal_superscript"]) for q in mid)
        xl, x0r = max(q[:, 0].max() for q in ql), min(q[:, 0].min() for q in qr); mid_w = xl - min(q[:, 0].min() for q in ql)
        mid_n = len(ql); outl = [(list(ql) + [q + [xl - x0r, 0.0] for q in qr], how)]
    ext = [(np.vstack(q).min(0), np.vstack(q).max(0)) for q, _ in outl]
    y0 = min(e[0][1] for e in ext) if ext else 0.0
    allh = (max(e[1][1] for e in ext) - y0) if ext else 1.0
    wmax = max(e[1][0] - e[0][0] for e in ext) if ext else 0.0
    ph_ = SL - 2 * REC_TB - 2 * REC_CHAMFER - 2 * PLAQUE_CLEAR                     # plaque height on the slope
    k0 = (ph_ - 2 * LINE_MARGIN - (len(lines) - 1) * LINE_GAP) / max(len(lines), 1) / allh
    k0 = min(k0, float(p["ink_height_mm"]) / allh)
    heart_w, heart_h, heart_gap = 9.0, 7.6, (3.2 if lines else 0.0)
    extra = (heart_gap * (2 if mid else 1) + heart_w) if p["heart"] and not plain else 0.0
    sil = np.concatenate([np.array(q) for q in fit["silhouette"]])
    smin, smax = sil.min(0), sil.max(0)
    need_text = 0.0 if plain else wmax * k0 + extra + 2 * TEXT_SIDE + 2 * (CR + REC_SIDE + REC_CHAMFER + PLAQUE_CLEAR)
    # smallest base that keeps a ~2.8 mm rim round the pocket (owner 2026-12-11: "Always go smaller shorter and as
    # minimus bases can go it will be easy to pack and ship"); was +12 mm, 22 mm tall, 9 mm top margin
    need_fig = (smax[0] - smin[0]) + 2 * float(p["pocket_clear_mm"]) + 5.6
    step = float(p["width_step_mm"])
    BW = float(p["width_mm"]) if p["width_mm"] else float(np.ceil(max(need_text, need_fig) / step) * step)
    if smax[0] - smin[0] + 6 > BW:
        raise BaseError(f"figure outline {smax[0] - smin[0]:.1f} mm is wider than the base {BW:.0f} mm")
    fe = float(p.get("front_extra_mm") or 0.0)          # more base in front of the feet: a car whose nose reaches past its wheels (order with the SUV, 2026-12-29)
    top_depth = (smax[1] - smin[1]) + 2 * float(p["top_margin_mm"]) + fe
    BD = top_depth + SB
    bed = p["bed"]
    y_top_front, y_back = -BD / 2 + SB, BD / 2
    fig_dx = -(smin[0] + smax[0]) / 2
    fig_dy = (y_top_front + y_back + fe) / 2 - (smin[1] + smax[1]) / 2

    base = m3.Manifold.batch_hull([slab(rrect(BW, BD, CR), 0, 0.01),
                                   slab(rrect(BW, top_depth, CR).translate([0, SB / 2]), Hh - 0.01, Hh)])
    u = np.array([0, SB, Hh]) / SL
    n = np.array([0, -Hh, SB]) / SL
    c0 = np.array([0, -BD / 2 + SB / 2, Hh / 2])

    def face_mat(out=0.0):
        o = c0 + out * n
        return [[1, 0, 0, o[0]], [0, u[1], n[1], o[1]], [0, u[2], n[2], o[2]]]

    flat_w = BW - 2 * CR
    rec_w, rec_h = flat_w - 2 * REC_SIDE, SL - 2 * REC_TB
    in_w, in_h, in_r = rec_w - 2 * REC_CHAMFER, rec_h - 2 * REC_CHAMFER, REC_R - REC_CHAMFER
    if not plain and (in_w < 20 or in_h < 6):
        raise BaseError(f"plaque pocket {in_w:.1f} x {in_h:.1f} mm is too small; raise width_mm / height_mm")
    cut = m3.Manifold.batch_hull([slab(rrect(rec_w, rec_h, REC_R), 0, 0.1),
                                  slab(rrect(in_w, in_h, in_r), -REC_CHAMFER - 0.02, -REC_CHAMFER)])
    cut = cut + slab(rrect(in_w, in_h, in_r), -REC_DEPTH, -REC_CHAMFER + 0.01)
    if not plain:
        base = base - cut.transform(face_mat())
    pocket_depth = 0.0 if flat_top else float(p["pocket_depth_mm"])
    if not flat_top:
        feet = [np.array(q, float) for q in fit["feet1p5"]]
        if not feet:
            raise BaseError("no flat bottom found for the locating pocket; use flat_top: true")
        contact = m3.CrossSection(feet, m3.FillRule.NonZero).offset(float(p["pocket_clear_mm"]), m3.JoinType.Round)
        contact = contact.translate([fig_dx, fig_dy])
        cb = np.array(contact.bounds()).reshape(2, 2)
        if not (cb[0, 1] >= y_top_front + 1.5 and cb[1, 1] <= y_back - 1.5 and np.abs(cb[:, 0]).max() <= BW / 2 - 1.5):
            raise BaseError("the locating pocket runs off the top; raise top_margin_mm or width_mm")
        base = base - slab(contact, Hh - pocket_depth, Hh + 1)

    if plain:
        Vb, Fb, Lb = _mesh(base)
        checks = {"base": {"faces": int(len(Fb)), "open_edges": meshops.open_edge_count(Fb, len(Vb)),
                           "bodies": meshops.body_count(Fb, len(Vb)), "size_mm": np.round(np.ptp(Vb, 0), 2).tolist()}}
        bed = p["bed"]
        if BD > bed[1] - 4 or BW > bed[0] - 4:
            raise BaseError(f"base {BW:.0f} x {BD:.1f} mm does not fit the {bed[0]:.0f} x {bed[1]:.0f} mm bed")
        info = {"lines": [], "plain": True, "text_engine": [], "flat_top": flat_top, "heart": False,
                "base_mm": [round(BW, 1), round(BD, 1), round(Hh, 1)], "top_depth_mm": round(top_depth, 1),
                "slope_deg": round(float(np.degrees(np.arctan2(Hh, SB))), 1), "plaque_mm": None, "text_mm": None,
                "ink_height_mm": None, "min_stroke_mm": None, "pocket_depth_mm": pocket_depth,
                "figure_offset_mm": [round(fig_dx, 2), round(fig_dy, 2), round(Hh - pocket_depth, 2)],
                "colours": [R.SHELF.get(p["colours"][0], p["colours"][0])], "checks": checks, "problems": []}
        c = checks["base"]
        if c["open_edges"] or c["bodies"] != 1:
            info["problems"].append(f"base: {c['open_edges']} open edges, {c['bodies']} bodies")
        info["ok"] = not info["problems"]
        log(f"PLAIN base {BW:.0f} x {BD:.1f} x {Hh:.0f} mm, {'flat top' if flat_top else f'pocket {pocket_depth} mm'}; "
            f"no plaque")
        return {"base": (Vb, Fb, Lb), "plaque": None, "plaque_installed": None, "info": info,
                "offsets": [(bed[0] / 2, bed[1] / 2)]}

    # ---- plaque (flat: z = 0 bottom, text on top)
    pw, phh, pr = in_w - 2 * PLAQUE_CLEAR, in_h - 2 * PLAQUE_CLEAR, in_r - PLAQUE_CLEAR
    PT, RAISE = float(p["plaque_t_mm"]), float(p["raise_mm"])
    plate = slab(rrect(pw, phh, pr), 0, PT)
    k = min(k0, (pw - 2 * TEXT_SIDE - extra) / wmax) if lines else 0.0
    lh = allh * k
    total_h = len(lines) * lh + (len(lines) - 1) * LINE_GAP
    row_w = wmax * k + extra
    txt = None
    for i, ((polys, _), (e0, e1)) in enumerate(zip(outl, ext)):
        if mid:
            polys = [q + [extra / k, 0.0] if j >= mid_n else q for j, q in enumerate(polys)]
        cs = m3.CrossSection([np.ascontiguousarray(q) for q in polys], m3.FillRule.EvenOdd)
        w_ = (e1[0] - e0[0]) * k
        cs = cs.translate([-e0[0], -y0]).scale([k, k]).translate([-row_w / 2 + (wmax * k - w_) / 2,
                                                                  total_h / 2 - (i + 1) * lh - i * LINE_GAP])
        txt = cs if txt is None else txt + cs
    icon_x = -row_w / 2 + (mid_w if mid else wmax) * k + heart_gap
    stroke = min_stroke_mm(txt) if lines else None
    parts = [(0, plate)] + ([(1, slab(txt, PT - 0.01, PT + RAISE))] if lines else [])
    if p["heart"] == "crown":           # band + three points with a ball on each, 9 x 7.6 mm like the heart
        body = m3.CrossSection([np.array([[0, 0], [10, 0], [10, 2.4], [10.6, 7.0], [7.4, 4.2], [5, 8.0], [2.6, 4.2], [-0.6, 7.0], [0, 2.4]], float)], m3.FillRule.NonZero)
        for cx_, cy_ in ((-0.6, 7.0), (5, 8.0), (10.6, 7.0)):
            body = body + m3.CrossSection.circle(0.95, 48).translate([cx_, cy_])
        hb = np.array(body.bounds()).reshape(2, 2)
        heart = body.translate(-hb[0]).scale([heart_w / (hb[1, 0] - hb[0, 0]), heart_h / (hb[1, 1] - hb[0, 1])])
        heart = heart.translate([icon_x, -heart_h / 2])
        parts.append((2, slab(heart, PT - 0.01, PT + RAISE)))
    elif p["heart"]:
        t = np.linspace(0, 2 * np.pi, 241)[:-1]
        hx = 16 * np.sin(t) ** 3
        hy = 13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)
        heart = m3.CrossSection([np.c_[hx, hy]], m3.FillRule.NonZero)
        hb = np.array(heart.bounds()).reshape(2, 2)
        heart = heart.translate(-hb[0]).scale([heart_w / (hb[1, 0] - hb[0, 0]), heart_h / (hb[1, 1] - hb[0, 1])])
        heart = heart.translate([icon_x, -heart_h / 2])
        parts.append((2, slab(heart, PT - 0.01, PT + RAISE)))
    Vp, Fp, Lp = _labelled(parts)
    Vb, Fb, Lb = _mesh(base)
    checks = {}
    for nm, (V_, F_) in (("base", (Vb, Fb)), ("plaque", (Vp, Fp))):
        checks[nm] = {"faces": int(len(F_)), "open_edges": meshops.open_edge_count(F_, len(V_)),
                      "bodies": meshops.body_count(F_, len(V_)), "size_mm": np.round(np.ptp(V_, 0), 2).tolist()}
    gap = 8.0
    lay_d = BD + gap + phh
    if lay_d > bed[1] - 4 or BW > bed[0] - 4:
        raise BaseError(f"base {BW:.0f} x {BD:.1f} mm + plaque does not fit the {bed[0]:.0f} x {bed[1]:.0f} mm bed")
    cx, cy = bed[0] / 2, bed[1] / 2
    base_off = (cx, cy + (phh + gap) / 2)
    plaque_off = (cx, cy - BD / 2 - gap / 2)
    M = np.array(face_mat(out=-REC_DEPTH))
    Vi = Vp @ M[:, :3].T + M[:, 3]
    cols = [R.SHELF.get(c, c) for c in p["colours"]][:3 if p["heart"] else 2]
    info = {
        "lines": lines, "text_engine": sorted({h for _, h in outl}), "flat_top": flat_top, "heart": bool(p["heart"]), "icon": (p["heart"] if isinstance(p["heart"], str) else "heart") if p["heart"] else None,
        "base_mm": [round(BW, 1), round(BD, 1), round(Hh, 1)], "top_depth_mm": round(top_depth, 1),
        "slope_deg": round(float(np.degrees(np.arctan2(Hh, SB))), 1),
        "plaque_mm": [round(pw, 1), round(phh, 1), PT], "text_mm": [round(wmax * k, 1), round(total_h, 1)],
        "ink_height_mm": round(lh, 2), "min_stroke_mm": stroke, "pocket_depth_mm": pocket_depth,
        "figure_offset_mm": [round(fig_dx, 2), round(fig_dy, 2), round(Hh - pocket_depth, 2)],
        "colours": cols, "checks": checks, "problems": []}
    for nm, c in checks.items():
        if c["open_edges"] or c["bodies"] != 1:
            info["problems"].append(f"{nm}: {c['open_edges']} open edges, {c['bodies']} bodies")
    if stroke is not None and stroke < MIN_STROKE_MM:
        info["problems"].append(f"thinnest letter stroke {stroke} mm is under {MIN_STROKE_MM} mm: fewer letters per "
                                f"line, a bolder font, or a wider base")
    info["ok"] = not info["problems"]
    log(f"base {BW:.0f} x {BD:.1f} x {Hh:.0f} mm, {'flat top' if flat_top else f'pocket {pocket_depth} mm'}; plaque "
        f"{pw:.1f} x {phh:.1f} mm; text {wmax * k:.1f} x {total_h:.1f} mm, ink {lh:.1f} mm, thinnest stroke {stroke} mm")
    return {"base": (Vb, Fb, Lb), "plaque": (Vp, Fp, Lp), "plaque_installed": Vi, "info": info,
            "offsets": [base_off, plaque_off]}


def notes(info, name="figure"):
    c = info["colours"]
    if info.get("plain"):
        return (f"Snapmaker U1: PLAIN display base for {name} (no text, no plaque).\n"
                f"One object: base {info['base_mm'][0]:.0f} x {info['base_mm'][1]:.1f} x {info['base_mm'][2]:.0f} mm.\n"
                f"T1 Black {c[0]}. No pauses, no supports, upright (0 deg tilt).\n"
                + ("Figure: plain flat top (no socket): glue the flat soles on, centred.\n" if info["flat_top"] else
                   f"Figure: glue the feet into the {info['pocket_depth_mm']} mm pocket on top (it is shaped like the "
                   f"feet: each part drops in at its own place).\n"))
    return (f"Snapmaker U1: display base for {name}, " 
            + (f"text \"{' / '.join(info['lines'])}\".\n" if info["lines"] else "one heart, no text.\n")
            +
            f"Two objects, print together, flat as laid out: base {info['base_mm'][0]:.0f} x {info['base_mm'][1]:.1f} x "
            f"{info['base_mm'][2]:.0f} mm and plaque {info['plaque_mm'][0]:.1f} x {info['plaque_mm'][1]:.1f} mm.\n"
            f"T1 Black {c[0]} (base and plaque)  T2 White {c[1]} (letters)"
            + ((f"  T3 Silk Gold {c[2]} (crown)" if info.get("icon") == "crown" else f"  T3 Red {c[2]} (heart)") if info["heart"] else "") + ". No pauses, no supports, upright (0 deg tilt).\n"
            "Plaque: glue into the pocket on the sloped front, letters upright.\n"
            + ("Figure: plain flat top (no socket): glue the flat soles on, centred, facing the plaque.\n"
               if info["flat_top"] else
               f"Figure: glue the feet into the {info['pocket_depth_mm']} mm pocket on top, facing the plaque.\n"))


def write_3mf(path, built, name="base"):
    """paint_color 3MF with both objects; read back and compared triangle for triangle.  Returns the read-back."""
    import mesh3mf
    import pause_plan
    objs, labs = [], []
    for key in ("base", "plaque"):
        if built.get(key) is None:
            continue
        V, F, L = built[key]
        V = V.copy()
        V[:, 2] -= V[:, 2].min()
        objs.append((V, F, [mesh3mf.PAINT_CODES[s] if s > 0 else "" for s in L.tolist()]))
        labs.append(L)
    mesh3mf.write_bambu_project(path, objs, built["info"]["colours"], offsets=built["offsets"], name=name)
    V2, F2, S2, hexes = pause_plan.load_painted(Path(path))
    want = np.concatenate(labs) + 1
    ok = len(S2) == len(want) and bool((np.asarray(S2) == want).all()) and \
        [h.upper() for h in hexes] == [h.upper() for h in built["info"]["colours"]]
    return {"ok": ok, "faces": int(len(S2)), "filaments": list(hexes),
            "faces_per_slot": np.bincount(np.asarray(S2), minlength=len(hexes) + 1)[1:].tolist(),
            "extent_mm": np.round(np.ptp(V2, 0), 1).tolist()}


def render(built, out_dir, figure=None, prefix="base"):
    """Flat-lit check renders: front with the plaque installed (and the figure when given as (V, F, L, hexes)), and
    the plaque square-on.  Returns the written paths."""
    from .camera import Camera
    from .model import Model
    from .render import Renderer
    info = built["info"]
    Vb, Fb, Lb = built["base"]
    hexes = list(info["colours"])
    if built.get("plaque") is None:
        Vp = np.zeros((0, 3)); Vs, Fs, Ls = [Vb], [Fb], [Lb]
    else:
        Vp, Fp, Lp = built["plaque"]
        Vs, Fs, Ls = [Vb, built["plaque_installed"]], [Fb, Fp + len(Vb)], [Lb, Lp]
    if figure is not None:
        fv, ff, fl, fh = figure
        off = len(Vb) + len(Vp)
        Vs.append(np.asarray(fv, float) + np.array(info["figure_offset_mm"]))
        Fs.append(np.asarray(ff, np.int64) + off)
        Ls.append(np.asarray(fl) + len(hexes))
        hexes += list(fh)
    m = Model(np.vstack(Vs).astype(np.float32), np.vstack(Fs).astype(np.int32),
              np.concatenate(Ls).astype(np.int16), hexes)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    r = Renderer(m)
    paths = [r.save(Camera.framed(m.V, 0.0, W=1400, H=1000, name="front"), out_dir / f"{prefix}_front.png")]
    w = info["base_mm"][0] / 2 + 4
    if built.get("plaque") is not None:
        paths.append(r.save(Camera.framed(m.V, 0.0, box=(-w, w, -2, info["base_mm"][2] + 6), W=1800, H=600,
                                          name="plaque"), out_dir / f"{prefix}_plaque.png"))
    return [str(p) for p in paths]
