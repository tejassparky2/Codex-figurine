"""Crease-snapped colouring: colour boundaries that follow the SCULPT, not the texture's blur.

Why (2026-11-18, two leak types seen in another session's Codex-workflow output):
  * fingers against a black shirt and a glasses frame against a face came out ragged / bled,
    because each triangle was coloured from its own texture sample and the texture is soft there;
  * where the real boundary is a fold in the surface (finger meets shirt, frame meets skin) the
    sculpt already says where the edge is. A graph cut that makes cutting nearly FREE along
    CONCAVE creases and EXPENSIVE across smooth surface snaps the boundary onto that fold.

Pipeline (library + CLI):
  1. face colour  = mean of the texture at the centroid and 3 inner points of each triangle (UV space)
  2. unary        = area * min(dE76(face, palette_k)^2 / s^2, cap)  (soft, so blur votes weakly)
  3. pairwise     = lam * edge_len * crease(angle, concave) * contrast(dE between the two faces)
                    concave folds -> exp(-(ang/theta_c)^2) ~ 0 ; smooth -> 1 ; convex -> exp(-(ang/theta_v)^2)
  4. alpha-expansion with PyMaxflow (same construction as projects/maroon_paint.py)
  5. islands smaller than --min-island mm^2 merged into the neighbour they share most edge with
Output: npz with v, f (welded, z-up, scaled), rgb (per face), labels.

python scripts/crease_snap.py model.glb out.npz --palette "#FFFFFF,#17254F,..." --height 150 [--up y]
"""
import argparse, sys, numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import glbread, meshutil


def srgb_to_lab(rgb):
    c = np.asarray(rgb, float) / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    M = np.array([[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750], [0.0193339, 0.1191920, 0.9503041]])
    xyz = c @ M.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 216 / 24389, np.cbrt(xyz), (24389 / 27 * xyz + 16) / 116)
    return np.stack([116 * f[:, 1] - 16, 500 * (f[:, 0] - f[:, 1]), 200 * (f[:, 1] - f[:, 2])], 1)


