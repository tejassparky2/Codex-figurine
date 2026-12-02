"""Family 70th: every face as a clean 2-D design (playbook row 8, "faces at design resolution"; owner 2026-12-01:
"teeth, hair, specs, eyebrows, eyes jagged... colour leaks everywhere").
One front-camera map at 40 px/mm over all heads, cut into the mesh by decal_refine at sub-triangle resolution:
  base    the labels, one-hot Gaussian smoothed (0.2 mm) inside each person: smooth hairlines, no specks
  specs   grandparents' black / the boy's light blue that stands > 0.8 mm in front of the local skin (frames sit in
          front of the face, brows lie on it), closed and smoothed
  brows   dark pixels on the skin in a box over each eye, the main pieces only, smoothed 0.3 mm -> one solid shape
  teeth   white in each mouth box, holes filled, closed, smoothed; any other white on a face -> skin
  eyes    the Pixar eye map from eyes_pixar.py on top
out: views/face_cls.npy, views/face_ids.npy (printable face per pixel), views/face_args.txt, ../renders/face_design.png
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import eyes_pixar as E  # noqa: E402

SKIN, BLACK, WHITE, LBLUE, SILVER, BROWN, RED, GOLD, TAN, PINK = range(10)
PPM = E.PPM
FX0, FX1, FZ0, FZ1 = -90.0, 90.0, 50.0, 152.0
HEADS = {  # person: window (x0, x1, z0, z1) in mm
    0: (-86.0, -42.0, 100.0, 149.5), 1: (-43.0, -4.0, 92.0, 133.0), 2: (-6.0, 32.0, 106.0, 151.0),
    3: (-6.0, 23.0, 54.0, 83.5), 4: (41.0, 82.0, 95.0, 138.5), 5: (29.0, 61.0, 66.0, 98.5)}
NAMES = ["grandpa", "grandma", "dad", "girl", "mom", "boy"]
MOUTH = {0: (-68.0, -52.0, 101.5, 107.0), 2: (5.0, 25.0, 106.5, 114.0), 4: (49.0, 68.0, 96.0, 103.5)}
GLASSES = {0: ((-82.0, -42.0, 108.0, 124.0), BLACK), 1: ((-42.0, -6.0, 99.0, 115.0), BLACK),
           5: ((30.0, 56.0, 71.0, 83.0), LBLUE)}


def px(x0, x1, z0, z1):
    return (int((FZ1 - z1) * PPM), int((FZ1 - z0) * PPM), int((x0 - FX0) * PPM), int((x1 - FX0) * PPM))


def smooth_mask(m, sigma_mm):
    return ndi.gaussian_filter(m.astype(np.float32), sigma_mm * PPM) > 0.5


if __name__ == "__main__":
    z = np.load(H / "printable.npz"); V, F = z["v"], z["f"].astype(np.int64)
    c = V[F].mean(1)
    lab = np.load(H / "labels_final.npy").astype(int)
    person = np.load(H / "person.npy").astype(int)
    E.Z0, E.Z1, E.HH = FZ0, FZ1, int((FZ1 - FZ0) * PPM)
    near = (c[:, 0] > FX0 - 1) & (c[:, 0] < FX1 + 1) & (c[:, 2] > FZ0 - 1) & (c[:, 2] < FZ1 + 1)
    J = E.id_map(V, F, near, E.context())
    Hh, Ww = J.shape
    ok = J >= 0
    Jc = np.maximum(J, 0)
    Lp = np.where(ok, lab[Jc], -1); Pp = np.where(ok, person[Jc], -1); Yp = np.where(ok, c[Jc, 1], 0.0)
    lab0 = np.load(H / "labels.npy").astype(int)
    L0p = np.where(ok, lab0[Jc], -1)
    D = np.full((Hh, Ww), -1, np.int16)
    eye = np.load(H / "views" / "eye_cls.npy")                       # eyes_pixar camera: same X0, Z1 = 125
    off = int(round((FZ1 - 125.0) * PPM))
    E2 = np.full((Hh, Ww), -1, np.int16)
    E2[off:off + eye.shape[0], :eye.shape[1]] = eye[:Hh - off, :Ww]
    wins = []
    for p, (x0, x1, z0, z1) in HEADS.items():
        r0, r1, c0, c1 = px(x0, x1, z0, z1)
        sl = (slice(r0, r1), slice(c0, c1))
        R = Pp[sl] == p
        L = Lp[sl]
        L0 = L0p[sl]                                   # label.py output (before smoothing/specks): brows, teeth
        Y = Yp[sl]
        out = np.full(R.shape, -1, np.int16)
        # base: smoothed one-hot labels inside this person
        norm = ndi.gaussian_filter(R.astype(np.float32), 0.2 * PPM)
        best = np.full(R.shape, -1.0); arg = np.full(R.shape, -1)
        for k in np.unique(L[R]):
            f = ndi.gaussian_filter((R & (L == k)).astype(np.float32), 0.2 * PPM) / np.maximum(norm, 1e-6)
            better = R & (f > best)
            best[better] = f[better]; arg[better] = k
        out[R] = arg[R]
        # local skin depth (y of the face surface) for depth tests
        sk = R & (L == SKIN)
        wsk = ndi.gaussian_filter(sk.astype(np.float32), 1.5 * PPM)
        ysk = ndi.gaussian_filter(np.where(sk, Y, 0).astype(np.float32), 1.5 * PPM) / np.maximum(wsk, 1e-6)
        # specs
        frame = np.zeros(R.shape, bool)
        if p in GLASSES:
            (gx0, gx1, gz0, gz1), fc = GLASSES[p]
            gr0, gr1, gc0, gc1 = px(gx0, gx1, gz0, gz1)
            box = np.zeros(R.shape, bool); box[max(gr0 - r0, 0):gr1 - r0, max(gc0 - c0, 0):gc1 - c0] = True
            # 1) the frame from its colour, kept where it stands proud of the skin (as before)
            seed = box & R & (L == fc) & (Y < ysk - 0.8)
            cand = box & R & (L == fc)
            lblf, nf = ndi.label(ndi.binary_closing(cand, iterations=2))
            frame = np.isin(lblf, np.unique(lblf[seed & (lblf > 0)])) & cand & (Y < ysk - 0.3)
            # 2) bridge the gaps (fused rims by the nose, rims the texture left skin) ONLY through raised pixels:
            #    height minus its grey opening (1.6 mm) marks thin ridges; a 0.5 mm closing of the frame may only
            #    claim pixels that are such a ridge
            hgt = np.where(R, -Y, -1e3).astype(np.float32)
            ridge = ((hgt - ndi.grey_opening(hgt, size=(int(1.6 * PPM) | 1, int(1.6 * PPM) | 1))) > 0.1) & box & R
            rr = int(0.5 * PPM); yy_, xx_ = np.mgrid[-rr:rr + 1, -rr:rr + 1]
            disk = (yy_ ** 2 + xx_ ** 2) <= rr * rr
            frame = ndi.binary_closing(frame, structure=disk) & (frame | ridge)
            frame = smooth_mask(ndi.binary_closing(frame, iterations=3), 0.08) & R
            frame &= R
            stray = box & R & (out == fc) & ~frame                     # dark specks round the frame -> skin
            out[stray] = SKIN
            out[frame] = fc
        # brows: dark pieces lying on the skin, NOT part of the hair mass, centred over each eye
        darkc = R & ~frame & np.isin(L0, [BLACK, BROWN] + ([SILVER] if p in (0, 1) else []))
        lbl, n = ndi.label(darkc)
        sizes = ndi.sum(darkc, lbl, range(1, n + 1)) * (1 / PPM) ** 2 if n else np.zeros(0)
        cy, cx = (np.array(ndi.center_of_mass(darkc, lbl, range(1, n + 1))).reshape(-1, 2).T if n else (np.zeros(0), np.zeros(0)))
        for nm, (ex, ez), (hx, hz), _ in E.EYES:
            if not nm.startswith(NAMES[p]):
                continue
            br0, br1, bc0, bc1 = px(ex - hx - 1.0, ex + hx + 1.0, ez + hz - 0.8, ez + hz + 5.5)
            inb = (cy + r0 >= br0) & (cy + r0 < br1) & (cx + c0 >= bc0) & (cx + c0 < bc1) & (sizes > 0.8) & (sizes < 60)
            ids_ = 1 + np.flatnonzero(inb)
            if len(ids_):
                brow = smooth_mask(ndi.binary_closing(np.isin(lbl, ids_), iterations=4), 0.3) & R & ~frame
                out[brow] = BLACK
        # grandparents: silver crumbs round the brows (not the hair mass) join the brow
        if p in (0, 1):
            silv = R & (out == SILVER)
            lbs, ns = ndi.label(silv)
            if ns:
                ss = ndi.sum(silv, lbs, range(1, ns + 1)) * (1 / PPM) ** 2
                small = np.isin(lbs, 1 + np.flatnonzero(ss < 25)) & ~(lbs == 1 + int(np.argmax(ss)))
                for nm, (ex, ez), (hx, hz), _ in E.EYES:
                    if nm.startswith(NAMES[p]):
                        br0, br1, bc0, bc1 = px(ex - hx - 1.0, ex + hx + 1.0, ez + hz - 0.8, ez + hz + 5.5)
                        box = np.zeros(R.shape, bool); box[max(br0 - r0, 0):br1 - r0, max(bc0 - c0, 0):bc1 - c0] = True
                        out[small & box & ndi.binary_dilation(out == BLACK, iterations=int(0.6 * PPM))] = BLACK
                        out[small & box & (out == SILVER)] = SKIN
        # teeth
        face_white = R & (out == WHITE)
        if p in MOUTH:
            mx0, mx1, mz0, mz1 = MOUTH[p]
            mr0, mr1, mc0, mc1 = px(mx0, mx1, mz0, mz1)
            box = np.zeros(R.shape, bool); box[max(mr0 - r0, 0):mr1 - r0, max(mc0 - c0, 0):mc1 - c0] = True
            t = box & R & (L0 == WHITE)
            t = ndi.binary_fill_holes(ndi.binary_closing(t, iterations=8))
            lbl, n = ndi.label(t)
            if n:
                sizes = ndi.sum(t, lbl, range(1, n + 1))
                t = np.isin(lbl, 1 + np.flatnonzero(sizes * (1 / PPM) ** 2 >= 0.3))
            t = smooth_mask(t, 0.12) & R
            out[face_white & ~t] = SKIN
            out[t] = WHITE
        else:
            out[face_white] = SKIN
        # eyes on top
        ew = E2[sl]
        m = R & (ew >= 0) & ~frame                         # the eye drawing never paints over a rim
        out[m] = ew[m]
        D[sl] = np.where(R, out, D[sl])
        wins.append((x0, x1, z0, z1))
        print(f"{NAMES[p]:8s} window {x1 - x0:.0f} x {z1 - z0:.0f} mm, frame px {int(frame.sum())}", flush=True)
    (H / "views").mkdir(exist_ok=True)
    np.save(H / "views" / "face_cls.npy", D)
    np.save(H / "views" / "face_ids.npy", J)
    args = f"--cam {FX0:g} {FZ1:g} {PPM:g} " + " ".join("--win %.2f %.2f %.2f %.2f" % w for w in wins)
    (H / "views" / "face_args.txt").write_text(args)
    feat = []
    for nm, (ex, ez), (hx, hz), _ in E.EYES:
        feat.append((ex - hx - 1.3, ex + hx + 1.3, ez - hz - 1.3, ez + hz + 5.8))      # eye + brow
    feat += list(MOUTH.values())
    import mouth_geo as MG
    feat += [(x0 - 0.5, x1 + 0.5, z0 - 0.5, z1 + 0.5) for (x0, x1, z0, z1) in MG.MOUTHBOX.values()]   # smile lines
    feat += [g[0] for g in GLASSES.values()]
    fargs = f"--cam {FX0:g} {FZ1:g} {PPM:g} " + " ".join("--win %.2f %.2f %.2f %.2f" % w for w in feat)
    (H / "views" / "feature_args.txt").write_text(fargs)
    pal = np.array([[222, 164, 133], [20, 20, 20], [244, 244, 242], [127, 178, 229], [160, 160, 160], [59, 34, 22],
                    [200, 32, 44], [217, 165, 32], [196, 154, 108], [240, 140, 170]], np.uint8)
    tiles = []
    for p, (x0, x1, z0, z1) in HEADS.items():
        r0, r1, c0, c1 = px(x0, x1, z0, z1)
        d = D[r0:r1, c0:c1]
        img = np.full(d.shape + (3,), 255, np.uint8); img[d >= 0] = pal[d[d >= 0]]
        im = Image.fromarray(img); im = im.resize((im.width // 2, im.height // 2), Image.LANCZOS)
        tiles.append(im)
    h = max(t.height for t in tiles)
    sheet = Image.new("RGB", (sum(t.width for t in tiles), h), "white")
    x = 0
    for t in tiles:
        sheet.paste(t, (x, 0)); x += t.width
    sheet.save(H.parent / "renders" / "face_design.png")
    print(args)
