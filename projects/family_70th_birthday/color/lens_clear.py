"""Family 70th: nothing inside a lens opening is frame.

Owner 2026-12-01 (round 10/11 circles): thin black lines inside grandma's and grandpa's lenses.  They are cheek faces
seen THROUGH the lens, next to the rim: SAM's front masks cover the lens, and apply_sam adds frame colour within
0.6 mm of the designed frame (meant for the rim walls).  Here the front camera decides: every face that is the first
hit of a front ray inside a designed lens opening (the frame design's holes, 0.1 mm in from the rim) takes the
design's colour there; a face the front camera sees there cannot be frame.
usage: python lens_clear.py in.npz out.npz
"""
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[2] / "scripts"))
sys.path.insert(0, str(H))
import meshops  # noqa: E402
import face_design as FD  # noqa: E402
import eyes_pixar as EP  # noqa: E402

NAMES = ["grandpa", "grandma", "dad", "girl", "mom", "boy"]
OWN = {0: [0, 1, 2, 3, 4], 1: [0, 1, 2, 4, 6, 7], 2: [0, 1, 2, 8], 3: [0, 1, 2, 5, 9], 4: [0, 1, 2, 5, 6],
       5: [0, 1, 2, 3, 8]}
SKIN = 0
GAP = 1.0
VOLUME = False
DEPTH_MM = 2.5       # design-frame pixels seeing a surface this far behind the nearby frame front are cheek
OBJECT = True        # R19: glasses as a min-cut object (frame shell vs face)
PRIOR = 0.05         # weak pull towards the current colour where geometry does not decide
RIM_MM = 1.6         # frame pixels within this of a lens opening are rim/bridge (hinges and temples lie further out)
TOL_MM = 0.25        # a face this far above the interpolated cheek surface belongs to the frame
R_OPEN = 0.5         # mm: frame-coloured structures thinner than 2*R_OPEN that the front camera cannot see go
BEHIND = False       # the frame is fused into the head: depth cannot tell rim from cheek (crease_cut does it)


def holes_of(D, p):
    """designed lens openings of person p, in global front-grid pixels (r0, c0, mask)"""
    (gx0, gx1, gz0, gz1), fc = FD.GLASSES[p]
    r0, r1, c0, c1 = FD.px(gx0, gx1, gz0, gz1)
    fr = D[r0:r1, c0:c1] == fc
    holes = ndi.binary_fill_holes(fr) & ~fr
    lbl, n = ndi.label(holes)
    if n:
        s = ndi.sum(holes, lbl, range(1, n + 1)) / FD.PPM ** 2
        holes = np.isin(lbl, 1 + np.flatnonzero(s >= 8.0))          # the two lens openings, not pinholes
    holes &= ~ndi.binary_dilation(fr, iterations=max(1, int(0.1 * FD.PPM)))
    return r0, c0, holes, fc


