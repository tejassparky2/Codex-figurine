"""debug/zoom view of l1_clay masks: per feature  shaded clay (+ sculpt outline) | labels (+ magenta uncoloured, cyan
overpaint, green sculpt outline).  usage: l1_view.py who tag [scale]"""
import sys
import numpy as np, cv2
sys.path.insert(0, '.')
import k_common as kc
PAL = {9: (160, 220, 160), 0: (168, 186, 230), 1: (25, 25, 25), 2: (240, 240, 240), 3: (51, 204, 255), 4: (0, 160, 0), 5: (30, 30, 190)}
PPM = 60


def shade(H):
    from k_common import hc
    H = hc.relief.fill_nan(H)
    gy, gx = np.gradient(H, 1 / PPM); nz = 1 / np.sqrt(1 + gx ** 2 + gy ** 2)
    sh = np.clip(255 * (0.25 + 0.75 * (nz * 0.8 + (-gx * 0.4 + gy * 0.45) * nz)), 0, 255).astype(np.uint8)
    return cv2.cvtColor(sh, cv2.COLOR_GRAY2BGR)


def lab(Lim):
    li = np.full(Lim.shape + (3,), 255, np.uint8)
    for k, c in PAL.items(): li[Lim == k] = c
    return li


def panel(d, f, overlay=True):
    sh = shade(d[f + "_H"]); li = lab(d[f + "_Lim"])
    if overlay:
        li[d[f + "_unc"]] = (255, 0, 255); li[d[f + "_over"]] = (255, 255, 0)
    for im in (sh, li):
        cn, _ = cv2.findContours(d[f + "_sculpt"].astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(im, cn, -1, (0, 200, 0), 1)
    return sh, li


if __name__ == "__main__":
    who, tag = sys.argv[1], sys.argv[2]
    d = np.load(kc.WORK / f"clay_{who}_{tag}.npz")
    rows = []
    for f in ("brow_R", "brow_L", "eye_R", "eye_L"):
        sh, li = panel(d, f)
        row = np.concatenate([sh, li], 1)
        cv2.putText(row, f"{who} {tag} {f}", (5, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 200), 1)
        rows.append(row)
    W = max(r.shape[1] for r in rows)
    rows = [np.pad(r, ((0, 0), (0, W - r.shape[1]), (0, 0)), constant_values=255) for r in rows]
    im = np.concatenate(rows, 0)
    sc = float(sys.argv[3]) if len(sys.argv) > 3 else 0.6
    cv2.imwrite(str(kc.WORK / f"clay_dbg_{who}_{tag}.jpg"), cv2.resize(im, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA))
