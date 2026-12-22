"""r7_eyes.py SPEC_OUT.json [LASH=0.42] [K=0.8]: house semi-real eyes (RULES 4.10 / PROVEN C3) for the scarf lady, as retouch specs, in each eye's
face-frame view (rt6 views, yaw 15.8 elev -12.5; almond = r5e's trace on the clay, smoothed by color_r6/tools/e0.Eye).
Per eye: 1 everything black inside the almond -> white (the r6c band's outer / inner wedge covered a third of the eye: the irises read sideways);
2 iris = ONE radius for both eyes = K x the mean visible opening height at the almond's mid column, centred on the almond (gaze = the head's
direction, the same in both eyes), painted only on white = clipped by both lids; 3 lash = one band LASH mm wide on top of the upper margin, corner to
corner, ends tapered over 0.3 mm; 4 old band black above the new band, and past the corners, -> skin."""
import sys, json
import numpy as np
sys.path.insert(0, "C:/Users/tejas/Documents/figurines/projects/scarf_lady_labrador/color_r6/tools")
import e0
LASH = float(sys.argv[2]) if len(sys.argv) > 2 else 0.42; K = float(sys.argv[3]) if len(sys.argv) > 3 else 0.8
E = {k: e0.Eye(k) for k in ("l", "r")}; info = {}
for k, e in E.items():
    up = e.upper[np.argsort(e.upper[:, 0])]; lo = e.lower[np.argsort(e.lower[:, 0])]
    xa, xb = max(up[0, 0], lo[0, 0]), min(up[-1, 0], lo[-1, 0]); xc = 0.5 * (xa + xb)
    yu, yl = np.interp(xc, up[:, 0], up[:, 1]), np.interp(xc, lo[:, 0], lo[:, 1]); info[k] = dict(up=up, lo=lo, xc=xc, yc=0.5 * (yu + yl), h=yu - yl, xa=xa, xb=xb)
h = np.mean([info[k]["h"] for k in info]); R = K * h
print(f"opening height at the mid column: her right {info['l']['h']:.3f}, her left {info['r']['h']:.3f} mm -> iris r {R:.3f} mm (K {K})")
spec = []
for k, e in E.items():
    who = "right" if k == "l" else "left"; I = info[k]; al, la = e0._spec(k); view = al["view"]; up, lo = I["up"], I["lo"]
    alm = np.vstack([up, lo[::-1]])
    spec.append({"name": f"her {who} eye: black inside the sculpted almond -> white (old band wedge, old iris)", "view": view, "poly": alm[::2].round(3).tolist(), "to": 2, "from": [1], "deep": 0.6})
    t = np.linspace(0, 2 * np.pi, 72, endpoint=False); circ = np.c_[I["xc"] + R * np.cos(t), I["yc"] + R * np.sin(t)]
    spec.append({"name": f"her {who} eye: iris r {R:.3f} centred on the almond, on white only (clipped by both lids)", "view": view, "poly": circ.round(3).tolist(), "to": 1, "from": [2], "deep": 0.6})
    # band: upper margin offset upward along its normal by LASH (+0.03 under the margin so no skin hairline is left), ends tapered over 0.3 mm
    d = np.gradient(up, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; n = np.c_[-d[:, 1], d[:, 0]]; n[n[:, 1] < 0] *= -1
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(up, axis=0), axis=1))]; w = LASH * np.clip(np.minimum(s, s[-1] - s) / 0.3, 0.15, 1) ** 0.5
    top = up + n * w[:, None]; bot = up - n * 0.03
    band = np.vstack([top, bot[::-1]])[::2]
    spec.append({"name": f"her {who} eye: upper lash = one band {LASH} mm on the upper margin", "view": view, "poly": band.round(3).tolist(), "to": 1, "from": [0, 2], "deep": 0.6})
    # old black above the band (up to 1.1 mm over the margin) and 0.6 mm past both corners -> skin
    ext = lambda P, a: np.vstack([P[:1] - (P[1] - P[0]) / np.linalg.norm(P[1] - P[0]) * a, P, P[-1:] + (P[-1] - P[-2]) / np.linalg.norm(P[-1] - P[-2]) * a])
    top2 = ext(top, 0.6); hi = ext(up + n * 1.1, 0.6)
    spec.append({"name": f"her {who} eye: old band black above the new band -> skin", "view": view, "poly": np.vstack([top2, hi[::-1]])[::2].round(3).tolist(), "to": 0, "from": [1], "deep": 0.6,
                 "only_box": [I["xa"] - 0.7, I["xb"] + 0.7, -3, 3]})
    # past the corners (wing tips / wedge tips below the corner) -> skin
    for nm, P in (("outer" if k == "l" else "inner", up[0]), ("inner" if k == "l" else "outer", up[-1])):
        sg = -1 if P[0] < I["xc"] else 1
        if k == "r" and nm == "outer": continue                      # her left outer corner: the temple hair starts 0.3 mm past it (r7 first try turned 3 mm2 of hair skin)
        box = [[P[0] + sg * 0.05, P[1] + 0.5], [P[0] + sg * 0.4, P[1] + 0.5], [P[0] + sg * 0.4, P[1] - 0.5], [P[0] + sg * 0.05, P[1] - 0.5]]
        spec.append({"name": f"her {who} eye: black past the {nm} corner -> skin", "view": view, "poly": box, "to": 0, "from": [1], "deep": 0.6})
    # white / black specks just under the lower margin -> skin (0.25 mm strip)
    lstrip = np.vstack([lo, (lo - np.array([0, 0.25]))[::-1]])[::2]
    spec.append({"name": f"her {who} eye: specks in a 0.25 mm strip under the lower margin -> skin", "view": view, "poly": lstrip.round(3).tolist(), "to": 0, "from": [1, 2], "deep": 0.6})
json.dump(spec, open(sys.argv[1], "w"), indent=1); json.dump({k: {q: (float(v) if np.ndim(v) == 0 else None) for q, v in I.items()} for k, I in info.items()} | {"R": R}, open(sys.argv[1].replace(".json", "_info.json"), "w"), indent=1)
