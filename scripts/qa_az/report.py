"""qa_az report: one self-contained HTML page (images inline) + qa.json.

PASS/FAIL banner, one pill per check (value vs threshold), the top-5 worst findings as crops from the view facing the
spot (arrow + circle, value vs threshold), and an 8-angle contact sheet with the findings marked.
"""
from __future__ import annotations

import base64
import html
import io
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from .render import ortho, shade, project, view_dir, visible


def _b64(img, q=88):
    b = io.BytesIO()
    Image.fromarray(img).save(b, "JPEG", quality=q)
    return base64.b64encode(b.getvalue()).decode()


def crop(E, P, f, half=2.5, ppm=80, ctx_half=9.0):
    if f.extra.get("best_view"):
        d = np.asarray(f.extra["best_view"], float)
    else:
        n = np.asarray(f.normal if f.normal is not None else P.normal_at(np.asarray(f.at)), float)
        d = -n / max(np.linalg.norm(n), 1e-9)
    at = np.asarray(f.at, float)
    out = []
    for h, p in ((half, ppm), (ctx_half, max(18, int(ppm * half / ctx_half * 1.6)))):
        ids, fr = ortho(E, P, d, at, h, h, p)
        img = shade(P, ids, fr, P.pal.hexes)
        im = Image.fromarray(img); dr = ImageDraw.Draw(im)
        x, y = project(fr, at)[0]
        r = max(10, 0.6 * p * (0.5 if h == half else 1.2))
        dr.ellipse([x - r, y - r, x + r, y + r], outline=(255, 0, 0), width=3)
        ax, ay = x + 3.2 * r, y - 3.2 * r
        dr.line([ax, ay, x + r * 0.75, y - r * 0.75], fill=(255, 0, 0), width=4)
        dr.polygon([(x + r * 0.7, y - r * 0.7), (x + r * 1.6, y - r * 1.0), (x + r * 1.0, y - r * 1.6)], fill=(255, 0, 0))
        dr.rectangle([0, 0, im.width, 16], fill=(255, 255, 255))
        dr.text((4, 2), f"{2 * h:.0f} mm wide", fill=(0, 0, 0))
        out.append(np.array(im))
    return out


