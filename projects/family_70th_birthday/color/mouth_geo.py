"""Family 70th: mouths from the sculpt (owner circled every mouth: "not coloured properly").
  open smiles (dad, mom): TEETH = the region the lip creases enclose around the drawn teeth (the whole sculpted
                          teeth row, not the texture's sliver);
  closed smiles (grandpa under the moustache, grandma, girl, boy): a black SMILE LINE on the sculpted mouth crease
                          (the longest horizontal crease below the nose), thinned to <= LINE_W.
Crease = black top-hat: how far the surface lies below a 1.5 mm brush pressed from the front.
Used by face_geo.py (mouth(p, ...)); run alone for a check sheet: python mouth_geo.py -> ../renders/_mouth_check.png
"""
import numpy as np
from scipy import ndimage as ndi

PPM = 40.0
MOUTHBOX = {1: (-33.0, -13.0, 94.5, 101.5), 2: (4.0, 26.0, 105.0, 114.0),
            3: (2.0, 18.0, 53.0, 59.5), 4: (51.0, 67.0, 95.0, 103.5), 5: (36.0, 50.0, 66.0, 72.5)}
OPEN = (2, 4)
LINE_W = 0.6
LINES = False      # owner 2026-12-01: no black lines on mouths (also man-with-drink: smile creases rejected)


def dil(m, r):
    return ndi.distance_transform_edt(~m) <= r * PPM


def bclose(m, r):
    return ndi.distance_transform_edt(dil(m, r)) > r * PPM


def mouth(p, XX, ZZ, B15, R, teeth_tex):
    """returns (teeth mask or None, dark mask or None): open smiles -> white teeth + black mouth gap; closed -> line."""
    x0, x1, z0, z1 = MOUTHBOX[p]
    box = R & (XX > x0) & (XX < x1) & (ZZ > z0) & (ZZ < z1)
    inner = box & (XX > x0 + 0.6) & (XX < x1 - 0.6) & (ZZ > z0 + 0.6) & (ZZ < z1 - 0.6)
    if p in OPEN:
        # grow the drawn teeth inside the mouth until they meet a sculpted crease (lip line, gap below the teeth)
        if not teeth_tex.any():
            return None, None
        # the top stays at the drawn teeth's top (it hugs the upper-lip crease); growth goes down to the next crease
        tt = teeth_tex & box
        cols = np.flatnonzero(tt.any(0))
        top = np.full(tt.shape[1], np.nan)
        top[cols] = [ZZ[np.flatnonzero(tt[:, c]).min(), c] for c in cols]
        allc = np.arange(tt.shape[1])
        top = np.interp(allc, cols, top[cols])
        free = box & (B15 < 0.2) & (ZZ <= top[None, :] + 0.1)
        teeth = ndi.binary_dilation(teeth_tex & box, iterations=int(0.8 * PPM), mask=free) | (teeth_tex & box)
        teeth = ndi.binary_fill_holes(bclose(teeth, 0.15))
        teeth = ndi.distance_transform_edt(ndi.distance_transform_edt(teeth) <= 0.25 * PPM) <= 0.25 * PPM if False else             dil(ndi.distance_transform_edt(teeth) > 0.25 * PPM, 0.25) & teeth          # no drips (opening 0.25 mm)
        lbt, nt = ndi.label(teeth)
        if nt:
            s = ndi.sum(teeth, lbt, range(1, nt + 1))
            teeth = lbt == 1 + int(np.argmax(s))
        tx = XX[teeth_tex & box]
        teeth &= (XX > tx.min() - 0.8) & (XX < tx.max() + 0.8)
        teeth = ndi.binary_fill_holes(bclose(teeth, 0.4))                  # one smooth band: no scallops between teeth
        teeth = dil(ndi.distance_transform_edt(teeth) > 0.3 * PPM, 0.3) & teeth   # no drips
        teeth = ndi.gaussian_filter(teeth.astype(np.float32), 0.12 * PPM) > 0.5
        return teeth, None
    if not LINES:
        return None, None
    cr = inner & (B15 > 0.15)
    lb, n = ndi.label(cr)
    best, bk = 0.0, 0
    for k in range(1, n + 1):
        m = lb == k
        cols = np.flatnonzero(m.any(0)); rows = np.flatnonzero(m.any(1))
        w = (cols.max() - cols.min()) / PPM; hgt = (rows.max() - rows.min()) / PPM
        if w > 3.0 and hgt < 0.6 * w and w > best:
            best, bk = w, k
    if not bk:
        return None, None
    m = lb == bk
    # thin to the crease bottom: keep pixels within LINE_W/2 of the crease's deepest path (column-wise max)
    line = np.zeros_like(m)
    for c in np.flatnonzero(m.any(0)):
        rr = np.flatnonzero(m[:, c])
        r0 = rr[np.argmax(B15[rr, c])]
        hw = int(LINE_W / 2 * PPM)
        line[max(r0 - hw, 0):r0 + hw + 1, c] = True
    # no hooks into the dimples: drop columns whose crease bottom jumps off the line's smooth path
    cols = np.flatnonzero(line.any(0))
    if len(cols) > 5:
        rc = np.array([np.flatnonzero(line[:, c]).mean() for c in cols])
        med = ndi.median_filter(rc, size=max(int(1.0 * PPM) | 1, 3), mode="nearest")
        bad = cols[np.abs(rc - med) > 0.25 * PPM]
        line[:, bad] = False
    line &= dil(m, 0.05)
    lbl_, nl_ = ndi.label(line)
    if nl_:                                                        # every piece >= 0.3 mm2 (not just the largest)
        s_ = ndi.sum(line, lbl_, range(1, nl_ + 1)) / PPM ** 2
        line = np.isin(lbl_, 1 + np.flatnonzero(s_ >= 0.3))
        line = bclose(line, 0.4) & dil(m, 0.3)                       # bridge small breaks along the crease
    line = ndi.gaussian_filter(line.astype(np.float32), 0.06 * PPM) > 0.5
    return None, line


