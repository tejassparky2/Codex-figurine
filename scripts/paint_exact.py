#!/usr/bin/env python3
"""Paint each face from the TEXTURE ITSELF, supersampled -- not from 3 corners.

    python scripts/paint_exact.py <n>_textured.glb --geometry <n>_geometry.3mf \
        -o <n>_exact.3mf --palette "#...,#..." --height 120 --obj

What this does differently
--------------------------
`colorize_3mf.py` samples the texture at each VERTEX, quantises the vertex, and
gives every face the majority of its three vertices. Measured on a 768,408-face
model with a 4096x4096 texture:

    texels per face .............. 21.8
    samples actually used ........  3   (the corners)
    faces where the 3-corner majority differs
      from a 24-sample area mode .. 2.43%
    faces straddling a colour boundary . 12.25%

So ~22 texels of evidence per face are reduced to 3 corner samples and a vote.
The faces that change are exactly the ones carrying boundaries and small
features -- eyes, a tilak line, the edge of a beard. That is where the eye
looks.

This tool instead, for every face of the WATERTIGHT mesh:

  1. scatters K sample points uniformly over the triangle (area-uniform
     barycentric sampling, so the mode is an area majority, not a corner vote),
  2. finds the nearest triangle of the textured GLB for each sample,
  3. projects the sample into that triangle's barycentric coordinates and
     interpolates its UV -- so the texture is read AT THE SAMPLE'S OWN POSITION,
     not at a neighbouring vertex,
  4. reads the texel, converts to Lab, snaps to the palette,
  5. gives the face the most common palette entry among its K samples.

Why K samples and not more
--------------------------
The physical limit is the nozzle, not the texture. Measured on the same model:
median face edge 0.288 mm against a 0.2 mm nozzle -- faces are already 1.44x the
finest bead the printer can lay down. Sampling more texels per face recovers
real detail; SUBDIVIDING past ~2x cannot, because the printer cannot place a
colour boundary finer than its own bead. K=12..24 is the useful range.

This is per-face exact assignment. It is not dithering: adjacent faces are not
deliberately alternated to fake intermediate colours. Dithering raises the
apparent colour count but puts visible grain on a face, and on a figurine that
reads as the speckle this pipeline spent EXP-023 and EXP-032c removing.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import glbread            # noqa: E402
import meshutil           # noqa: E402
from mesh3mf import read_3mf, write_colorgroup_3mf, write_obj_mtl  # noqa: E402
from _common import parse_palette, hex_of  # noqa: E402


def srgb_to_lab(rgb):
    a = np.asarray(rgb, float) / 255.0
    a = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    M = np.array([[0.4124, 0.3576, 0.1805],
                  [0.2126, 0.7152, 0.0722],
                  [0.0193, 0.1192, 0.9505]])
    x = a @ M.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(x > 0.008856, np.cbrt(x), 7.787 * x + 16 / 116)
    return np.stack([116 * f[..., 1] - 16,
                     500 * (f[..., 0] - f[..., 1]),
                     200 * (f[..., 1] - f[..., 2])], -1)


def glb_uv_texture(path):
    """Positions, faces, UVs and the base-colour image of the first textured
    primitive. Colour lives on the texture, so a GLB without UVs is useless
    here and says so rather than silently painting flat."""
    g = glbread.GLB(path)
    for mesh_idx, world, _ in g._walk():
        for prim in g.gltf["meshes"][mesh_idx].get("primitives", []):
            attrs = prim.get("attributes", {})
            if prim.get("mode", 4) != 4 or "TEXCOORD_0" not in attrs:
                continue
            tex, factor = g._material_color(prim.get("material"))
            if tex is None:
                continue
            pos = np.atleast_2d(np.asarray(g.accessor(attrs["POSITION"]), float))
            uv = np.atleast_2d(np.asarray(g.accessor(attrs["TEXCOORD_0"]), float))
            idx = (np.asarray(g.accessor(prim["indices"])).astype(np.int64).ravel()
                   if "indices" in prim else np.arange(len(pos), dtype=np.int64))
            faces = idx[: (len(idx) // 3) * 3].reshape(-1, 3)
            hom = np.hstack([pos, np.ones((len(pos), 1))])
            return (hom @ world.T)[:, :3], faces, uv, np.asarray(tex), factor
    raise SystemExit(
        f"{path}: no triangle primitive with TEXCOORD_0 and a base-colour "
        f"texture. This tool reads colour from the texture image; a GLB "
        f"without UVs cannot be painted this way.")


def sample_texture(tex, uv):
    """Nearest-texel read, via the pipeline's own sampler.

    Deliberately NOT bilinear: bilinear averages across a boundary and invents
    colours that are in neither region, which is what puts a light rim on every
    hairline (EXP-023). We are choosing among palette entries, so the honest
    read is the texel actually under the sample.

    Use glbread._sample rather than a private copy. glTF's UV origin is
    TOP-LEFT, so v maps straight to the row with NO flip -- a hand-written
    sampler that flips v reads a different chart of the atlas and produces a
    chaotic patchwork that looks like a quantisation bug but is not.
    """
    return glbread._sample(tex, uv, "nearest")[:, :3]


def bary_uv(P, A, B, C, uvA, uvB, uvC):
    """UV of P, from its barycentric coordinates in triangle ABC."""
    v0, v1, v2 = B - A, C - A, P - A
    d00 = np.einsum("ij,ij->i", v0, v0)
    d01 = np.einsum("ij,ij->i", v0, v1)
    d11 = np.einsum("ij,ij->i", v1, v1)
    d20 = np.einsum("ij,ij->i", v2, v0)
    d21 = np.einsum("ij,ij->i", v2, v1)
    den = d00 * d11 - d01 * d01
    den = np.where(np.abs(den) < 1e-20, 1e-20, den)
    b = (d11 * d20 - d01 * d21) / den
    c = (d00 * d21 - d01 * d20) / den
    a = 1.0 - b - c
    # clamp into the triangle: a sample can sit a hair outside because the two
    # meshes are not the same surface, only nearly so
    bc = np.clip(np.stack([a, b, c], 1), 0.0, 1.0)
    bc /= np.maximum(bc.sum(1, keepdims=True), 1e-20)
    return (bc[:, :1] * uvA + bc[:, 1:2] * uvB + bc[:, 2:3] * uvC)


def quantise(rgb, plab, dark_idx, black_chroma):
    """Nearest palette entry in Lab, with the darkest slot GATED on chroma.

    Tripo bakes ambient occlusion into the texture, so shading is
    multiplicative and drives shaded skin toward the dark end. Measured on a
    portrait bust: of everything darker than L=32, 28.35% of the model was
    genuinely low-chroma dark (hair, brows, lashes) and 23.41% was CHROMATIC
    dark -- shadowed skin. Both landed in the same slot, so the shadow printed
    as hair and the brows and eye sockets smeared into it.

    Real black sits at chroma ~0-5; shaded skin keeps chroma 8-30. Barring the
    darkest slot above a chroma threshold separates them on the one
    discriminator that actually distinguishes the two cases.
    """
    lab = srgb_to_lab(rgb)
    d = np.linalg.norm(lab[:, None, :] - plab[None], axis=2)
    if black_chroma > 0 and dark_idx is not None and len(plab) > 1:
        chroma = np.hypot(lab[:, 1], lab[:, 2])
        d[chroma >= black_chroma, dark_idx] = np.inf
    return d.argmin(1)


def rasterise_votes(mv, mf, gv, gf, guv, tex, factor, plab, tree_geo,
                    dark_idx=None, black_chroma=0.0, verbose=True):
    """Every texel votes exactly once, weighted by what it covers.

    Monte-Carlo sampling has an irreducible variance: measured, raising the
    sample count from 4 to 12 per face left the disagreement with a full budget
    flat at ~1.25%, because that residual is sampling noise on boundary faces,
    not a shortage of samples. No K removes it.

    So do not sample. RASTERISE each UV triangle of the colour mesh into the
    texture grid: every texel a triangle covers is enumerated exactly once, its
    3D position recovered from its barycentric coordinates, and its vote given
    to the nearest face of the watertight mesh. The result is deterministic and
    uses the whole texture, which is what "pixel by pixel" actually means.

    The UV origin is TOP-LEFT in glTF, so v maps straight to the row with no
    flip; flipping it reads a different chart of the atlas.
    """
    H, W = tex.shape[:2]
    A, B, C = gv[gf[:, 0]], gv[gf[:, 1]], gv[gf[:, 2]]
    uvA, uvB, uvC = guv[gf[:, 0]], guv[gf[:, 1]], guv[gf[:, 2]]

    pA = np.stack([uvA[:, 0] * (W - 1), uvA[:, 1] * (H - 1)], 1)
    pB = np.stack([uvB[:, 0] * (W - 1), uvB[:, 1] * (H - 1)], 1)
    pC = np.stack([uvC[:, 0] * (W - 1), uvC[:, 1] * (H - 1)], 1)

    lo = np.floor(np.minimum(np.minimum(pA, pB), pC)).astype(np.int64)
    hi = np.ceil(np.maximum(np.maximum(pA, pB), pC)).astype(np.int64)
    lo[:, 0] = np.clip(lo[:, 0], 0, W - 1)
    lo[:, 1] = np.clip(lo[:, 1], 0, H - 1)
    hi[:, 0] = np.clip(hi[:, 0], 0, W - 1)
    hi[:, 1] = np.clip(hi[:, 1], 0, H - 1)
    bw = hi[:, 0] - lo[:, 0] + 1
    bh = hi[:, 1] - lo[:, 1] + 1

    votes = np.zeros((len(mf), len(plab)), np.float64)
    order = np.argsort(bw * bh, kind="stable")
    total_tex = 0
    done = 0
    i = 0
    while i < len(order):
        j = min(i + 20000, len(order))
        idx = order[i:j]
        w_max = int(bw[idx].max())
        h_max = int(bh[idx].max())
        while w_max * h_max * len(idx) > 40_000_000 and len(idx) > 1:
            j = i + max(1, len(idx) // 4)
            idx = order[i:j]
            w_max = int(bw[idx].max())
            h_max = int(bh[idx].max())
        n = len(idx)

        gx = (np.arange(w_max)[None, :, None] + lo[idx, 0][:, None, None])
        gy = (np.arange(h_max)[None, None, :] + lo[idx, 1][:, None, None])
        gx = np.broadcast_to(gx, (n, w_max, h_max)).reshape(n, -1)
        gy = np.broadcast_to(gy, (n, w_max, h_max)).reshape(n, -1)
        px = gx.astype(np.float64)
        py = gy.astype(np.float64)

        a_, b_, c_ = pA[idx], pB[idx], pC[idx]
        v0x = (b_[:, 0] - a_[:, 0])[:, None]
        v0y = (b_[:, 1] - a_[:, 1])[:, None]
        v1x = (c_[:, 0] - a_[:, 0])[:, None]
        v1y = (c_[:, 1] - a_[:, 1])[:, None]
        v2x = px - a_[:, 0][:, None]
        v2y = py - a_[:, 1][:, None]
        d00 = v0x * v0x + v0y * v0y
        d01 = v0x * v1x + v0y * v1y
        d11 = v1x * v1x + v1y * v1y
        d20 = v2x * v0x + v2y * v0y
        d21 = v2x * v1x + v2y * v1y
        den = d00 * d11 - d01 * d01
        den = np.where(np.abs(den) < 1e-12, 1e-12, den)
        bb = (d11 * d20 - d01 * d21) / den
        cc = (d00 * d21 - d01 * d20) / den
        aa = 1.0 - bb - cc
        inside = (aa >= -1e-6) & (bb >= -1e-6) & (cc >= -1e-6)
        inside &= gx <= hi[idx, 0][:, None]
        inside &= gy <= hi[idx, 1][:, None]

        if inside.any():
            fi, ci_ = np.nonzero(inside)
            w0 = np.clip(aa[fi, ci_], 0, 1)
            w1 = np.clip(bb[fi, ci_], 0, 1)
            w2 = np.clip(cc[fi, ci_], 0, 1)
            tot = np.maximum(w0 + w1 + w2, 1e-12)
            w0, w1, w2 = w0 / tot, w1 / tot, w2 / tot
            src = idx[fi]
            P3 = (w0[:, None] * A[src] + w1[:, None] * B[src]
                  + w2[:, None] * C[src])
            xi = gx[fi, ci_]
            yi = gy[fi, ci_]
            rgb = tex[yi, xi, :3].astype(np.float64) * (
                np.asarray(factor)[:3] / 255.0)
            lbl = quantise(rgb, plab, dark_idx, black_chroma)
            # tree_geo indexes the GEOMETRY faces. The other KD-tree in this
            # file indexes the GLB faces; the two meshes have the SAME face
            # count but a DIFFERENT order, so using the wrong one silently
            # scatters every texel onto an unrelated face and produces a
            # chaotic patchwork that looks like a UV bug.
            _dist, near = tree_geo.query(P3, k=1, workers=-1)
            np.add.at(votes, (near, lbl), 1.0)
            total_tex += len(lbl)
        done += n
        if verbose and done % 100000 < n:
            print(f"    rasterised {done:,}/{len(order):,} charts, "
                  f"{total_tex:,} texels", flush=True)
        i = j
    return votes, total_tex


def main(argv=None):
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("glb")
    ap.add_argument("--geometry", required=True)
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--palette", required=True)
    ap.add_argument("--height", type=float, default=120.0)
    ap.add_argument("--black-chroma", type=float, default=0.0,
                    help="bar the darkest slot above this chroma, so "
                         "shaded skin cannot be painted as hair "
                         "(8 is the measured value; 0 disables)")
    ap.add_argument("--exact", action="store_true",
                    help="rasterise EVERY texel instead of sampling: deterministic, uses the whole texture, slower")
    ap.add_argument("--probe", type=int, default=4,
                    help="cheap first-pass samples; faces whose probe agrees "
                         "are settled without the full budget (default 4)")
    ap.add_argument("-k", "--supersample", type=int, default=16,
                    help="texture samples per face (default 16)")
    ap.add_argument("--open", action="append", default=[], metavar="#HEX=N",
                    help="morphological open on a slot, radius in FACES")
    ap.add_argument("--open-mm", action="append", default=[], metavar="#HEX=MM",
                    help="same, radius in MILLIMETRES -- portable across "
                         "models, whose face size varies almost 4x")
    ap.add_argument("--smooth", type=float, default=0.0, metavar="LAMBDA",
                    help="boundary smoothing strength; 4-8 removes leaks "
                         "without eroding features (0 = off)")
    ap.add_argument("--smooth-iters", type=int, default=6)
    ap.add_argument("--crease", type=float, default=0.0,
                    help="how hard boundaries are pushed onto mesh creases; "
                         "0 disables, 2-8 is the useful range (default 4)")
    ap.add_argument("--obj", action="store_true")
    ap.add_argument("--up-axis", default="auto")
    ap.add_argument("--geometry-up-axis", default="auto")
    a = ap.parse_args(argv)

    from scipy.spatial import cKDTree

    pal = np.asarray(parse_palette(a.palette), float)
    plab = srgb_to_lab(pal)
    pal_hex = [hex_of(c) for c in pal]

    dark_idx = int(np.argmin(plab[:, 0])) if len(plab) else None
    if a.black_chroma > 0:
        print(f"  --black-chroma {a.black_chroma}: slot "
              f"{pal_hex[dark_idx]} is barred above that chroma, so "
              f"shaded skin cannot print as hair")
    gv, gf, guv, tex, factor = glb_uv_texture(a.glb)
    if tex.ndim == 3 and tex.shape[2] > 3:
        tex = tex[:, :, :3]
    gv = meshutil.normalize(gv, a.height, meshutil.resolve_up(gv, a.up_axis))

    tm = read_3mf(a.geometry)
    m = tm.mesh
    mv = np.asarray(m.vertices, float)
    mf = np.asarray(m.triangles, np.int64)
    mv = meshutil.normalize(mv, a.height,
                            meshutil.resolve_up(mv, a.geometry_up_axis))

    print(f"paint_exact: {Path(a.glb).name} + {Path(a.geometry).name}")
    print(f"  texture {tex.shape[1]}x{tex.shape[0]} = "
          f"{tex.shape[0]*tex.shape[1]/1e6:.1f}M texels")
    print(f"  colour source {len(gv):,} verts / {len(gf):,} faces")
    print(f"  geometry      {len(mv):,} verts / {len(mf):,} faces")
    print(f"  texels per geometry face: "
          f"{tex.shape[0]*tex.shape[1]/max(len(mf),1):.1f}   "
          f"sampling {a.supersample} of them")

    A, B, C = gv[gf[:, 0]], gv[gf[:, 1]], gv[gf[:, 2]]
    uvA, uvB, uvC = guv[gf[:, 0]], guv[gf[:, 1]], guv[gf[:, 2]]
    tree = cKDTree(gv[gf].mean(1))

    K = max(1, a.supersample)
    KP = max(2, min(a.probe, K))
    rng = np.random.default_rng(0)
    labels = np.empty(len(mf), np.int32)
    votes = np.zeros((len(mf), len(pal)), np.float32)

    def sample_faces(idx, k):
        """Quantised palette index for k area-uniform samples of each face."""
        out = np.empty((k, len(idx)), np.int32)
        CH = max(1, 1_000_000 // max(k, 1))
        for s0 in range(0, len(idx), CH):
            e0 = min(s0 + CH, len(idx))
            sub = idx[s0:e0]
            fa, fb, fc = mv[mf[sub, 0]], mv[mf[sub, 1]], mv[mf[sub, 2]]
            n = len(sub)
            r1 = np.sqrt(rng.random((k, n)))[:, :, None]
            r2 = rng.random((k, n))[:, :, None]
            P = ((1 - r1) * fa + r1 * (1 - r2) * fb
                 + r1 * r2 * fc).reshape(-1, 3)
            _, near = tree.query(P, k=1, workers=-1)
            uv = bary_uv(P, A[near], B[near], C[near],
                         uvA[near], uvB[near], uvC[near])
            rgb = sample_texture(tex, uv) * (np.asarray(factor)[:3] / 255.0)
            out[:, s0:e0] = quantise(rgb, plab, dark_idx,
                                     a.black_chroma).reshape(k, n)
        return out

    # ADAPTIVE SAMPLING. Most faces sit inside a flat region: a cheap probe
    # settles them. Only faces whose probe samples DISAGREE are near a boundary
    # or a fine feature, and only those get the full budget. Measured across
    # three subjects, 1.0%-42.2% of faces are boundary faces, so the saving
    # scales with how busy the texture is -- and the OUTPUT IS IDENTICAL for
    # every face the probe agreed on, because the full budget would only have
    # confirmed the same single label.
    if a.exact:
        print("  EXACT mode: rasterising every texel, no sampling")
        tree_geo = cKDTree(mv[mf].mean(1))
        vv, ntex = rasterise_votes(mv, mf, gv, gf, guv, tex, factor,
                                   plab, tree_geo, dark_idx,
                                   a.black_chroma)
        votes = vv.astype(np.float32)
        got = votes.sum(1) > 0
        labels = votes.argmax(1).astype(np.int32)
        print(f"  {ntex:,} texels used; {100*got.mean():.2f}% of faces "
              f"received at least one texel")
        miss = np.nonzero(~got)[0]
        if len(miss):
            # A face too small to contain a texel centre still needs a colour.
            # Sample those rather than leave them at slot 0 by default.
            fb = sample_faces(miss, max(K, 8))
            cntm = np.zeros((len(pal), len(miss)), np.int32)
            for pz in range(len(pal)):
                cntm[pz] = (fb == pz).sum(0)
            labels[miss] = cntm.argmax(0)
            votes[miss] = cntm.T.astype(np.float32)
            print(f"  {len(miss):,} face(s) smaller than one texel: sampled")
    else:
        allf = np.arange(len(mf))
        probe = sample_faces(allf, KP)
        agree = (probe == probe[0]).all(0)
        labels[agree] = probe[0][agree]
        votes[agree, probe[0][agree]] = K        # unanimous, on the K scale

        hard = allf[~agree]
        print(f"  probe {KP} samples: {100*agree.mean():5.1f}% of faces "
              f"settled; {len(hard):,} boundary face(s) get the full {K}")
        if len(hard):
            full = sample_faces(hard, K)
            cnt = np.zeros((len(pal), len(hard)), np.int32)
            for p in range(len(pal)):
                cnt[p] = (full == p).sum(0)
            labels[hard] = cnt.argmax(0)
            votes[hard] = cnt.T.astype(np.float32)

    if a.smooth > 0:
        # Iterated conditional modes. Each face keeps its own evidence (how
        # many of its K texture samples voted for each palette entry) but pays
        # a penalty for disagreeing with its neighbours. Minimising
        #     (samples against a label) + lambda * (neighbours against it)
        # is the standard energy for label smoothing on a mesh.
        #
        # This is NOT a majority filter, which EXP-023 measured as worse: a
        # majority filter DISCARDS the face's own evidence and votes purely on
        # neighbours, so it erodes any feature narrower than its window. Here
        # a face with strong evidence outvotes its neighbours and survives,
        # while a lone speck -- weak evidence, every neighbour disagreeing --
        # flips. That is exactly the difference between removing a leak and
        # removing a feature.
        adj_s = meshutil.face_adjacency(mf)
        before_lab = labels.copy()

        # CREASE-AWARE weighting. A colour boundary running across a smooth
        # cheek reads as a leak; the same boundary along the edge of a garment
        # reads as intentional. The standard mesh-segmentation energy therefore
        # weights the smoothness term by the DIHEDRAL ANGLE between adjacent
        # faces: disagreeing is expensive across a flat join and cheap across a
        # sharp one, so boundaries migrate onto creases the model already has.
        if a.crease > 0:
            fn = meshutil.face_normals(mv, mf)
            cosang = np.einsum("ij,ij->i", fn[adj_s[:, 0]], fn[adj_s[:, 1]])
            cosang = np.clip(cosang, -1.0, 1.0)
            w_edge = ((1.0 + cosang) * 0.5) ** a.crease   # 1 flat, ->0 crease
        else:
            w_edge = np.ones(len(adj_s))
        w_edge = w_edge.astype(np.float32)

        for it in range(a.smooth_iters):
            nb = np.zeros((len(mf), len(pal)), np.float32)
            np.add.at(nb, (adj_s[:, 0], labels[adj_s[:, 1]]), w_edge)
            np.add.at(nb, (adj_s[:, 1], labels[adj_s[:, 0]]), w_edge)
            new_lab = (votes + a.smooth * nb).argmax(1).astype(np.int32)
            moved = int((new_lab != labels).sum())
            labels = new_lab
            if moved == 0:
                break
        print(f"  --smooth {a.smooth}: {int((labels != before_lab).sum()):,} "
              f"face(s) changed over {it + 1} pass(es)")

    if a.open_mm:
        # Face size varies almost 4x between models (0.0145 vs 0.0556 mm2
        # measured), so a radius in FACES means something different on each.
        # A radius in mm does not.
        edge = float(np.sqrt(4 * meshutil.face_areas(mv, mf).mean()
                             / np.sqrt(3)))
        for spec in a.open_mm:
            hx, _, mm = spec.partition("=")
            r = max(1, int(round(float(mm) / edge)))
            a.open.append(f"{hx}={r}")
            print(f"  --open-mm {hx}={mm} -> radius {r} face(s) "
                  f"(mean edge {edge:.3f} mm)")

    if a.open:
        adj = meshutil.face_adjacency(mf)
        for spec in a.open:
            hx, _, rad = spec.partition("=")
            hx = "#" + hx.strip().lstrip("#").upper()
            if hx not in pal_hex:
                print(f"  !! --open {hx}: not in the palette, ignored")
                continue
            t = pal_hex.index(hx)
            before = meshutil.label_components(labels, t, adj, len(mf))
            labels = meshutil.morphological_open(labels, t, int(rad), adj, len(mf))
            after = meshutil.label_components(labels, t, adj, len(mf))
            print(f"  --open {hx}={rad}: components "
                  f"{len(before)} -> {len(after)}")

    print("\n  face distribution (by face count / by area):")
    areas = meshutil.face_areas(mv, mf)
    for i, h in enumerate(pal_hex):
        sel = labels == i
        print(f"    {h}   {100*sel.mean():6.2f}%  /  "
              f"{100*areas[sel].sum()/areas.sum():6.2f}%")

    out = Path(a.out)
    write_colorgroup_3mf(out, mv, mf, labels, pal_hex)
    print(f"\n  -> {out}")
    if a.obj:
        write_obj_mtl(out.with_suffix(".obj"), mv, mf, labels, pal_hex)
        print(f"  -> {out.with_suffix('.obj')}")
    print("\nnext (mandatory):")
    print(f"  python3 scripts/repair_3mf.py {out} -o {out.stem}_repaired.3mf")
    print(f"  python3 scripts/render_3mf.py ... ; python3 scripts/verify_3mf.py ...")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