def load_face_colours(path):
    """(v, f, face_rgb) in GLB world space; colour averaged over 4 points inside each triangle."""
    g = glbread.GLB(path); V, F, C = [], [], []; off = 0
    W = np.array([[1/3, 1/3, 1/3], [2/3, 1/6, 1/6], [1/6, 2/3, 1/6], [1/6, 1/6, 2/3]])
    for mesh_idx, world, _ in g._walk():
        for prim in g.gltf["meshes"][mesh_idx].get("primitives", []):
            a = prim["attributes"]
            if prim.get("mode", 4) != 4 or "POSITION" not in a: continue
            pos = np.atleast_2d(np.asarray(g.accessor(a["POSITION"]), float)); n = len(pos)
            idx = np.asarray(g.accessor(prim["indices"])).astype(np.int64).ravel() if "indices" in prim else np.arange(n)
            fc = idx[: len(idx) // 3 * 3].reshape(-1, 3)
            pw = (np.hstack([pos, np.ones((n, 1))]) @ world.T)[:, :3]
            tex, factor = g._material_color(prim.get("material"))
            if tex is not None and "TEXCOORD_0" in a:
                uv = np.atleast_2d(np.asarray(g.accessor(a["TEXCOORD_0"]), float))[fc]          # (m,3,2)
                s = sum(glbread._sample(tex, np.einsum('j,mjk->mk', w, uv)) for w in W) / len(W)
                col = s * (factor / 255.0)
            else:
                col = np.tile(factor, (len(fc), 1))
            V.append(pw); F.append(fc + off); C.append(col); off += n
    return np.vstack(V), np.vstack(F), np.clip(np.vstack(C), 0, 255)


def adjacency(v, f):
    import trimesh
    m = trimesh.Trimesh(v, f, process=False)
    ei, ej = m.face_adjacency.T
    ae = m.face_adjacency_edges
    elen = np.linalg.norm(v[ae[:, 0]] - v[ae[:, 1]], axis=1)
    ang = np.degrees(m.face_adjacency_angles)
    convex = m.face_adjacency_convex
    return ei, ej, elen, ang, convex, ae


def crease_weights(ang, convex, theta_c=14.0, theta_v=40.0):
    """1 on smooth surface, ~0 along concave folds, softer drop on convex ridges."""
    return np.where(convex, np.exp(-(ang / theta_v) ** 2), np.exp(-(ang / theta_c) ** 2))


def alpha_expansion(U, ei, ej, weight, init, iters=4, log=print):
    import maxflow
    n, K = U.shape; cur = init.copy()
    for it in range(iters):
        changed = 0
        for al in range(K):
            li, lj = cur[ei], cur[ej]
            e00 = weight * (li != lj); e01 = weight * (li != al); e10 = weight * (lj != al)
            edge = (e01 + e10 - e00) / 2
            lin = U[:, al] - U[np.arange(n), cur]
            np.add.at(lin, ei, e10 - e00 - edge); np.add.at(lin, ej, e01 - e00 - edge)
            g = maxflow.Graph[float](n, len(ei)); g.add_nodes(n)
            g.add_edges(ei, ej, np.maximum(edge, 0), np.maximum(edge, 0))
            g.add_grid_tedges(np.arange(n), np.maximum(lin, 0), np.maximum(-lin, 0)); g.maxflow()
            new = np.where(g.get_grid_segments(np.arange(n)), al, cur)
            changed += int((new != cur).sum()); cur = new
        log('  alpha-expansion pass %d: %d faces changed' % (it + 1, changed))
        if changed == 0: break
    return cur


def merge_islands(lab, ei, ej, elen, area, min_area, log=print):
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    n = len(lab); total = 0
    for _ in range(4):
        same = lab[ei] == lab[ej]
        G = coo_matrix((np.ones(same.sum()), (ei[same], ej[same])), shape=(n, n))
        nc, cid = connected_components(G, directed=False)
        carea = np.bincount(cid, area, nc)
        small = carea[cid] < min_area
        cross = ~same & (small[ei] | small[ej])
        if not cross.any(): break
        K = lab.max() + 1
        # border length from each small component to each label
        B = np.zeros((nc, K))
        for a, b in ((ei, ej), (ej, ei)):
            m = cross & small[a]
            np.add.at(B, (cid[a[m]], lab[b[m]]), elen[m])
        tgt = B.argmax(1); fix = small & (B[cid].sum(1) > 0)
        k = int((lab[fix] != tgt[cid[fix]]).sum()); lab = lab.copy(); lab[fix] = tgt[cid[fix]]; total += k
        if k == 0: break
    log('  islands < %.2f mm2 merged: %d faces' % (min_area, total))
    return lab


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('glb'); ap.add_argument('out')
    ap.add_argument('--palette', required=True, help='comma-separated #RRGGBB, order = label ids')
    ap.add_argument('--height', type=float, default=150.0)
    ap.add_argument('--up', default='auto', help='x|y|z|auto (GLB is usually y-up)')
    ap.add_argument('--lam', type=float, default=1.2, help='boundary cost per mm of edge on smooth surface')
    ap.add_argument('--theta-c', type=float, default=14.0, help='concave fold angle (deg) at which cutting becomes ~free')
    ap.add_argument('--theta-v', type=float, default=40.0)
    ap.add_argument('--sigma', type=float, default=18.0, help='dE76 scale for the unary')
    ap.add_argument('--contrast', type=float, default=25.0, help='dE between neighbours that halves boundary cost')
    ap.add_argument('--min-island', type=float, default=0.75)
    ap.add_argument('--no-crease', action='store_true', help='baseline: ignore fold direction (A/B experiments)')
    a = ap.parse_args()
    pal = np.array([[int(h.strip().lstrip('#')[i:i + 2], 16) for i in (0, 2, 4)] for h in a.palette.split(',')], float)
    v, f, rgb = load_face_colours(a.glb)
    print('loaded %d verts %d faces' % (len(v), len(f)))
    # weld (Tripo splits at UV seams) and normalise to z-up mm
    vw, fw, _ = meshutil.weld(v, f)
    vw = meshutil.normalize(vw, a.height, meshutil.resolve_up(vw, a.up))
    area = meshutil.face_areas(vw, fw)
    ei, ej, elen, ang, convex, _ = adjacency(vw, fw)
    print('welded %d verts; %d adjacent pairs; concave folds >20deg: %d' % (len(vw), len(ei), int(((~convex) & (ang > 20)).sum())))
    L = srgb_to_lab(rgb); P = srgb_to_lab(pal)
    d2 = ((L[:, None, :] - P[None]) ** 2).sum(-1)
    U = area[:, None] * np.minimum(d2 / a.sigma ** 2, 9.0)
    U -= U.min(1, keepdims=True)
    init = d2.argmin(1)
    dE = np.linalg.norm(L[ei] - L[ej], axis=1)
    contrast = 0.35 + 0.65 * np.exp(-(dE / a.contrast) ** 2)
    crease = np.ones_like(ang) if a.no_crease else crease_weights(ang, convex, a.theta_c, a.theta_v)
    weight = a.lam * elen * crease * contrast
    lab = alpha_expansion(U, ei, ej, weight, init)
    lab = merge_islands(lab, ei, ej, elen, area, a.min_island)
    np.savez_compressed(a.out, v=vw, f=fw, rgb=rgb.astype(np.uint8), labels=lab.astype(np.int32), init=init.astype(np.int32), palette=pal)
    dist = np.bincount(lab, area, len(pal)) / area.sum() * 100
    print('wrote', a.out, ' area %:', ' '.join('%s %.1f' % (h.strip(), p) for h, p in zip(a.palette.split(','), dist)))


if __name__ == '__main__':
    main()


def patch_majority(lab, ei, ej, ang, convex, area, fold_deg=25.0, max_area=30.0, min_purity=0.0, log=print):
    """Experiment C (2026-11-18): split the surface into patches bounded by CONCAVE folds; every closed patch
    smaller than max_area mm^2 (beads, buttons, rings, bindi bumps, earrings) gets ONE colour: its area majority.
    Texture noise inside a solid part cannot survive this; large patches (faces, torsos) are left untouched."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    n = len(lab); keep = ~((~convex) & (ang > fold_deg))
    G = coo_matrix((np.ones(keep.sum()), (ei[keep], ej[keep])), shape=(n, n))
    nc, pid = connected_components(G, directed=False)
    parea = np.bincount(pid, area, nc)
    K = lab.max() + 1
    M = np.zeros((nc, K)); np.add.at(M, (pid, lab), area)
    maj = M.argmax(1); purity = M.max(1) / np.maximum(parea, 1e-12)
    sel = (parea[pid] < max_area) & (purity[pid] >= min_purity)
    new = lab.copy(); new[sel] = maj[pid[sel]]
    log('  patch majority: %d patches < %.0f mm2, %d faces recoloured' % (int((parea < max_area).sum()), max_area, int((new != lab).sum())))
    return new, pid, parea