def main():
    src, dst = sys.argv[1], sys.argv[2]
    z = np.load(src)
    V, F = np.asarray(z["v"], float), np.asarray(z["f"], np.int64)
    L = np.asarray(z["l"]).astype(int); par = np.asarray(z["parent"])
    person = np.load(H / "person.npy").astype(int)[par]
    _, area = meshops.face_normals_areas(V, F)
    c = V[F].mean(1)
    D = np.load(H / "views" / "face_cls.npy")
    # the eye DRAWING (views/eye_cls.npy: 1 black, 2 white; grid x0 -90, z1 125, 40 px/mm) + 0.2 mm protects the eyes;
    # the old eye boxes (+-5.5 mm) covered most of each lens and hid the cheek lines next to the rims (R20)
    E = np.load(H / "views" / "eye_cls.npy")
    Ed = ndi.binary_dilation(E >= 1, iterations=8)
    er = ((125.0 - c[:, 2]) * 40).astype(int); ec = ((c[:, 0] + 90.0) * 40).astype(int)
    okE = (er >= 0) & (er < E.shape[0]) & (ec >= 0) & (ec < E.shape[1])
    eye = np.zeros(len(F), bool); eye[okE] = Ed[er[okE], ec[okE]]
    scene = rtcs.EmbreeScene(); TriangleMesh(scene, V[F].astype(np.float32))
    for p in FD.GLASSES:
        r0, c0, holes, fc = holes_of(D, p)
        rr, cc = np.nonzero(holes)
        X = FD.FX0 + (c0 + cc + 0.5) / FD.PPM
        Z = FD.FZ1 - (r0 + rr + 0.5) / FD.PPM
        org = np.stack([X, np.full(X.size, -300.0), Z], 1).astype(np.float32)
        d = np.tile(np.array([0, 1, 0], np.float32), (len(org), 1))
        hit = scene.run(org, d, output=1)["primID"]
        ok = hit >= 0
        fid, dl = hit[ok].astype(np.int64), D[r0 + rr[ok], c0 + cc[ok]]
        sel = (person[fid] == p) & (L[fid] == fc) & ~eye[fid]
        fid, dl = fid[sel], dl[sel]
        if not len(fid):
            print(f"{NAMES[p]}: lens openings clean"); continue
        # one colour per face: the design colour most of its rays saw (skin when the design has none / not owned)
        dl = np.where((dl >= 0) & np.isin(dl, OWN[p]) & (dl != fc), dl, SKIN)
        uf, inv = np.unique(fid, return_inverse=True)
        votes = np.zeros((len(uf), 10)); np.add.at(votes, (inv, dl), 1)
        L[uf] = votes.argmax(1)
        print(f"{NAMES[p]}: {len(uf)} frame-coloured faces seen through the lens -> design colour, "
              f"{area[uf].sum():.2f} mm2")
    # cheek BEHIND the rim: front-facing frame-coloured faces more than GAP mm behind the first front hit are the face
    # under the frame (seen from any angle off the axis), not the frame; they take their neighbours' colour
    nrm, _ = meshops.face_normals_areas(V, F)
    beh = np.zeros(len(F), bool)
    for p in (FD.GLASSES if BEHIND else []):
        (gx0, gx1, gz0, gz1), fc = FD.GLASSES[p]
        idx = np.flatnonzero((person == p) & (L == fc) & ~eye & (nrm[:, 1] < -0.3) & (c[:, 0] > gx0 - 2)
                             & (c[:, 0] < gx1 + 2) & (c[:, 2] > gz0 - 2) & (c[:, 2] < gz1 + 2))
        org = np.stack([c[idx, 0], np.full(len(idx), -300.0), c[idx, 2]], 1).astype(np.float32)
        d = np.tile(np.array([0, 1, 0], np.float32), (len(idx), 1))
        yh = -300.0 + scene.run(org, d, output=1)["tfar"]
        b = idx[(c[idx, 1] - yh) > GAP]
        beh[b] = True
        print(f"{NAMES[p]}: {len(b)} frame-coloured faces hidden > {GAP} mm behind the frame, {area[b].sum():.2f} mm2")
    if beh.any():
        fa, fb, _ = meshops.face_adjacency(F, len(V))
        fcs = np.zeros(len(F), int) - 1
        for p in FD.GLASSES:
            fcs[person == p] = FD.GLASSES[p][1]
        m = beh.copy()
        for _ in range(40):
            dd = (m[fa] & ~m[fb]) | (m[fb] & ~m[fa])
            if not dd.any():
                break
            a_ = np.where(m[fa[dd]], fa[dd], fb[dd]); b_ = np.where(m[fa[dd]], fb[dd], fa[dd])
            good = (L[b_] != fcs[a_]) & (person[a_] == person[b_])
            from scipy.sparse import coo_matrix
            vt = coo_matrix((np.ones(good.sum()), (a_[good], L[b_][good])), shape=(len(F), 10)).tocsr()
            has = np.asarray(vt.sum(1)).ravel() > 0
            newl = np.asarray(vt.argmax(1)).ravel()
            fill = m & has
            L[fill] = newl[fill]; m &= ~fill
        L[m] = SKIN
    # thin hidden lines: a geodesic opening (radius R_OPEN) of the frame colour on the mesh; frame-coloured faces the
    # opening removes AND the front camera does not see are cheek lines in the socket groove behind the rim
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import dijkstra
    fa, fb, _ = meshops.face_adjacency(F, len(V))
    for p in FD.GLASSES:
        (gx0, gx1, gz0, gz1), fc = FD.GLASSES[p]
        inb = (person == p) & (c[:, 0] > gx0 - 3) & (c[:, 0] < gx1 + 3) & (c[:, 2] > gz0 - 2) & (c[:, 2] < gz1 + 2)
        fr = inb & (L == fc)
        ids = np.flatnonzero(fr); pos = -np.ones(len(F), np.int64); pos[ids] = np.arange(len(ids))
        e = fr[fa] & fr[fb]
        w = np.linalg.norm(c[fa[e]] - c[fb[e]], axis=1) + 1e-6
        G = coo_matrix((np.r_[w, w], (np.r_[pos[fa[e]], pos[fb[e]]], np.r_[pos[fb[e]], pos[fa[e]]])),
                       shape=(len(ids), len(ids))).tocsr()
        bd = (fr[fa] & ~fr[fb] & (person[fb] == p)) | (fr[fb] & ~fr[fa] & (person[fa] == p))
        bf = np.unique(np.where(fr[fa[bd]], fa[bd], fb[bd]))
        d1 = dijkstra(G, indices=pos[bf], min_only=True, limit=R_OPEN)
        core = np.flatnonzero(~np.isfinite(d1) | (d1 > R_OPEN))
        d2 = dijkstra(G, indices=core, min_only=True, limit=R_OPEN + 0.02) if len(core) else np.full(len(ids), np.inf)
        thin = ids[~np.isfinite(d2)]
        # front visibility of the thin faces
        org = np.stack([c[thin, 0], np.full(len(thin), -300.0), c[thin, 2]], 1).astype(np.float32)
        yh = -300.0 + scene.run(org, np.tile(np.array([0, 1, 0], np.float32), (len(thin), 1)), output=1)["tfar"]
        rel = thin[np.abs(c[thin, 1] - yh) > 0.15]
        print(f"{NAMES[p]}: frame colour thinner than {2 * R_OPEN:.1f} mm and hidden from the front: {len(rel)} faces, "
              f"{area[rel].sum():.2f} mm2 -> neighbours' colour")
        m = np.zeros(len(F), bool); m[rel] = True
        for _ in range(60):
            dd = (m[fa] & ~m[fb]) | (m[fb] & ~m[fa])
            if not dd.any():
                break
            a_ = np.where(m[fa[dd]], fa[dd], fb[dd]); b_ = np.where(m[fa[dd]], fb[dd], fa[dd])
            good = (L[b_] != fc) & (person[b_] == p)
            vt = coo_matrix((np.ones(good.sum()), (a_[good], L[b_][good])), shape=(len(F), 10)).tocsr()
            has = np.asarray(vt.sum(1)).ravel() > 0
            newl = np.asarray(vt.argmax(1)).ravel()
            fill = m & has
            L[fill] = newl[fill]; m &= ~fill
        L[m] = SKIN
    # the frame VOLUME: the cheek surface under each rim is interpolated from the face the front camera sees around
    # it (lens openings, outside the frame); under the rim, everything standing above that surface is the frame
    # (its walls, black/blue all the way down to the crease), everything on it is cheek (never frame colour)
    for p in (FD.GLASSES if VOLUME else []):     # off: painted the boy's cheek blue at the hinge, lines stayed (R18)
        (gx0, gx1, gz0, gz1), fc = FD.GLASSES[p]
        r0, r1, c0, c1 = FD.px(gx0 - 2, gx1 + 2, gz0 - 1, gz1 + 1)
        st = 2                                                      # 20 px/mm
        Dg = D[r0:r1:st, c0:c1:st]
        nr, nc = Dg.shape
        xs = FD.FX0 + (c0 + np.arange(nc) * st + 0.5) / FD.PPM
        zs = FD.FZ1 - (r0 + np.arange(nr) * st + 0.5) / FD.PPM
        XX, ZZ = np.meshgrid(xs, zs)
        org = np.stack([XX.ravel(), np.full(XX.size, -300.0), ZZ.ravel()], 1).astype(np.float32)
        hit = scene.run(org, np.tile(np.array([0, 1, 0], np.float32), (len(org), 1)), output=2)
        pid = hit["primID"].reshape(nr, nc); Y = (-300.0 + hit["tfar"]).reshape(nr, nc)
        ppm = FD.PPM / st
        frm = Dg == fc
        face_ok = (pid >= 0) & ~ndi.binary_dilation(frm, iterations=max(1, int(0.4 * ppm)))
        face_ok &= np.where(pid >= 0, person[np.maximum(pid, 0)] == p, False)
        known = np.where(face_ok, Y, 0.0); w = face_ok.astype(float)
        Yc = np.where(face_ok, Y, np.nan)
        for sg in (0.6, 1.2, 2.4, 4.8):                            # normalised convolution, finer scales win
            num = ndi.gaussian_filter(known, sg * ppm); den = ndi.gaussian_filter(w, sg * ppm)
            est = num / np.maximum(den, 1e-9)
            fillm = np.isnan(Yc) & (den > 0.05)
            Yc[fillm] = est[fillm]
        # region: frame pixels close to the lens openings (rims and bridge; not hinges / temples)
        rr0, cc0, hfull, _ = holes_of(D, p)
        H2 = np.zeros(D.shape, bool); H2[rr0:rr0 + hfull.shape[0], cc0:cc0 + hfull.shape[1]] = hfull
        hg = H2[r0:r1:st, c0:c1:st]
        dist_h = ndi.distance_transform_edt(~hg) / ppm
        region = ndi.binary_dilation(frm, iterations=max(1, int(0.3 * ppm))) & (dist_h <= RIM_MM)
        # faces of p projecting into the region
        cq = np.floor((c[:, 0] - xs[0]) * ppm + 0.5).astype(int); rq = np.floor((zs[0] - c[:, 2]) * ppm + 0.5).astype(int)
        ok = (person == p) & (cq >= 0) & (cq < nc) & (rq >= 0) & (rq < nr) & ~eye
        idx = np.flatnonzero(ok)
        idx = idx[region[rq[idx], cq[idx]]]
        ycheek = Yc[rq[idx], cq[idx]]
        good = ~np.isnan(ycheek)
        idx, ycheek = idx[good], ycheek[good]
        above = c[idx, 1] < ycheek - TOL_MM                    # stands proud of the cheek: frame (walls)
        to_frame = idx[above & np.isin(L[idx], [SKIN, fc])]
        to_cheek = idx[~above & (L[idx] == fc)]
        # never repaint what the front camera sees as designed (the frame front, the visible cheek)
        def vis(ii):
            o = np.stack([c[ii, 0], np.full(len(ii), -300.0), c[ii, 2]], 1).astype(np.float32)
            yh = -300.0 + scene.run(o, np.tile(np.array([0, 1, 0], np.float32), (len(ii), 1)), output=1)["tfar"]
            return np.abs(c[ii, 1] - yh) < 0.15
        to_frame = to_frame[~vis(to_frame)] if len(to_frame) else to_frame
        to_cheek = to_cheek[~vis(to_cheek)] if len(to_cheek) else to_cheek
        nf = to_frame[L[to_frame] != fc]
        L[nf] = fc
        print(f"{NAMES[p]}: frame walls above the cheek -> frame colour {area[nf].sum():.2f} mm2; "
              f"frame colour lying on the cheek -> released {area[to_cheek].sum():.2f} mm2")
        if len(to_cheek):
            m = np.zeros(len(F), bool); m[to_cheek] = True
            for _ in range(60):
                dd = (m[fa] & ~m[fb]) | (m[fb] & ~m[fa])
                if not dd.any():
                    break
                a_ = np.where(m[fa[dd]], fa[dd], fb[dd]); b_ = np.where(m[fa[dd]], fb[dd], fa[dd])
                good_ = (L[b_] != fc) & (person[b_] == p)
                vt = coo_matrix((np.ones(good_.sum()), (a_[good_], L[b_][good_])), shape=(len(F), 10)).tocsr()
                has = np.asarray(vt.sum(1)).ravel() > 0
                newl = np.asarray(vt.argmax(1)).ravel()
                fill = m & has
                L[fill] = newl[fill]; m &= ~fill
            L[m] = SKIN
    chk = frame_depth_check(V, F, L, person, c, area, eye, D, scene, fa, fb)
    if OBJECT:
        frame_object(V, F, L, person, c, area, eye, D, scene, fa, fb, chk)
    np.savez(dst, v=V, f=F.astype(np.int32), l=L.astype(np.uint8), parent=par)
    print("wrote", dst)


