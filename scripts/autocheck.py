#!/usr/bin/env python3
"""Automatic colour-leak check (and fix) on rendered views: finds what an owner would circle, without the circles.

Owner, family 70th round 13 (2026-12-02): "i want you to auto check all and fix it, want no leaks".  Every view of
the model is rendered (GPU, face-id buffer, long lens, ~35 px/mm, tiled), and each tile is checked for the defects
the owner circled in rounds 10-13:

  island    a piece of one colour under ISL_MM2 inside another (specks; a skin hole in hair)
  strand    a part of a colour region narrower than 2*THIN_MM (a hair strand on a temple, a black line on a cheek)
  jaggy     a boundary that a majority filter of radius JAG_MM moves by more than JAG_MM2 (ragged hairline, brow edge)
  contact   a thin strip of colour hugging a geometric edge (an occlusion contour or a sharp crease), that has the
            colour ACROSS the edge and not the colour of its own surface (trouser black on a wrist, shirt white on a
            finger, hair black on an arm): colour that crossed from one object onto another
  design    (report only) a front-visible face whose colour disagrees with the designed front map, where that map
            is uniform for DES_MM around it

Faces in --protect (the drawn eyes, designed strokes) are never flagged or changed.  Round designed dots (buttons,
eye highlights) are kept: an island above ISL_MM2/2 that is round is not a speck.

--fix out.npz applies the fixes in image space and carries them to the faces: a face takes the new colour of the
pixels it is the first hit of, and a face hit by no pixel takes it when its centre lies on a changed pixel within
SHELL_MM of the visible surface.  Then everything is rendered and checked again (--rounds), until nothing changes.

    python scripts/autocheck.py model.npz --palette palette.json [--protect faces.npy] [--fix out.npz]
        [--angles 0 -40 40 -90 90 180] [--report r.json] [--sheet dir] [--fixtures circles.json]

--fixtures: recall test, the share of owner circles that an automatic finding lands in.  The checker is only
trusted when it finds (nearly) every circle the owner drew.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import cv2
import numpy as np
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from pipeline import model as M  # noqa: E402
from pipeline.camera import Camera  # noqa: E402
from pipeline.render import Renderer  # noqa: E402

ISL_MM2 = 0.6        # islands smaller than this are specks (round ones above ISL_MM2/2 are designed dots)
THIN_MM = 0.22       # opening radius: parts narrower than 2*THIN_MM are strands
STRAND_MM2 = 0.04    # a strand must cover at least this much ...
STRAND_LEN = 0.5     # ... and be this long (mm)
JAG_MM = 0.30        # majority-filter radius
JAG_MM2 = 0.05       # a cluster of pixels the filter changes, at least this big, is a jaggy edge
BAND_MM = 0.9        # contact strips are at most this wide
BAND_MM2 = 0.04
JUMP_MM = 0.45       # depth step between neighbouring pixels that counts as an occlusion edge
CREASE_DEG = 38.0    # normal change between neighbouring pixels that counts as a sharp crease
DES_MM = 0.35
DES_MM2 = 0.25       # a design mismatch must be at least this big
DES_FACING = 0.5     # ... on a face turned to the front (cos), where the front design applies
SHELL_MM = 0.30
MARGIN_MM = 3.0      # tiles overlap by this much; a tile only fixes its core, but sees the margin as context
FACING = 0.25        # a face is changed only if it faces the camera (cos of the angle to the view ray)
GRAZE = 0.35         # a strand seen this edge-on (median |cos|) is foreshortened in the image: judged from the views
                     # that see it face-on instead (teal bust 2026-12-04: a 2.4 mm jaw band read as a 0.3 mm strand
                     # from the front, beard edge from the back, hand edge from the side)
TILE_MM = 46.0
PPM = 34.0
FOV = 8.0


def disk(r):
    r = max(1, int(round(r)))
    y, x = np.mgrid[-r:r + 1, -r:r + 1]
    return (x * x + y * y <= r * r).astype(np.uint8)


class Design:
    """The designed front (a label image made from the approved art, orthographic, looking along +y): x = X0 + col/PPM,
    z = Z1 - row/PPM, -1 = no design.  Smoothed (per-label Gaussian, sigma SIG_MM, argmax) so its own pixel steps do
    not count, and `uni` marks where it is uniform for DES_MM around."""
    SIG_MM = 0.12

    def __init__(self, path, x0, z1, ppm):
        D = np.load(path).astype(np.int16)
        self.x0, self.z1, self.ppm = float(x0), float(z1), float(ppm)
        labs = [l for l in np.unique(D) if l >= 0]
        best = np.full(D.shape, -1, np.int16)
        bw = np.full(D.shape, 0.0, np.float32)
        sig = self.SIG_MM * ppm
        for l in labs:
            w = cv2.GaussianBlur((D == l).astype(np.float32), (0, 0), sig)
            m = w > bw
            best[m] = l
            bw[m] = w[m]
        best[(D < 0) & (bw < 0.5)] = -1
        self.D = best
        k = 2 * int(round(DES_MM * ppm)) + 1
        mn = ndi.minimum_filter(best, size=k)
        mx = ndi.maximum_filter(best, size=k)
        self.uni = (mn == mx) & (best >= 0)

    def lookup(self, P):
        c = np.round((P[..., 0] - self.x0) * self.ppm).astype(np.int64)
        r = np.round((self.z1 - P[..., 2]) * self.ppm).astype(np.int64)
        H, W = self.D.shape
        ok = (r >= 0) & (r < H) & (c >= 0) & (c < W)
        rr, cc = np.clip(r, 0, H - 1), np.clip(c, 0, W - 1)
        d = np.where(ok, self.D[rr, cc], -1)
        u = ok & self.uni[rr, cc]
        return d, u


class Scene:
    design = None

    def __init__(self, V, F, L, hexes, protect=None):
        self.V, self.F, self.L = V, F, L.copy()
        self.hexes = hexes
        self.cen = V[F].mean(1).astype(np.float32)
        e1 = V[F[:, 1]] - V[F[:, 0]]
        e2 = V[F[:, 2]] - V[F[:, 0]]
        n = np.cross(e1, e2)
        self.nrm = (n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)).astype(np.float32)
        self.protect = protect if protect is not None else np.zeros(len(F), bool)
        mdl = M.Model(V, F, L.astype(np.int16), hexes, None, None, "")
        self.R = Renderer(mdl, hexes)

    def relabel(self):
        """push the current labels to the GPU texture"""
        R = self.R
        nf = len(self.F)
        rows = (nf + R.texw - 1) // R.texw
        lab = np.zeros(rows * R.texw, np.uint8)
        lab[:nf] = np.clip(self.L, 0, 31)
        R.tex.write(lab.tobytes())


def tiles(V, angle, tile=TILE_MM, ppm=PPM):
    a = math.radians(angle)
    d = np.array([math.sin(a), math.cos(a), 0.0])
    right = np.array([math.cos(a), -math.sin(a), 0.0])
    pts = V[:: max(1, len(V) // 300000)].astype(float)
    u = pts @ right
    z = pts[:, 2]
    dmin = float((pts @ d).min())
    u0, u1, z0, z1 = u.min() - 1, u.max() + 1, z.min() - 1, z.max() + 1
    nu, nz = max(1, math.ceil((u1 - u0) / tile)), max(1, math.ceil((z1 - z0) / tile))
    su, sz = (u1 - u0) / nu, (z1 - z0) / nz
    mg = MARGIN_MM
    W, H = int(round((su + 2 * mg) * ppm)), int(round((sz + 2 * mg) * ppm))
    cen_d = float((pts @ d).mean())
    for i in range(nu):
        for j in range(nz):
            uc, zc = u0 + (i + 0.5) * su, z1 - (j + 0.5) * sz
            sel = (np.abs(u - uc) < su) & (np.abs(z - zc) < sz)
            if not sel.any():
                continue
            fov = math.radians(FOV)
            dist = (sz / 2 + mg) / math.tan(fov / 2)
            tgt = right * uc + d * cen_d
            tgt[2] = zc
            eye = tgt - d * (dist + (cen_d - dmin) + 5)
            f = d / np.linalg.norm(d)
            s = np.cross(f, [0, 0, 1.0]); s /= np.linalg.norm(s)
            up = np.cross(s, f)
            yield Camera(eye.tolist(), f.tolist(), s.tolist(), up.tolist(), fov, W, H,
                         near=float(dist * 0.5), far=float(dist * 2 + 400),
                         view={"name": f"a{angle:+.0f}_{i}_{j}", "angle": angle, "box": [uc, zc, su, sz],
                               "margin_px": int(round(mg * ppm))})


def mode_counts(Limg, valid, labels, r_px):
    k = disk(r_px).astype(np.float32)
    cnt = np.zeros((len(labels),) + Limg.shape, np.float32)
    for i, l in enumerate(labels):
        cnt[i] = cv2.filter2D(((Limg == l) & valid).astype(np.float32), -1, k, borderType=cv2.BORDER_CONSTANT)
    return cnt


def analyse(sc: Scene, cam: Camera, kinds=("island", "strand", "jaggy", "contact"), *, capture=None):
    """-> (findings, change image: new label per pixel or -1, ids)"""
    ids = sc.R.ids(cam)
    valid = ids >= 0
    if valid.sum() < 500:
        return [], None, ids
    idc = np.where(valid, ids, 0)
    Limg = np.where(valid, sc.L[idc], -1).astype(np.int16)
    prot = valid & sc.protect[idc]
    P = sc.cen[idc]
    dep = np.where(valid, (P - np.asarray(cam.eye, np.float32)) @ np.asarray(cam.f, np.float32), np.inf)
    mmpp = cam.mm_per_px(float(np.median(dep[valid])))
    px = 1.0 / mmpp
    a_px = mmpp * mmpp
    labels = [int(l) for l in np.unique(Limg[valid])]
    change = np.full(Limg.shape, -1, np.int16)
    found = []
    H, W = Limg.shape

    mpx = int(cam.view.get("margin_px", 0)) if cam.view else 0
    core = np.zeros_like(valid)
    core[mpx:H - mpx, mpx:W - mpx] = True

    def add(kind, mask, new, note=""):
        mask = mask & ~prot & core
        n = int(mask.sum())
        if not n:
            return
        ys, xs = np.nonzero(mask)
        f = idc[ys, xs]
        p = sc.cen[f].mean(0)
        found.append({"kind": kind, "at": [round(float(v), 2) for v in p], "area_mm2": round(n * a_px, 3),
                      "from": int(np.bincount(Limg[ys, xs] + 1).argmax() - 1), "to": int(new), "note": note,
                      "view": cam.view["name"], "px": [int(xs.mean()), int(ys.mean())]})
        if capture is not None:
            capture(found[-1], (ys, xs), ids)
        change[mask] = new

    border = np.zeros_like(valid)
    border[:3] = border[-3:] = True
    border[:, :3] = border[:, -3:] = True
    # neighbour-majority labels at two radii
    cnt_s = mode_counts(Limg, valid, labels, JAG_MM * px)
    lab_arr = np.array(labels, np.int16)

    if "island" in kinds:
        for l in labels:
            m = Limg == l
            cc, n = ndi.label(m, structure=np.ones((3, 3)))
            if n == 0:
                continue
            sizes = np.bincount(cc.ravel())
            small = np.flatnonzero(sizes * a_px < ISL_MM2)
            small = small[small > 0]
            if not len(small):
                continue
            touch = np.unique(cc[border & m])
            objs = ndi.find_objects(cc)
            for c in small:
                if c in touch:
                    continue
                sl = objs[c - 1]
                sub = cc[sl] == c
                area = sub.sum() * a_px
                hgt, wid = sub.shape
                r = max(hgt, wid) / 2 * mmpp
                round_ = area / (math.pi * r * r + 1e-9)
                if area > ISL_MM2 / 2 and round_ > 0.55:
                    continue                    # a designed dot (button, catchlight)
                # surrounding colour
                y0, y1 = max(sl[0].start - 2, 0), min(sl[0].stop + 2, H)
                x0, x1 = max(sl[1].start - 2, 0), min(sl[1].stop + 2, W)
                ring = ndi.binary_dilation(cc[y0:y1, x0:x1] == c, iterations=2) & (cc[y0:y1, x0:x1] != c)
                ring &= valid[y0:y1, x0:x1]
                if not ring.any():
                    continue
                nb = Limg[y0:y1, x0:x1][ring]
                new = int(np.bincount(nb + 1).argmax() - 1)
                if new < 0 or new == l:
                    continue
                full = np.zeros_like(valid)
                full[y0:y1, x0:x1] = cc[y0:y1, x0:x1] == c
                add("island", full, new)

    if "strand" in kinds or "jaggy" in kinds:
        thin_k = disk(THIN_MM * px)
        for i, l in enumerate(labels):
            m = Limg == l
            if "strand" in kinds:
                op = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, thin_k).astype(bool)
                thin = m & ~op
                if thin.any():
                    cc, n = ndi.label(thin, structure=np.ones((3, 3)))
                    if n:
                        sizes = np.bincount(cc.ravel()) * a_px
                        objs = ndi.find_objects(cc)
                        other = cnt_s.copy()
                        other[i] = -1
                        for c in np.flatnonzero(sizes >= STRAND_MM2):
                            if c == 0:
                                continue
                            sl = objs[c - 1]
                            ln = max(sl[0].stop - sl[0].start, sl[1].stop - sl[1].start) * mmpp
                            if ln < STRAND_LEN:
                                continue
                            sub = cc == c
                            ys, xs = np.nonzero(sub)
                            cosv = np.abs(sc.nrm[idc[ys, xs]] @ np.asarray(cam.f, np.float32))
                            if np.median(cosv) < GRAZE:
                                continue
                            nb = other[:, ys, xs].sum(1)
                            if nb.max() <= 0:
                                continue
                            new = int(lab_arr[nb.argmax()])
                            add("strand", sub, new, f"{sizes[c]:.2f} mm2, {ln:.1f} mm long")
        if "jaggy" in kinds and len(labels) > 1:
            maj = lab_arr[cnt_s.argmax(0)]
            ch = valid & (maj != Limg) & (change < 0)
            # only where the majority is clear (not a 3-colour junction)
            top2 = np.sort(cnt_s, 0)[-2:]
            ch &= top2[1] > 1.3 * top2[0]
            cc, n = ndi.label(ch, structure=np.ones((3, 3)))
            if n:
                sizes = np.bincount(cc.ravel()) * a_px
                for c in np.flatnonzero(sizes >= JAG_MM2):
                    if c == 0:
                        continue
                    sub = cc == c
                    ys, xs = np.nonzero(sub)
                    new = int(np.bincount(maj[ys, xs] + 1).argmax() - 1)
                    sub &= maj == new
                    add("jaggy", sub, new, f"{sizes[c]:.2f} mm2")

    if "design" in kinds and sc.design is not None and abs(float(cam.view.get("angle", 0))) < 1e-6:
        dl, du = sc.design.lookup(P)
        nf_ = sc.nrm[idc]
        front = np.abs(nf_[..., 1]) > DES_FACING
        mis = valid & du & (dl >= 0) & (dl != Limg) & front & ~prot & (change < 0)
        cc, n = ndi.label(mis, structure=np.ones((3, 3)))
        if n:
            sizes = np.bincount(cc.ravel()) * a_px
            for c in np.flatnonzero(sizes >= DES_MM2):
                if c == 0:
                    continue
                sub = cc == c
                vals = dl[sub]
                new = int(np.bincount(vals).argmax())
                sub &= dl == new
                add("design", sub, new, f"{sizes[c]:.2f} mm2 differs from the art design")

    if "contact" in kinds:
        N = sc.nrm[idc]
        jump = np.zeros_like(valid)
        dx = np.abs(np.diff(dep, axis=1))
        dy = np.abs(np.diff(dep, axis=0))
        dotx = np.abs((N[:, 1:] * N[:, :-1]).sum(-1))
        doty = np.abs((N[1:] * N[:-1]).sum(-1))
        cth = math.cos(math.radians(CREASE_DEG))
        ex = valid[:, 1:] & valid[:, :-1] & ((dx > JUMP_MM) | (dotx < cth))
        ey = valid[1:] & valid[:-1] & ((dy > JUMP_MM) | (doty < cth))
        jump[:, 1:] |= ex
        jump[:, :-1] |= ex
        jump[1:] |= ey
        jump[:-1] |= ey
        # label across each edge pixel: the neighbour on the other side
        across = np.full(Limg.shape, -1, np.int16)
        across[:, 1:][ex] = Limg[:, :-1][ex]
        across[:, :-1][ex] = np.where(across[:, :-1][ex] < 0, Limg[:, 1:][ex], across[:, :-1][ex])
        across[1:][ey] = np.where(across[1:][ey] < 0, Limg[:-1][ey], across[1:][ey])
        across[:-1][ey] = np.where(across[:-1][ey] < 0, Limg[1:][ey], across[:-1][ey])
        patch, npch = ndi.label(valid & ~jump)
        dist = ndi.distance_transform_edt(~jump) * mmpp
        band = valid & (dist <= BAND_MM)
        # pieces: same colour, same patch, inside the band
        key = (patch.astype(np.int64) * 64 + (Limg + 1)) * band
        cc, n = ndi.label(key > 0, structure=np.ones((3, 3)))
        if n:
            # split pieces that join two patches/colours
            objs = ndi.find_objects(cc)
            for c in range(1, n + 1):
                sl = objs[c - 1]
                sub = cc[sl] == c
                ks = key[sl][sub]
                kk = np.bincount(ks.astype(np.int64)).argmax() if ks.size else 0
                sub &= key[sl] == kk
                area = sub.sum() * a_px
                if area < BAND_MM2 or area > 8.0:
                    continue
                pch = kk // 64
                l = int(kk % 64) - 1
                if pch == 0 or l < 0:
                    continue
                # the piece must be a strip: every pixel within the band (already) and the patch must hold more
                # than the piece (its own colour elsewhere decides)
                y0, y1 = max(sl[0].start - 3, 0), min(sl[0].stop + 3, H)
                x0, x1 = max(sl[1].start - 3, 0), min(sl[1].stop + 3, W)
                loc = np.zeros((y1 - y0, x1 - x0), bool)
                loc[sl[0].start - y0:sl[0].stop - y0, sl[1].start - x0:sl[1].stop - x0] = sub
                ring = ndi.binary_dilation(loc, iterations=3) & ~loc
                own = ring & (patch[y0:y1, x0:x1] == pch) & ~jump[y0:y1, x0:x1]
                if own.sum() < 4:
                    continue
                own_l = Limg[y0:y1, x0:x1][own]
                own_major = int(np.bincount(own_l + 1).argmax() - 1)
                if own_major == l:
                    continue
                # does it reach into the surface (not a strip)?  share of its ring inside the same patch with its
                # own colour must be small
                if (own_l == l).mean() > 0.25:
                    continue
                acr = across[y0:y1, x0:x1][ring | loc]
                acr = acr[acr >= 0]
                if not len(acr) or (acr == l).mean() < 0.4:
                    continue
                full = np.zeros_like(valid)
                full[y0:y1, x0:x1] = loc
                add("contact", full, own_major, f"{area:.2f} mm2, strip of the colour across the edge")
    return found, change, ids


def apply_change(sc: Scene, cam: Camera, change, ids):
    """pixels -> faces: a face takes the new colour when at least half of its pixels changed (majority vote of the
    new colours) and it faces the camera; a face no pixel hit takes the colour of the changed pixel its centre lies
    on when it is within SHELL_MM of the visible surface there.  Returns the number of faces changed."""
    m = change >= 0
    if not m.any():
        return 0
    f_all = ids[ids >= 0]
    tot = np.bincount(f_all, minlength=len(sc.F)) if len(f_all) else np.zeros(len(sc.F), np.int64)
    f = ids[m]
    new = change[m]
    ok = f >= 0
    f, new = f[ok].astype(np.int64), new[ok].astype(np.int64)
    nl = int(new.max()) + 1
    key = f * nl + new
    uk, cnt = np.unique(key, return_counts=True)
    uf, un = uk // nl, uk % nl
    order = np.lexsort((-cnt, uf))
    uf, un, cnt = uf[order], un[order], cnt[order]
    first = np.r_[True, uf[1:] != uf[:-1]]
    csum = np.bincount(np.searchsorted(np.unique(uf), uf), weights=cnt)
    keys, vals, best = uf[first], un[first], cnt[first]
    chg = csum
    eye = np.asarray(cam.eye, np.float32)
    view = sc.cen[keys] - eye
    view /= np.linalg.norm(view, axis=1, keepdims=True) + 1e-9
    facing = np.abs((sc.nrm[keys] * view).sum(1)) > FACING
    keep = (chg * 2 >= tot[keys]) & facing & ~sc.protect[keys]
    keys, vals = keys[keep], vals[keep]
    before = sc.L[keys].copy()
    sc.L[keys] = vals
    nchg = int((before != vals).sum())
    # faces hit by no pixel: centre on a changed pixel, near the visible surface, facing the camera
    p = cam.project(sc.cen)
    xs = np.round(p[:, 0]).astype(np.int64)
    ys = np.round(p[:, 1]).astype(np.int64)
    H, W = change.shape
    inside = (xs >= 0) & (xs < W) & (ys >= 0) & (ys < H) & (tot == 0)
    cand = np.flatnonzero(inside)
    cand = cand[m[ys[cand], xs[cand]]]
    if len(cand):
        vis = ids[ys[cand], xs[cand]]
        okv = vis >= 0
        cand, vis = cand[okv], vis[okv]
        dv = (sc.cen[vis] - eye) @ np.asarray(cam.f, np.float32)
        vv = sc.cen[cand] - eye
        vv /= np.linalg.norm(vv, axis=1, keepdims=True) + 1e-9
        fc = np.abs((sc.nrm[cand] * vv).sum(1)) > FACING
        okd = np.abs(p[cand, 2] - dv) < SHELL_MM
        cand = cand[okd & fc & ~sc.protect[cand]]
        nl2 = change[ys[cand], xs[cand]]
        diff = sc.L[cand] != nl2
        sc.L[cand[diff]] = nl2[diff]
        nchg += int(diff.sum())
    return nchg


KIND_BGR = {"island": (255, 0, 255), "strand": (0, 0, 255), "jaggy": (0, 200, 255), "contact": (255, 120, 0),
            "design": (0, 160, 0)}


def sheet(sc: Scene, cam: Camera, found, path):
    img = cv2.cvtColor(sc.R.colour(cam, lit=True), cv2.COLOR_RGB2BGR)
    for k, f in enumerate(found):
        x, y = f["px"]
        r = int(max(14, math.sqrt(f["area_mm2"]) * 34 * 1.5))
        cv2.circle(img, (x, y), r, KIND_BGR.get(f["kind"], (0, 0, 0)), 3)
        cv2.putText(img, str(k), (x + r, y), cv2.FONT_HERSHEY_SIMPLEX, 0.9, KIND_BGR.get(f["kind"], (0, 0, 0)), 2)
    cv2.imwrite(str(path), img, [cv2.IMWRITE_JPEG_QUALITY, 85])


SCAN_ANGLES = (0, -40, 40, -90, 90, 180)


def run(sc: Scene, angles, fix=False, rounds=3, kinds=("island", "strand", "jaggy", "contact"), log=print,
        sheet_dir=None):
    allf = []
    for rd in range(rounds if fix else 1):
        t = time.time()
        found, changed = [], 0
        for ang in angles:
            for cam in tiles(sc.V, ang):
                f, ch, ids = analyse(sc, cam, kinds)
                if sheet_dir is not None and rd == 0 and f:
                    sheet(sc, cam, f, Path(sheet_dir) / f"{cam.view['name']}.jpg")
                found += f
                if fix and ch is not None:
                    changed += apply_change(sc, cam, ch, ids)
                    sc.relabel()
        by = {}
        for f in found:
            by[f["kind"]] = by.get(f["kind"], 0) + 1
        log(f"round {rd}: {len(found)} findings {by}, {changed} faces changed, {time.time() - t:.0f} s")
        allf.append(found)
        if fix and changed == 0:
            break
    return allf


def recall(found, fixtures, pad=1.0):
    hits = []
    P = np.array([f["at"] for f in found]) if found else np.zeros((0, 3))
    for fx in fixtures:
        at = np.array(fx["at"])
        r = fx.get("radius", 2.0) + pad
        d = np.linalg.norm(P - at, axis=1) if len(P) else np.array([])
        near = [found[i] for i in np.flatnonzero(d < r)]
        hits.append({"id": fx["id"], "found": len(near), "kinds": sorted({n["kind"] for n in near})})
    return hits


def main(argv=None):
    global GRAZE
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model", type=Path)
    ap.add_argument("--palette", required=True)
    ap.add_argument("--protect", type=Path, help="bool per face (or per parent face with --parent)")
    ap.add_argument("--protect-parent", action="store_true", help="--protect is indexed by the npz 'parent' array")
    ap.add_argument("--angles", type=float, nargs="+", default=SCAN_ANGLES)
    ap.add_argument("--kinds", default="island,strand,jaggy,contact,design")
    ap.add_argument("--design", type=Path, help="front design label image (from the art), see Design")
    ap.add_argument("--design-frame", type=float, nargs=3, metavar=("X0", "Z1", "PPM"), default=(-90, 152, 40))
    ap.add_argument("--fix", type=Path)
    ap.add_argument("--graze", type=float, default=GRAZE, help="skip strands seen more edge-on than this |cos| (0 = off)")
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--report", type=Path)
    ap.add_argument("--sheet", type=Path, help="write each checked tile with its findings marked (first round)")
    ap.add_argument("--fixtures", type=Path, help="circles.json: recall of owner circles")
    ap.add_argument("--round-filter", type=int, help="only fixtures of this round")
    a = ap.parse_args(argv)
    GRAZE = a.graze
    z = np.load(a.model)
    V = np.asarray(z["v"], np.float32)
    F = np.asarray(z["f"], np.int32)
    L = np.asarray(z["l"]).astype(np.int16).copy()
    hexes = M.read_palette(a.palette)
    prot = None
    if a.protect:
        pr = np.load(a.protect).astype(bool)
        prot = pr[np.asarray(z["parent"])] if a.protect_parent else pr
    sc = Scene(V, F, L, hexes, prot)
    if a.design:
        sc.design = Design(a.design, *a.design_frame)
    kinds = tuple(a.kinds.split(","))
    if a.sheet:
        a.sheet.mkdir(parents=True, exist_ok=True)
    allf = run(sc, a.angles, fix=bool(a.fix), rounds=a.rounds, kinds=kinds, sheet_dir=a.sheet)
    first = allf[0]
    if a.fixtures:
        fx = json.loads(a.fixtures.read_text())["fixtures"]
        if a.round_filter is not None:
            fx = [f for f in fx if f.get("round") == a.round_filter]
        h = recall(first, fx)
        got = sum(1 for x in h if x["found"])
        print(f"recall: {got}/{len(h)} owner circles have an automatic finding")
        for x in h:
            print(f"  {x['id']:14s} {'FOUND ' + ','.join(x['kinds']) if x['found'] else 'missed'}")
    if a.report:
        a.report.write_text(json.dumps({"rounds": allf}, indent=0))
    if a.fix:
        out = {k: z[k] for k in z.files}
        out["l"] = sc.L.astype(z["l"].dtype)
        np.savez(a.fix, **out)
        print(f"wrote {a.fix}: {int((sc.L != L).sum())} faces changed")
    left = allf[-1]
    print(f"findings in the last round: {len(left)}")
    return 0 if not left else 1


if __name__ == "__main__":
    sys.exit(main())