if __name__ == "__main__":
    import sys
    from pathlib import Path
    from PIL import Image
    from embreex import rtcore_scene as rtcs
    from embreex.mesh_construction import TriangleMesh
    H = Path(__file__).resolve().parent
    sys.path.insert(0, str(H)); sys.argv = sys.argv[:1]
    import face_geo as G
    import face_design as FD
    z = np.load(H / "printable.npz"); V, F = z["v"].astype(float), z["f"].astype(np.int64)
    person = np.load(H / "person.npy").astype(int)
    J = np.load(H / "views" / "face_ids.npy"); D0 = np.load(H / "views" / "face_cls_tex.npy")
    sc = rtcs.EmbreeScene(); TriangleMesh(sc, V[F].astype(np.float32))
    tiles = []
    for p, (x0, x1, z0, z1) in MOUTHBOX.items():
        x0, x1, z0, z1 = x0 - 1, x1 + 1, z0 - 1, z1 + 1
        Y = G.front_depth(sc, x0, x1, z0, z1); h = np.where(np.isnan(Y), np.nanmin(-Y) - 5, -Y).astype(np.float32)
        B15 = G.tophat(-h, 1.5)
        nr, nc = Y.shape
        r0, c0 = int(round((FD.FZ1 - z1) * PPM)), int(round((x0 - FD.FX0) * PPM))
        Jw = J[r0:r0 + nr, c0:c0 + nc]; R = (Jw >= 0) & (person[np.maximum(Jw, 0)] == p)
        tt = (D0[r0:r0 + nr, c0:c0 + nc] == 2) & R
        xs = x0 + (np.arange(nc) + .5) / PPM; zs = z1 - (np.arange(nr) + .5) / PPM; XX, ZZ = np.meshgrid(xs, zs)
        teeth, line = mouth(p, XX, ZZ, B15, R, tt)
        g = ndi.gaussian_filter(h, 1.0); gz, gx = np.gradient(g)
        n = np.dstack([-gx * 40, gz * 40, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
        Lv = np.array([-0.4, 0.5, 0.75]); Lv /= np.linalg.norm(Lv); sh = (np.clip(n @ Lv, 0, 1) * 230 + 20)
        a = np.dstack([sh] * 3).astype(np.uint8); b = a.copy()
        b[tt] = [120, 200, 120]
        if teeth is not None:
            b[teeth] = [255, 255, 255]
        if line is not None:
            b[line] = [10, 10, 10]
        print(p, FD.NAMES[p], 'teeth', None if teeth is None else round(teeth.sum() / 1600, 1),
              'texture teeth', round(tt.sum() / 1600, 1), 'line', None if line is None else round(line.sum() / 1600, 1))
        tiles.append(Image.fromarray(np.concatenate([a, b], 1)).resize((nc, nr // 2)))
    Wt = max(t.width for t in tiles); Ht = sum(t.height for t in tiles)
    sheet = Image.new("RGB", (Wt, Ht), "white"); y = 0
    for t in tiles:
        sheet.paste(t, (0, y)); y += t.height
    sheet.save(H.parent / "renders" / "_mouth_check.png")