def frame_depth_check(V, F, L, person, c, area, eye, D, scene, fa, fb):
    """R20 (owner circles: thin black lines inside grandma's / grandpa's lenses).  The front design's frame is ~0.5 mm
    wider than the real rim at its inner edge, so a strip of CHEEK the front camera sees just past the rim was painted
    frame colour (and locked as visible design).  Rule: where the design says frame, the front camera must hit
    something standing at frame depth; a pixel that sees a surface more than DEPTH_MM behind the front-most frame
    within 0.6 mm is cheek, and the face it sees takes its neighbours' colour."""
    from scipy.sparse import coo_matrix
    out = {}
    for p in FD.GLASSES:
        (gx0, gx1, gz0, gz1), fc = FD.GLASSES[p]
        r0, r1, c0, c1 = FD.px(gx0 - 4, gx1 + 4, gz0 - 3, gz1 + 3)
        rr, cc = np.mgrid[r0:r1, c0:c1]
        frm = D[r0:r1, c0:c1] == fc
        X = FD.FX0 + (cc[frm] + 0.5) / FD.PPM; Z = FD.FZ1 - (rr[frm] + 0.5) / FD.PPM
        org = np.stack([X, np.full(X.size, -300.0), Z], 1).astype(np.float32)
        hit = scene.run(org, np.tile(np.array([0, 1, 0], np.float32), (len(org), 1)), output=2)
        Y = np.full(frm.shape, np.inf); Y[frm] = np.where(hit["primID"] >= 0, -300.0 + hit["tfar"], np.inf)
        P = np.full(frm.shape, -1, np.int64); P[frm] = hit["primID"]
        k = int(0.6 * FD.PPM) * 2 + 1
        front = ndi.minimum_filter(Y, size=k)                      # the front-most frame surface nearby
        cheek = frm & np.isfinite(Y) & ((Y - front) > DEPTH_MM)
        fid = np.unique(P[cheek & (P >= 0)])
        fid = fid[(person[fid] == p) & (L[fid] == fc) & ~eye[fid]]
        print(f"{NAMES[p]}: design frame pixels that see the cheek behind the rim: {cheek.sum() / FD.PPM ** 2:.2f} mm2; "
              f"frame-coloured cheek faces -> neighbours {area[fid].sum():.2f} mm2")
        m = np.zeros(len(F), bool); m[fid] = True
        for _ in range(80):
            dd = (m[fa] & ~m[fb]) | (m[fb] & ~m[fa])
            if not dd.any():
                break
            x_ = np.where(m[fa[dd]], fa[dd], fb[dd]); y_ = np.where(m[fa[dd]], fb[dd], fa[dd])
            good = (L[y_] != fc) & (person[y_] == p)
            vt = coo_matrix((np.ones(good.sum()), (x_[good], L[y_][good])), shape=(len(F), 10)).tocsr()
            has = np.asarray(vt.sum(1)).ravel() > 0
            newl = np.asarray(vt.argmax(1)).ravel()
            fill = m & has
            L[fill] = newl[fill]; m &= ~fill
        L[m] = SKIN
        out[p] = (r0, c0, cheek)
    return out


