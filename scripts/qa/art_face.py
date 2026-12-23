"""art_face.py MESH.npz ART.png --pal JOB.yaml --lm "u,v=x,z;u,v=x,z;..." --box x0,x1,z0,z1 --out SHEET.jpg [--min .5] [--edge .3]
Every place on a FACE where the approved picture shows another colour than our paint (owner 2026-12-23, dog Muffin: "There so many leaks in dog face why it's not catched?": bare black lip, pink gum, black lid,
torn nose edge had passed every check, because all of them compare the paint with the CLAY and none with the approved PICTURE).  Run it on every face, animals too, before the pictures go out.
--lm = 4 or more points seen in both (eye centres, nose sides, mouth corners, chin): picture pixel = model mm (x, z) in the front view.  The picture is laid on the model, every picture pixel gets the
nearest of the model's own colours (their look in the picture is learnt from the picture itself), and patches over --min mm2 that differ are listed and drawn: picture | our paint | differences.
Shading fools it now and then (dark folds read as black): every row is looked at, then repaired or answered."""
import argparse, sys; from pathlib import Path; import numpy as np, cv2; from scipy import ndimage as ndi
R_ = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(R_), str(R_ / "scripts"), str(R_ / "scripts" / "qa")]
import npz_store, review_crops as RC  # noqa
from qa_az import render as RD


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("mesh"); ap.add_argument("art"); [ap.add_argument(k, required=True) for k in ("--pal", "--lm", "--box", "--out")]
    ap.add_argument("--min", type=float, default=.5); ap.add_argument("--edge", type=float, default=.3); ap.add_argument("--ppm", type=int, default=24); a = ap.parse_args()
    z = np.load(a.mesh); V, F, L = z["v"].astype(float), z["f"], z["l"].astype(int); names, hx = RC.hexes(a.pal); rgb = np.array([[int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)] for h in (hx.values() if isinstance(hx, dict) else hx)], float)
    x0, x1, z0, z1 = map(float, a.box.split(",")); s = a.ppm; w, h = int((x1 - x0) * s), int((z1 - z0) * s); X, Z = np.meshgrid(x0 + (np.arange(w) + .5) / s, z1 - (np.arange(h) + .5) / s)
    o = np.stack([X, np.full_like(X, V[:, 1].min() - 20), Z], -1).reshape(-1, 3); i, _ = RD.EmbreeIds(V, F).cast(o, np.broadcast_to(np.array([0, 1., 0]), o.shape).copy()); i = i.reshape(h, w); on = i >= 0; lab = np.where(on, L[i], -1)
    p = np.array([[float(q) for q in t.replace("=", ",").split(",")] for t in a.lm.split(";")]); A = np.c_[p[:, 2:], np.ones(len(p))]; M = np.linalg.lstsq(A, p[:, :2], rcond=None)[0]; e = np.linalg.norm(A @ M - p[:, :2], axis=1); k = np.sqrt(abs(np.linalg.det(M[:2]))); print("picture px per mm", k.round(1), "| landmarks off by mm", (e / k).round(2).tolist())
    m = (np.stack([X, Z, np.ones_like(X)], -1) @ M).astype(np.float32); art = cv2.remap(cv2.imread(a.art), m[..., 0], m[..., 1], cv2.INTER_AREA); lb = cv2.cvtColor(cv2.GaussianBlur(art, (0, 0), .08 * s).astype(np.float32) / 255, cv2.COLOR_BGR2Lab)
    pl = cv2.cvtColor(rgb[None, :, ::-1].astype(np.float32) / 255, cv2.COLOR_BGR2Lab)[0]; used = [c for c in np.unique(lab[on])]; ref = {}
    for c in used:
        core = ndi.binary_erosion(lab == c, iterations=max(1, int(.35 * s))); q = lb[core]; q = q[np.linalg.norm((q - pl[c]) * [.5, 1, 1], axis=1) < 45] if len(q) else q; ref[c] = np.median(q, axis=0) if len(q) > .3 * s * s else pl[c]
    D = np.stack([np.linalg.norm((lb - ref[c]) * [.7, 1, 1], axis=2) for c in used], -1); near = np.sort(D, -1); cls = np.array(used)[D.argmin(-1)]; sure = near[..., 1] - near[..., 0] > 8 if len(used) > 1 else on
    bw = np.zeros((h, w), bool); bw[:, 1:] |= lab[:, 1:] != lab[:, :-1]; bw[1:] |= lab[1:] != lab[:-1]; far = ndi.distance_transform_edt(~bw) / s; diff = on & sure & (cls != lab); r = max(1, int(.12 * s)); diff = ndi.binary_opening(diff, iterations=r); g, n = ndi.label(diff); rows = []
    for j in range(1, n + 1):
        q = g == j; mm = q.sum() / s / s
        if mm < a.min or far[q].max() < a.edge: g[q] = 0; continue
        y, x = np.argwhere(q).mean(0); f = np.bincount(cls[q], minlength=len(names)).argmax(); t = np.bincount(lab[q], minlength=len(names)).argmax(); rows.append((mm, names[f], names[t], X[0, int(x)], Z[int(y), 0], j))
    our = np.full((h, w, 3), 255, np.uint8); our[on] = rgb[lab[on]][:, ::-1]; hot = our.copy(); hot[g > 0] = (0, 0, 255)
    for q, (mm, f, t, x, zz, j) in enumerate(sorted(rows, reverse=True), 1): print(f"{q:3d} {mm:6.2f} mm2  picture {f:7s} our paint {t:7s} at x {x:.1f} z {zz:.1f}"); cv2.putText(hot, str(q), (int((x - x0) * s), int((z1 - zz) * s)), 0, .8, (0, 120, 0), 2)
    cv2.imwrite(a.out, np.hstack([art, our, hot])); print(len(rows), "places,", round(sum(r[0] for r in rows), 1), "mm2 ->", a.out)


if __name__ == "__main__": main()
