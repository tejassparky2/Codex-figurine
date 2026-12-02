"""Options sheet for the owner: columns = versions of one part, rows = views, gate numbers under each column.
usage: python render_options.py <name> <frame label> out.jpg "TITLE|part.npz|fragile.json" [...]
Also writes <out>_front.jpg (level-front row only).  Same cameras as render_trial.py."""
import json
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
H = Path(__file__).resolve().parents[1] / "glasses_fuse"
sys.path.insert(0, str(H)); import raycam
name, FL, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
srcs = [a.split("|") for a in sys.argv[4:]]
HEX = ["#DEA485", "#141414", "#F4F4F2", "#7FB2E5", "#A0A0A0", "#3A2A22", "#C8202C", "#D9A520", "#C49A6C", "#F08CAA"]
big = ImageFont.truetype("arialbd.ttf", 30); small = ImageFont.truetype("arial.ttf", 19); mid = ImageFont.truetype("arialbd.ttf", 22)
fz = np.load(H / f"fill_{name}.npz"); d = -fz["fwd"].astype(float); d[2] = 0; d /= np.linalg.norm(d); p0 = fz["p0"]
def rot(v, a):
    ax = np.array([0, 0, 1.0]); return v * np.cos(a) + np.cross(ax, v) * np.sin(a) + ax * (ax @ v) * (1 - np.cos(a))
def pitch(v, deg):
    t = np.radians(deg); return v * np.cos(t) + np.array([0, 0, 1.0]) * np.sin(t)
views = [("level front", d), ("15 deg from below", pitch(d, 15)), ("20 deg from above", pitch(d, -20)),
         ("3/4", rot(d, np.radians(-40))), ("other 3/4", rot(d, np.radians(40)))]


def gate_lines(js):
    r = json.load(open(js))
    fr = [f for f in r["features"] if f.get("frame") or f["label"] == FL]
    oth = [f for f in r["features"] if f not in fr and f["fail"]]
    sliced = "slice" in r and r["slice"]
    ok = not any(f["fail"] for f in fr)
    L = [("GLASSES: " + ("PASS" if ok else "FAIL") + ("" if sliced else " (not sliced)"), ok)]
    if fr:
        L.append((f"joined {min(f['joined_pct'] for f in fr):.0f} %   longest free span {max(f['free_span_mm'] for f in fr):.1f} mm", None))
        if sliced:
            t = sum(f.get("touches", 0) for f in fr); tf = sum(f.get("touches_free", 0) for f in fr)
            tr = sum(f.get("touches_trapped", 0) for f in fr)
            L.append((f"supports trapped in a lens: {tr}", None))
            L.append((f"support touches on joined frame: {100 * (t - tf) / max(1, t):.0f} % of {t}", None))
        else:
            L += [("supports: not measured", None)] * 2
    L.append((("other thin part fails: " + ", ".join(f"label {f['label']}" for f in oth)) if oth else "no other thin part fails", None))
    return L


cols = []
for title, src, js in srcs:
    z = np.load(src); V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(np.int64)
    c = V[F].mean(1); sel = c[:, 2] > V[:, 2].max() - 45
    used, inv = np.unique(F[sel], return_inverse=True); hv, hf, hl = V[used], inv.reshape(-1, 3), L[sel]
    sc = raycam.scene_of(hv, hf)
    ims = []
    for nm, v in views:
        img, _, _ = raycam.render(hv, hf, hl, HEX, v, p0 + d * 3, 19, 11, px=0.05, scene=sc)
        ims.append(Image.fromarray(img))
    cols.append((title, ims, gate_lines(js)))
tw = 592
sc_ = tw / cols[0][1][0].size[0]
th = int(cols[0][1][0].size[1] * sc_)
HEAD, FOOT, GAP = 52, 150, 8


def sheet(rows, path):
    Wd = len(cols) * (tw + GAP) + GAP
    S = Image.new("RGB", (Wd, HEAD + len(rows) * (th + 26) + FOOT), "white")
    dr = ImageDraw.Draw(S)
    for ci, (title, ims, gl) in enumerate(cols):
        x = GAP + ci * (tw + GAP)
        dr.text((x + 4, 8), title, fill=(0, 0, 0), font=big)
        for k, ri in enumerate(rows):
            y = HEAD + k * (th + 26)
            dr.text((x + 4, y), views[ri][0], fill=(90, 90, 90), font=small)
            S.paste(ims[ri].resize((tw, th), Image.LANCZOS), (x, y + 24))
        y = HEAD + len(rows) * (th + 26) + 6
        for j, (t, ok) in enumerate(gl):
            dr.text((x + 4, y + 27 * j), t, fill=(0, 0, 0) if ok is None else ((0, 120, 0) if ok else (190, 0, 0)),
                    font=mid if ok is not None else small)
    S.save(path, quality=90); print("wrote", path, S.size)


sheet(range(len(views)), out)
sheet([0], out.replace(".jpg", "_front.jpg"))