def frame_object(V, F, L, person, c, area, eye, D, scene, fa, fb, chk=None):
    """The glasses as an OBJECT (R19): a 2-label min-cut on the mesh separates the frame shell from the face.
    seeds: frame = faces the front camera sees on the designed frame; face = faces it sees off the frame (lens
    openings, cheeks, brows, eyes).  Edge cost = length x crease weight, so the cut runs where the frame meets the
    face (concave junctions, nose pads, temples).  The frame object gets frame colour; frame colour on the face that
    the front camera cannot see (the cheek under the rim, seen from any other angle) takes its neighbours' colour."""
    import maxflow
    from scipy.sparse import coo_matrix
    nrm, _ = meshops.face_normals_areas(V, F)
    for p in FD.GLASSES:
        (gx0, gx1, gz0, gz1), fc = FD.GLASSES[p]
        box = (person == p) & (c[:, 0] > gx0 - 4) & (c[:, 0] < gx1 + 4) & (c[:, 2] > gz0 - 3) & (c[:, 2] < gz1 + 3)
        ids = np.flatnonzero(box); pos = -np.ones(len(F), np.int64); pos[ids] = np.arange(len(ids))
        # front rays over the box: which face each pixel sees, and the design there
        r0, r1, c0, c1 = FD.px(gx0 - 4, gx1 + 4, gz0 - 3, gz1 + 3)
        rr, cc = np.mgrid[r0:r1:2, c0:c1:2]; rr, cc = rr.ravel(), cc.ravel()
        X = FD.FX0 + (cc + 0.5) / FD.PPM; Z = FD.FZ1 - (rr + 0.5) / FD.PPM
        org = np.stack([X, np.full(X.size, -300.0), Z], 1).astype(np.float32)
        pid = scene.run(org, np.tile(np.array([0, 1, 0], np.float32), (len(org), 1)), output=1)["primID"]
        frm = D == fc
        core = ndi.binary_erosion(frm, iterations=max(1, int(0.1 * FD.PPM)))
        off = ~ndi.binary_dilation(frm, iterations=int(0.3 * FD.PPM))
        ok = pid >= 0
        seed_f = np.zeros(len(F), bool); seed_n = np.zeros(len(F), bool)
        sf = ok & core[rr, cc]
        if chk is not None and p in chk:                  # design-frame pixels that see the cheek are not frame seeds
            cr0, cc0, chm = chk[p]
            sf &= ~chm[rr - cr0, cc - cc0]
        seed_f[pid[sf]] = True
        sn = ok & off[rr, cc]; seed_n[pid[sn]] = True
        seed_f &= box; seed_n &= box & ~seed_f
        # graph over the box
        e = box[fa] & box[fb]
        a_, b_ = fa[e], fb[e]
        elen = np.linalg.norm(c[a_] - c[b_], axis=1)                     # centroid spacing ~ edge scale
        th = np.arccos(np.clip((nrm[a_] * nrm[b_]).sum(1), -1, 1))
        concave = ((c[b_] - c[a_]) * nrm[a_]).sum(1) > 0
        g = np.where(concave, np.exp(-th / np.deg2rad(12.0)), np.exp(-th / np.deg2rad(30.0)))
        w = elen * g + 1e-6
        n = len(ids)
        G = maxflow.Graph[float](n, len(w))
        nodes = G.add_nodes(n)
        G.add_edges(pos[a_], pos[b_], w, w)
        prior = PRIOR * area[ids]
        src = np.where(seed_f[ids], 1e6, np.where(L[ids] == fc, prior, 0.0))     # source = frame
        snk = np.where(seed_n[ids], 1e6, np.where(L[ids] != fc, prior, 0.0))
        G.add_grid_tedges(nodes, src, snk)
        G.maxflow()
        is_frame = np.zeros(len(F), bool); is_frame[ids] = ~G.get_grid_segments(nodes)   # source side = frame
        # frame object -> frame colour (never the eye drawing); hidden frame colour on the face -> neighbours
        to_f = np.flatnonzero(is_frame & (L != fc) & ~eye)
        vis = np.zeros(len(F), bool); vis[pid[ok]] = True
        rel = np.flatnonzero(box & ~is_frame & (L == fc) & ~vis & ~eye)
        if fc == 1:                       # black frames: only near the frame (brows, lashes and hair are black too)
            near = ndi.binary_dilation(frm, iterations=int(0.8 * FD.PPM))
            cq = ((c[rel, 0] - FD.FX0) * FD.PPM).astype(int); rq = ((FD.FZ1 - c[rel, 2]) * FD.PPM).astype(int)
            rel = rel[near[rq, cq]]
        print(f"{NAMES[p]}: frame object {area[is_frame].sum():.1f} mm2 (seeds {seed_f.sum()} frame / "
              f"{seed_n.sum()} face); -> frame colour {area[to_f].sum():.2f} mm2; hidden frame colour on the face "
              f"-> neighbours {area[rel].sum():.2f} mm2")
        L[to_f] = fc
        m = np.zeros(len(F), bool); m[rel] = True
        for _ in range(80):
            dd = (m[fa] & ~m[fb]) | (m[fb] & ~m[fa])
            if not dd.any():
                break
            x_ = np.where(m[fa[dd]], fa[dd], fb[dd]); y_ = np.where(m[fa[dd]], fb[dd], fa[dd])
            good = (L[y_] != fc) & (person[y_] == p)
            vt = coo_matrix((np.ones(good.sum()), (x_[good], L[y_][good])), shape=(len(F), 10)).tocsr()
            has = np.asarray(vt.sum(1)).ravel() > 0
            newl = np.asarray(vt.argmax(1)).ravel()
            fill = m & has
            L[fill] = newl[fill]; m &= ~fill
        L[m] = SKIN
        np.save(H / "views" / f"frame_object_{NAMES[p]}.npy", np.flatnonzero(is_frame))


if __name__ == "__main__":
    main()