def contact_sheet(E, P, fs, n_views=8, elev=10, px_h=520):
    V = P.V[:: max(1, len(P.V) // 200000)]
    c = (V.min(0) + V.max(0)) / 2
    H = np.ptp(V[:, 2]) * 0.55 + 1
    Wd = max(np.ptp(V[:, 0]), np.ptp(V[:, 1])) * 0.55 + 1
    ppm = px_h / (2 * H)
    tiles = []
    P3 = np.array([f.at for f in fs]) if fs else np.zeros((0, 3))
    for k in range(n_views):
        yaw = 360.0 * k / n_views
        d = view_dir(yaw, elev)
        ids, fr = ortho(E, P, d, c, Wd, H, ppm)
        img = shade(P, ids, fr, P.pal.hexes)
        im = Image.fromarray(img); dr = ImageDraw.Draw(im)
        if len(P3):
            nrm = np.array([f.normal if f.normal is not None else [0, 0, 0] for f in fs], float)
            facing = (nrm @ d) < 0.2
            vis = visible(E, P, P3, d, tol=0.3) & facing
            xy = project(fr, P3)
            for i in np.flatnonzero(vis):
                x, y = xy[i]
                col = (255, 0, 0) if i < 5 else (255, 140, 0)
                rr = 9 if i < 5 else 5
                dr.ellipse([x - rr, y - rr, x + rr, y + rr], outline=col, width=2)
                if i < 5:
                    dr.text((x + rr + 1, y - rr - 2), str(i + 1), fill=col)
        dr.text((4, 4), f"yaw {yaw:.0f}", fill=(0, 0, 0))
        tiles.append(np.array(im))
    h = max(t.shape[0] for t in tiles)
    row = [np.pad(t, ((0, h - t.shape[0]), (0, 4), (0, 0)), constant_values=255) for t in tiles]
    half_ = (len(row) + 1) // 2
    r1 = np.concatenate(row[:half_], 1); r2 = np.concatenate(row[half_:], 1)
    w = max(r1.shape[1], r2.shape[1])
    r1 = np.pad(r1, ((0, 4), (0, w - r1.shape[1]), (0, 0)), constant_values=255)
    r2 = np.pad(r2, ((0, 0), (0, w - r2.shape[1]), (0, 0)), constant_values=255)
    return np.concatenate([r1, r2], 0)


CSS = """body{font-family:Segoe UI,Arial,sans-serif;margin:18px;background:#fafafa;color:#222}
.banner{font-size:28px;font-weight:700;padding:14px 18px;border-radius:8px;color:#fff;margin-bottom:12px}
.PASS{background:#2e7d32}.FAIL{background:#c62828}.WARN{background:#ef6c00}.SKIP{background:#9e9e9e}.ERROR{background:#6a1b9a}
.pills{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0 18px}
.pill{border-radius:16px;padding:6px 12px;color:#fff;font-size:13px}
.card{display:inline-block;vertical-align:top;background:#fff;border:1px solid #ddd;border-radius:6px;margin:6px;padding:8px;width:760px}
.card img{margin-right:6px}
table{border-collapse:collapse;font-size:13px}td,th{border:1px solid #ddd;padding:3px 7px;text-align:left}
.small{color:#666;font-size:12px}"""


def write(out_dir, res, E, P, top_n=5):
    out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    fs = res["ranked"]
    sp = res.get("spots") or []
    if sp:                          # top defects = the top spots (several checks agreeing rank first), worst finding
        top = [fs[x["worst"]] for x in sp[:top_n]]
        spot_note = {id(fs[x["worst"]]): x for x in sp[:top_n]}
    else:
        top = fs[:top_n]; spot_note = {}
    parts = [f"<html><head><meta charset='utf-8'><title>qa_az {html.escape(res['model'])}</title><style>{CSS}</style>"
             f"</head><body>"]
    parts.append(f"<div class='banner {res['status']}'>{res['status']} &nbsp; {html.escape(res['model'])}"
                 f" <span style='font-size:15px;font-weight:400'>&nbsp; {res['n_fail']} failing finding(s), "
                 f"{res['n_warn']} warning(s), {res['runtime_s']:.0f} s</span></div>")
    parts.append("<div class='pills'>")
    for cid, c in res["checks"].items():
        tip = html.escape(json.dumps(c.get("metrics", {}))[:600])
        parts.append(f"<span class='pill {c['status']}' title='{tip}'>{html.escape(c['title'])}: {c['status']}"
                     f" ({c['n_fail']}{'+' + str(c['n_warn']) if c['n_warn'] else ''}) {c['runtime_s']:.0f}s</span>")
    parts.append("</div>")
    parts.append("<h3>Top defects</h3>")
    for i, f in enumerate(top):
        try:
            a, b = crop(E, P, f)
        except Exception as ex:  # a crop must never kill the report
            a = b = np.full((100, 100, 3), 200, np.uint8)
        sn = spot_note.get(id(f))
        agree = (f"<br><span class='small'>spot score {sn['score']:.2f}: {sn['n']} finding(s) from "
                 f"{', '.join(sn['checks'])}</span>") if sn else ""
        parts.append(f"<div class='card'><b>#{i + 1} {html.escape(f.check)}: {html.escape(f.kind)}</b>{agree}<br>"
                     f"value <b>{f.value:.4g} {html.escape(f.unit)}</b> vs threshold {f.threshold:.4g}; at "
                     f"{np.round(f.at, 2).tolist()}; severity {f.severity:.2f}"
                     f"<br><span class='small'>{html.escape(json.dumps(f.extra)[:300])}</span><br>"
                     f"<img src='data:image/jpeg;base64,{_b64(a)}' width=370>"
                     f"<img src='data:image/jpeg;base64,{_b64(b)}' width=370></div>")
    parts.append("<h3>8-angle sheet (red = top 5, orange = other failing findings seen from that side)</h3>")
    try:
        tid = set(id(f) for f in top)
        sheet = contact_sheet(E, P, top + [f for f in fs[:300] if id(f) not in tid and f.fail])
        parts.append(f"<img src='data:image/jpeg;base64,{_b64(sheet, 85)}' style='max-width:100%'>")
    except Exception as ex:
        parts.append(f"<p>contact sheet failed: {html.escape(str(ex))}</p>")
    parts.append("<h3>Checks</h3><table><tr><th>check</th><th>status</th><th>findings</th><th>s</th><th>metrics</th></tr>")
    for cid, c in res["checks"].items():
        parts.append(f"<tr><td>{html.escape(c['title'])}</td><td>{c['status']}</td><td>{c['n_fail']} / {c['n_warn']}</td>"
                     f"<td>{c['runtime_s']:.1f}</td><td class='small'>{html.escape(json.dumps(c.get('metrics', {}))[:900])}</td></tr>")
    parts.append("</table><h3>All failing findings (first 150, ranked)</h3><table><tr><th>#</th><th>check</th>"
                 "<th>kind</th><th>value</th><th>thr</th><th>at</th></tr>")
    for i, f in enumerate([x for x in fs if x.fail][:150]):
        parts.append(f"<tr><td>{i + 1}</td><td>{f.check}</td><td>{html.escape(f.kind)}</td><td>{f.value:.4g} {f.unit}</td>"
                     f"<td>{f.threshold:.4g}</td><td>{np.round(f.at, 2).tolist()}</td></tr>")
    parts.append(f"</table><p class='small'>scripts/qa_az.py, config {html.escape(json.dumps(res.get('config_file')))}</p>"
                 "</body></html>")
    (out_dir / "qa_report.html").write_text("".join(parts), encoding="utf-8")
    return out_dir / "qa_report.html"
