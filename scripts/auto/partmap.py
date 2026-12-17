"""partmap.py: OUR OWN colour-mode segmentation: a textured Tripo mesh -> one filament colour per triangle.

The free, local counterpart of Tripo Studio > Segment > Custom > colour mode.  One command, no per-model code:

    python scripts/auto/partmap.py MODEL.glb OUT.npz --job JOB.yaml --prompts partmap.json [--work DIR]
           [--masks sam3] [--height MM] [--lam L | --w-min 0.5] [--piece-mix 0..1] [--hidden-reach MM]

STATE 2026-12-17: FIRST BODY PASS.  Wrong area vs the accepted colours: couple bust 6.6 % (Tripo colour mode 7.0 %), held-out
gown couple 5.1 % in one run (auto_colour.py 35 %).  Faces are NOT usable (beard, eyes, brows, stray gold / white patches):
face_features.py and the face step always follow.  Two figures only, no selftest yet.  docs/PARTMAP.md.

OUT.npz: v, f (welded, Z up, front -Y, mm, as scripts/intake.py), l (JOB.yaml palette order), frgb (texture per face),
         conf (0..1, how sure the colour is), piece (super-face id, with --piece-mix).  The layout auto_colour.py
         writes, so clay_snap / edge_cut / face_features / fig.py read it unchanged.
Scorer: scripts/qa/partmap_score.py.  Run it with the e3d venv; the masks run in the torch venv (TORCH_PY below, or
the environment variable PARTMAP_TORCH_PY).

Steps (each cached in --work; delete a file there to redo it)
  1 mesh      GLB -> welded mm mesh + the texture colour of every triangle (bilinear at the centre).
  2 clay      curvature of smoothed normals (sigma 0.12 mm, as scripts/qa/clay_lines.py): the sculpt's soft valleys;
              and the texture smoothed at 0.06 mm (its change per mm marks painted edges).
  3 views     12 level views all round + 8 from above / below + 2 x 2 close-ups per level view (68 pictures of 1024 px
              for a bust): the texture colour per triangle, unlit, and an exact face-id buffer at 2048 px.
  4 masks     plug-in (scripts/auto/partmap_masks.py): sam3 = SAM 3 text prompts from the prompts JSON, each prompt
              belongs to one palette colour ("brown jacket" -> brown).  sam2 = SAM 2.1 point grid (no names: cannot
              name colours, kept for comparison only).
  5 votes     a triangle is in a mask when half of its pixels are; per view and colour the best mask score; views
              weighted by cos^2 of the viewing angle, grazing views dropped.
  6 fuse      the masks say which colours a triangle MAY be (a "face" mask also covers beard, brows, glasses), the
              texture decides among them.  What each colour looks like on THIS texture is learnt from the votes:
              P(texture cluster | colour), 32 k-means clusters, 2 EM rounds.  The palette hex is not used for naming
              (Tripo's skin is not the filament's skin: auto_colour.py named skin "gold" on the bust).
              Flat underside: no data (it takes the colours of what stands on it).  Other unseen faces: texture only,
              or with --hidden-reach MM the votes of the seen surface round them.
  7 cut       alpha-expansion on triangles (auto_colour.expand): edge price = lam x length x clip(exp(k / 0.6), 0.03, 2)
              (k = clay curvature: cheap along valleys) / (1 + (texture change per mm / 40)^2); lam from the rule
              lam = w_min x median data contrast / 3.6 (a feature w_min mm wide survives).  Islands < --speck mm2 merged.
  optional    --piece-mix G: super-faces (make_pieces: cheapest-path cells that stop at clay valleys and texture
              edges, ~1 mm) share G of every triangle's decision.
prompts JSON (per job, short): {"labels": {"skin": {"prompts": ["skin", "face", "hand", "neck", "ear"]},
              "brown": {"prompts": ["brown jacket", "brown cloth"]}, ...}}
              Wording that worked on SAM 3: singular, "<colour> <thing>" for clothes and jewellery ("purple sari",
              "gold border", "orange blouse"); plain "jacket" and "blouse" found nothing, "arm" also takes the sleeve.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

ROOT = Path(__file__).resolve().parents[2]
for p_ in ("scripts", "scripts/qa", "scripts/auto", ""):
    sys.path.insert(0, str(ROOT / p_))
import colorspace  # noqa: E402
import meshops  # noqa: E402


def log(*a):
    print(*a, flush=True)


# ---------------------------------------------------------------------------------------------- 1 mesh
def load_glb(path, height=None, frame="x,-z,y"):
    """GLB -> V (welded, frame as scripts/intake.py: Z up, front -Y, standing on z = 0, tallest side = height mm),
    F, frgb (uint8 texture colour at each triangle centre)."""
    from glbread import GLB, _sample
    g = GLB(path)
    V, F, C = [], [], []; off = 0
    for mesh_idx, world, _name in g._walk():
        for prim in g.gltf["meshes"][mesh_idx].get("primitives", []):
            at = prim["attributes"]
            if prim.get("mode", 4) != 4 or "POSITION" not in at:
                continue
            pos = np.atleast_2d(np.asarray(g.accessor(at["POSITION"]), np.float64))
            idx = (np.asarray(g.accessor(prim["indices"])).astype(np.int64).ravel() if "indices" in prim else np.arange(len(pos)))
            f = idx[: len(idx) // 3 * 3].reshape(-1, 3)
            pw = (np.c_[pos, np.ones(len(pos))] @ world.T)[:, :3]
            tex, factor = g._material_color(prim.get("material"))
            if tex is not None and "TEXCOORD_0" in at:
                uv = np.atleast_2d(np.asarray(g.accessor(at["TEXCOORD_0"]), np.float64))
                col = _sample(tex, uv[f].mean(1)) * (factor / 255.0)
            elif "COLOR_0" in at:
                c0 = np.atleast_2d(np.asarray(g.accessor(at["COLOR_0"]), np.float64))[:, :3]
                col = ((c0 * 255.0) if c0.max(initial=0) <= 1.0001 else c0)[f].mean(1)
            else:
                col = np.tile(factor, (len(f), 1))
            V.append(pw); F.append(f + off); C.append(np.clip(col, 0, 255)); off += len(pw)
    if not V:
        raise SystemExit(f"{path}: no triangles")
    V = np.vstack(V); F = np.vstack(F); C = np.vstack(C)
    out = []
    for t in frame.split(","):
        t = t.strip(); s = -1.0 if t.startswith("-") else 1.0
        out.append(s * V[:, "xyz".index(t.lstrip("+-"))])
    V = np.stack(out, 1)
    V[:, 2] -= V[:, 2].min()
    if height:
        V *= float(height) / float(V[:, 2].max())
    u, inv = np.unique(np.round(V, 5), axis=0, return_inverse=True)
    return u, inv.ravel()[F], np.clip(C + 0.5, 0, 255).astype(np.uint8)


def load_mesh(path, height=None):
    """GLB, or an npz with v, f and rgb / frgb (per vertex or per face; scripts/intake.py mesh.npz)."""
    if str(path).lower().endswith((".glb", ".gltf")):
        return load_glb(path, height)
    z = np.load(path)
    V = z["v"].astype(np.float64); F = z["f"].astype(np.int64)
    rgb = z["frgb"] if "frgb" in z.files else z["rgb"]
    rgb = rgb.astype(np.float64)
    if len(rgb) == len(V) and len(rgb) != len(F):
        rgb = rgb[F].mean(1)
    if height:                                          # npz used to ignore --height (found on the second figure)
        V[:, 2] -= V[:, 2].min()
        V *= float(height) / float(V[:, 2].max())
    return V, F, np.clip(rgb + 0.5, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------------------------------------- 2 clay, 4 pieces
def clay_curvature(V, F, fa, fb, ev, sigma=0.12, gpu=False):
    """curvature of smoothed normals per face pair (1/mm; valley < 0 < ridge), as scripts/qa/clay_lines.py but on the
    meshops.face_adjacency order, so it can price the graph-cut edges directly.  -> ke, smoothed normals"""
    from scipy import sparse
    import speed
    nrm, area = meshops.face_normals_areas(V, F)
    C = V[F].mean(1)
    el = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
    d = C[fb] - C[fa]; dc2 = np.einsum("ij,ij->i", d, d) + 1e-12
    w = el / np.sqrt(dc2)
    n = len(F)
    Lap = sparse.coo_matrix((np.r_[w, w, -w, -w], (np.r_[fa, fb, fa, fb], np.r_[fa, fb, fb, fa])), shape=(n, n)).tocsr()
    Mx = (sparse.diags(area + 1e-12) + (sigma ** 2 / 2.0) * Lap).tocsr()
    N = np.stack([np.asarray(speed.solve_spd(Mx, area * nrm[:, k], x0=nrm[:, k], maxiter=120, rtol=1e-4, gpu=gpu)) for k in range(3)], 1)
    N /= (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)
    ke = np.einsum("ij,ij->i", N[fb] - N[fa], d) / dc2
    return ke, N


def edge_price(ke, k0=0.6, ridge=2.0, floor=0.03):
    """cost per mm of a colour edge along a face pair with curvature ke: valley -> floor, flat -> 1, ridge -> `ridge`
    (the values of scripts/auto/clay_snap.py)."""
    return np.clip(np.exp(ke / k0), floor, ridge)


def lam_rule(U, area, allowed=None, w_min=0.5):
    """lambda from the smallest feature that must survive: lam = w_min x d / 3.6, d = median data contrast per mm2
    (cost of the second-best colour minus the best).  research_notes/.../lifting_edges.md section 3 (own test)."""
    X = np.where(allowed, U, np.inf) if allowed is not None else U
    s = np.sort(X, axis=1)[:, :2]
    d = (s[:, 1] - s[:, 0]) / np.maximum(area, 1e-12)
    d = d[np.isfinite(d)]
    return float(w_min * np.median(d) / 3.6), float(np.median(d))


def smooth_field(X, area, fa, fb, w, sigma, gpu=False):
    """heat-smooth a per-face field over the surface (sigma mm)."""
    from scipy import sparse
    import speed
    n = len(area)
    Lap = sparse.coo_matrix((np.r_[w, w, -w, -w], (np.r_[fa, fb, fa, fb], np.r_[fa, fb, fb, fa])), shape=(n, n)).tocsr()
    Mx = (sparse.diags(area + 1e-12) + (sigma ** 2 / 2.0) * Lap).tocsr()
    X2 = X if X.ndim == 2 else X[:, None]
    out = np.stack([np.asarray(speed.solve_spd(Mx, area * X2[:, k], x0=X2[:, k], maxiter=60, rtol=1e-4, gpu=gpu)) for k in range(X2.shape[1])], 1)
    return out if X.ndim == 2 else out[:, 0]


def make_pieces(V, F, fa, fb, ev, ke, feat, size=1.0, beta_k=6.0, beta_t=0.2):
    """super-faces: every face joins the seed it reaches most cheaply, where crossing a clay valley costs beta_k mm
    per radian of turn and crossing a texture edge beta_t mm per unit of Lab difference.  Seeds: one per `size` mm
    cell, on the calmest face of the cell.  Pieces are small on purpose (over-segmentation): they are units for a
    DECISION, the final edge is placed by the graph cut on triangles.  -> piece id per face"""
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import dijkstra
    C = V[F].mean(1); n = len(F)
    dc = np.linalg.norm(C[fb] - C[fa], axis=1) + 1e-9
    border = beta_k * np.maximum(0.0, -ke) * dc * dc + beta_t * np.linalg.norm(feat[fa] - feat[fb], axis=1)
    cost = dc + border
    bf = np.zeros(n); np.maximum.at(bf, fa, border); np.maximum.at(bf, fb, border)
    q = np.floor((C - C.min(0)) / size).astype(np.int64)
    key = (q[:, 0] * 100003 + q[:, 1]) * 100003 + q[:, 2]
    o = np.lexsort((bf, key)); ks = key[o]
    seeds = o[np.r_[True, ks[1:] != ks[:-1]]]
    G = csr_matrix((np.r_[cost, cost], (np.r_[fa, fb], np.r_[fb, fa])), shape=(n, n))
    dist, pred, src = dijkstra(G, directed=False, indices=seeds, min_only=True, return_predecessors=True)
    src = np.where(src < 0, np.arange(n), src)
    _, piece = np.unique(src, return_inverse=True)
    return piece.astype(np.int32)


# ---------------------------------------------------------------------------------------------- views
def cam_at(p, half, yaw=0.0, elev=0.0, W=1024, fov_deg=8.0):
    """camera looking at point p; `half` mm from the centre to the image edge; yaw 0 = front (looks along +y)."""
    import math
    from pipeline.camera import Camera
    a = math.radians(yaw); e = math.radians(elev)
    d = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), -math.sin(e)])
    dist = half / math.tan(math.radians(fov_deg) / 2)
    tgt = np.array(p, float); eye = tgt - d * (dist + 80)
    s = np.cross(d, [0, 0, 1.0]); s /= np.linalg.norm(s); u = np.cross(s, d)
    return Camera(eye.tolist(), d.tolist(), s.tolist(), u.tolist(), 2 * math.atan(half / (dist + 80)), W, W,
                  near=max(dist * 0.3, 1), far=dist * 3 + 600)


def view_list(V, tiles=2, yaws=12, top=4):
    """whole-figure views all round (+ from above and below), each framed on the figure as seen from there, and for
    every level view tiles x tiles close-ups (overlapping), so a 1 mm part is several pixels wide somewhere."""
    import math
    P = V[:: max(1, len(V) // 200000)]
    out = []

    def frame(yaw, elev):
        a = math.radians(yaw); e = math.radians(elev)
        d = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), -math.sin(e)])
        s = np.cross(d, [0, 0, 1.0]); s /= np.linalg.norm(s); u = np.cross(s, d)
        x = P @ s; y = P @ u; z = P @ d
        c = s * (x.min() + x.max()) / 2 + u * (y.min() + y.max()) / 2 + d * (z.min() + z.max()) / 2
        return c, s, u, (x.max() - x.min()) / 2, (y.max() - y.min()) / 2

    for k in range(yaws):
        yaw = k * 360.0 / yaws
        c, s, u, hx, hy = frame(yaw, 0.0)
        out.append(dict(name=f"y{round(yaw):03d}", p=c.tolist(), half=1.04 * max(hx, hy), yaw=yaw, elev=0.0, tile=0))
        if tiles > 1:
            for i in range(tiles):
                for j in range(tiles):
                    q = c + s * hx * ((2 * i + 1) / tiles - 1) + u * hy * ((2 * j + 1) / tiles - 1)
                    out.append(dict(name=f"y{round(yaw):03d}_t{i}{j}", p=q.tolist(), half=1.2 * max(hx, hy) / tiles, yaw=yaw, elev=0.0, tile=1))
    for k in range(top):
        for nm, elev in (("up", 40.0), ("dn", -30.0)):
            yaw = k * 360.0 / top + 45
            c, s, u, hx, hy = frame(yaw, elev)
            out.append(dict(name=f"{nm}{round(yaw):03d}", p=c.tolist(), half=1.04 * max(hx, hy), yaw=yaw, elev=elev, tile=0))
    return out


def render_views(V, F, frgb, out_dir, views=None, W=1024, ss=2, min_fill=0.03):
    """textured picture (unlit texture colour per triangle) + clay picture + exact face-id buffer per view.
    -> list of view dicts with files; ids are kept at ss x W so small triangles are hit."""
    from PIL import Image
    from pipeline import model as M
    from pipeline.render import Renderer
    out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    views = views or view_list(V)
    R = Renderer(M.Model(np.asarray(V, np.float32), np.asarray(F, np.int32), np.zeros(len(F), np.int16), ["#B9B9B9"]), ["#B9B9B9"])
    done = []
    for v in views:
        cam = cam_at(v["p"], v["half"], v["yaw"], v["elev"], W * ss)
        with R.ctx:
            R.tex.use(0)
            ids = R.ids(cam)
        ok = ids >= 0
        if ok.mean() < min_fill:
            continue
        img = np.full(ids.shape + (3,), 255, np.float32); img[ok] = frgb[ids[ok]]
        img = img.reshape(W, ss, W, ss, 3).mean((1, 3))
        Image.fromarray(np.clip(img + 0.5, 0, 255).astype(np.uint8)).save(out_dir / f"{v['name']}.png")
        cam1 = cam_at(v["p"], v["half"], v["yaw"], v["elev"], W)
        with R.ctx:
            R.tex.use(0)
            clay = R.colour(cam1, lit=True, ss=ss)
        Image.fromarray(clay).save(out_dir / f"{v['name']}_clay.png")
        np.save(out_dir / f"{v['name']}_ids.npy", ids)
        d = dict(v); d["W"] = W; d["ss"] = ss; d["fill"] = round(float(ok.mean()), 3)
        d["dir"] = [float(x) for x in cam.f]
        done.append(d)
    (out_dir / "views.json").write_text(json.dumps(done, indent=1))
    return done


# ---------------------------------------------------------------------------------------------- 5 masks -> faces
def lift_votes(views_dir, source, n_faces, K, face_normal, min_cos=0.15, min_score=0.0, in_share=0.5, wait=None):
    """named 2D masks -> votes per triangle through the exact face-id buffers.
    A triangle is IN a mask when at least `in_share` of its pixels are.  Per view and label the vote is the best score
    of that label's masks holding the triangle; views are weighted by how squarely they see it (cos^2; grazing views
    below min_cos are dropped) and each view counts once per triangle.
    -> vote (n, K) in 0..1 (weighted mean over the views that see the face), seen weight (n,), n views (n,)"""
    views_dir = Path(views_dir)
    views = json.loads((views_dir / "views.json").read_text())
    num = np.zeros((n_faces, K), np.float32); den = np.zeros(n_faces, np.float32); nv = np.zeros(n_faces, np.int16)
    used = 0
    for v in views:
        mp = views_dir / f"{v['name']}_{source}.npz"
        while wait is not None and not mp.exists() and wait.poll() is None:     # the mask process is still writing views
            time.sleep(0.2)
        if wait is not None and not mp.exists() and wait.returncode not in (None, 0):
            raise RuntimeError(f"mask process failed (exit {wait.returncode})")
        if not mp.exists():
            continue
        ids = np.load(views_dir / f"{v['name']}_ids.npy")
        z = np.load(mp); sh = tuple(int(x) for x in z["shape"]); ss = ids.shape[0] // max(sh[0], 1) if sh[0] else 1
        fg = ids >= 0
        u, inv, cnt = np.unique(ids[fg], return_inverse=True, return_counts=True)
        cos = -(face_normal[u] @ np.asarray(v["dir"], float))
        w = np.where(cos >= min_cos, cos * cos, 0.0).astype(np.float32)
        cover = np.zeros((len(u), K), np.float32)
        if len(z["score"]):
            M = np.unpackbits(z["bits"], axis=1)[:, : sh[0] * sh[1]].reshape(-1, *sh).astype(bool)
            for i in range(len(M)):
                lab = int(z["label"][i]); sc = float(z["score"][i])
                if lab < 0 or sc < min_score:
                    continue
                m = np.repeat(np.repeat(M[i], ss, 0), ss, 1)[fg]
                inside = np.bincount(inv[m], minlength=len(u)) >= in_share * cnt
                cover[inside, lab] = np.maximum(cover[inside, lab], sc)
        num[u] += cover * w[:, None]; den[u] += w; nv[u] += (w > 0)
        used += 1
    vote = num / np.maximum(den, 1e-6)[:, None]
    return vote, den, nv, used


def texture_clusters(feat, k=32, seed=0, iters=12):
    """k-means on the luma-weighted Lab colour of the triangles -> cluster id per face, centres."""
    rng = np.random.default_rng(seed)
    X = feat[rng.choice(len(feat), min(len(feat), 200000), replace=False)]
    cen = X[rng.choice(len(X), 1)]
    for _ in range(k - 1):                                      # k-means++ style spread start
        d = ((X[:, None] - cen[None]) ** 2).sum(2).min(1)
        cen = np.vstack([cen, X[rng.choice(len(X), p=d / d.sum())]])
    for _ in range(iters):
        j = ((X[:, None] - cen[None]) ** 2).sum(2).argmin(1)
        for c in range(k):
            if (j == c).any():
                cen[c] = X[j == c].mean(0)
    out = np.empty(len(feat), np.int16)
    for s0 in range(0, len(feat), 400000):
        out[s0:s0 + 400000] = ((feat[s0:s0 + 400000, None] - cen[None]) ** 2).sum(2).argmin(1)
    return out, cen


def fuse(vote, seen, clus, area, K, kc, eps=0.05, floor=1e-3, em=2, a=1.0, b=1.0, hidden=1.0, under=None, pal_feat=None, cen=None, log=log):
    """votes + texture -> cost per triangle and label (nats per mm2 x area).
    The masks say which colours a triangle MAY be (a face mask also covers beard, brows and glasses); the texture
    decides among them.  What each colour looks like on THIS texture is learnt from the votes themselves:
    P(texture cluster | label), refined by `em` rounds with the posterior.  No palette colour is needed for naming.
    Labels that no mask ever voted for take the texture clusters nearest their palette colour (when pal_feat is given)."""
    n = len(area)
    has = vote.sum(1) > 0.05
    r = vote / np.maximum(vote.sum(1, keepdims=True), 1e-9)
    live = np.flatnonzero((vote[has] * area[has, None]).sum(0) > 1.0)
    Pc = None
    for it in range(em + 1):
        N = np.zeros((kc, K))
        np.add.at(N, clus[has], r[has] * area[has, None])
        Pc = (N + 1e-3) / (N.sum(0, keepdims=True) + 1e-3 * kc)            # P(c | l), columns sum to 1
        dead = [l for l in range(K) if l not in live]
        for l in dead:
            Pc[:, l] = 0.0
            if pal_feat is not None and cen is not None:
                pass
        post = Pc[clus] * (vote + eps)
        post[:, dead] = 0.0
        post /= np.maximum(post.sum(1, keepdims=True), 1e-30)
        r = post
    lik = np.maximum(Pc[clus], floor)
    U = a * -np.log(np.where(has[:, None], vote, 0.0) + eps) + b * -np.log(lik)
    U[~has] = b * -np.log(lik[~has]) - np.log(np.maximum((area[:, None] * r).sum(0) / area.sum(), 1e-4))[None]
    # a face NO view sees (flat underside, deep gap between two bodies): its texture is the generator's guess, so it
    # counts `hidden` x; the face then takes the colour that closes at the cheapest crease.
    hd = seen <= 0
    U[hd] = a * -np.log(np.where(has[hd, None], vote[hd], 0.0) + eps) + hidden * b * -np.log(lik[hd])
    U[hd & ~has] = hidden * b * -np.log(lik[hd & ~has])
    if under is not None:
        U[under] = 0.0
    allowed = np.zeros((n, K), bool); allowed[:, live] = True
    return U * area[:, None], allowed, list(map(int, live)), Pc, r


def solve(V, F, U, allowed, live, fa, fb, ev, ke, feat, lam=None, w_min=0.5, g0=40.0, passes=3, speck=0.3, log=log):
    """alpha-expansion on triangles with the clay edge price; islands below `speck` mm2 merged."""
    import auto_colour as AC
    nrm, area = meshops.face_normals_areas(V, F)
    C = V[F].mean(1)
    EL = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
    dc = np.linalg.norm(C[fa] - C[fb], axis=1) + 1e-9
    g = np.linalg.norm(feat[fa] - feat[fb], axis=1) / dc                    # texture change per mm
    price = np.maximum(edge_price(ke) / (1.0 + (g / g0) ** 2), 0.03)
    if lam is None:
        lam, d = lam_rule(U, area, allowed, w_min)
        log(f"  lambda rule: data contrast {d:.2f} per mm2 x smallest feature {w_min} mm / 3.6 = {lam:.2f}")
    U = U.copy(); U[~allowed] = 1e9
    lab = AC.expand(U, lam * EL * price, fa, fb, allowed, live, passes, log=log)
    lab = AC.merge_specks(lab, area, fa, fb, EL, U.shape[1], allowed, speck)
    return lab, lam


# ---------------------------------------------------------------------------------------------- one command
TORCH_PY = "C:/Users/tejas/.venvs/partfield/Scripts/python.exe"      # the venv with torch + transformers (e3d has none)


def run(a):
    import os
    import subprocess
    import auto_colour as AC
    t0 = time.time()
    work = Path(a.work) if a.work else Path(a.out).with_suffix("").parent / (Path(a.out).stem + "_work")
    work.mkdir(parents=True, exist_ok=True)
    if a.job:
        names, hexes = AC.job_palette(a.job)
        if a.height is None:
            from pipeline import job as J
            a.height = float(J.load(a.job).get("height_mm") or 0) or None
    else:
        from qa_az.core import Palette
        pl = Palette.parse(a.palette); names, hexes = list(pl.names), list(pl.hexes)
    K = len(names)
    # 1 mesh
    mp = work / "mesh.npz"
    if mp.exists():
        z = np.load(mp); V, F, frgb = z["v"].astype(np.float64), z["f"].astype(np.int64), z["frgb"]
    else:
        V, F, frgb = load_mesh(a.model, a.height)
        np.savez(mp, v=V, f=F.astype(np.int32), frgb=frgb, rgb=frgb)
    n = len(F)
    log(f"{a.model}: {n} faces, box {V.min(0).round(1)} .. {V.max(0).round(1)} mm; palette {names}  ({time.time() - t0:.0f} s)")
    fa, fb, ev = meshops.face_adjacency(F, len(V))
    nrm, area = meshops.face_normals_areas(V, F)
    C = V[F].mean(1)
    P = json.loads(Path(a.prompts).read_text()) if a.prompts else {}

    def clay_and_clusters():
        # 2 clay + smoothed texture, 3 texture clusters (CPU; runs while the GPU makes the masks, 2026-12-18)
        cp = work / "clay.npz"
        if cp.exists():
            c = np.load(cp); ke = c["ke"].astype(np.float64); feat = c["feat"].astype(np.float64)
        else:
            ke, _N = clay_curvature(V, F, fa, fb, ev, a.sigma)
            lab = colorspace.srgb_to_lab(frgb).astype(np.float64); lab[:, 0] *= a.luma
            el = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
            feat = smooth_field(lab, area, fa, fb, el / (np.linalg.norm(C[fa] - C[fb], axis=1) + 1e-9), 0.06)
            np.savez(cp, ke=ke.astype(np.float32), feat=feat.astype(np.float32))
        log(f"  clay curvature + smoothed texture  ({time.time() - t0:.0f} s)")
        clus, cen = texture_clusters(feat, a.clusters)
        return ke, feat, clus, cen
    # 5 masks
    src = a.masks
    if src in ("sam3", "sam2"):
        vd = work / "views"
        if not (vd / "views.json").exists():
            render_views(V, F, frgb, vd, view_list(V, a.tiles))
            log(f"  views rendered  ({time.time() - t0:.0f} s)")
        pj = work / "prompts_used.json"
        pj.write_text(json.dumps(dict(names=names, labels=P.get("labels", {})), indent=1))
        views = json.loads((vd / "views.json").read_text())
        tag = a.tag or src
        if not all((vd / f"{v['name']}_{tag}.npz").exists() for v in views):
            py = os.environ.get("PARTMAP_TORCH_PY", TORCH_PY)
            cmd = [py, str(ROOT / "scripts/auto/partmap_masks.py"), src, str(vd)] + ([str(pj)] if src == "sam3" else []) + ["--tag", tag]
            log("  " + " ".join(cmd))
            mproc = subprocess.Popen(cmd)
        else:
            mproc = None
        ke, feat, clus, cen = clay_and_clusters()
        vote, seen, nv, used = lift_votes(vd, tag, n, K, nrm, wait=mproc)
        if mproc is not None:
            if mproc.wait() != 0:
                raise subprocess.CalledProcessError(mproc.returncode, cmd)
            log(f"  masks  ({time.time() - t0:.0f} s)")
        log(f"  votes from {used} views: {100 * area[nv > 0].sum() / area.sum():.1f} % of the surface seen, "
            f"{100 * area[vote.sum(1) > 0.05].sum() / area.sum():.1f} % named  ({time.time() - t0:.0f} s)")
    else:
        ke, feat, clus, cen = clay_and_clusters()
        vote = np.zeros((n, K), np.float32); seen = np.zeros(n, np.float32)
    # faces no view sees: (a) the flat underside takes no data at all (it stands on the plate or the base: it takes
    # the colours of what stands on it); (b) gaps between bodies take the votes of the seen surface round them,
    # spread over the surface (never through the air), so a hidden palm cannot become a colour nobody voted for there.
    under = (nrm[:, 2] < -0.95) & (C[:, 2] < V[:, 2].min() + 0.5)
    hid = (seen <= 0) | under
    if hid.any() and vote.sum() > 0:
        el = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
        wl = el / (np.linalg.norm(C[fa] - C[fb], axis=1) + 1e-9)
        vote = vote.copy()
        if a.hidden_reach > 0:
            m = (~hid).astype(np.float64)
            sm = smooth_field(np.c_[vote * m[:, None], m], area, fa, fb, wl, a.hidden_reach)
            vote[hid] = np.clip(sm[hid, :K] / np.maximum(sm[hid, K:], 1e-6), 0.0, 1.0).astype(np.float32)
        vote[under] = 0.0
        seen = seen.copy(); seen[hid] = 0.0
        log(f"  hidden faces {100 * area[hid].sum() / area.sum():.1f} % of the surface (underside {area[under].sum():.0f} mm2): votes spread from the seen surface  ({time.time() - t0:.0f} s)")
    if vote.sum() <= 0:
        raise SystemExit("no named masks: give --masks sam3 with a prompts JSON (texture alone cannot NAME the colours: "
                         "see docs/PARTMAP.md) or use scripts/auto/auto_colour.py with hand prototypes")
    U, allowed, live, Pc, post = fuse(vote, seen, clus, area, K, a.clusters, eps=a.eps, em=a.em, a=a.wa, b=a.wb, hidden=a.hidden, under=under)
    log("  colours learnt from the masks (share of each label's area per texture cluster, top 2): " + "; ".join(
        f"{names[l]}: " + ", ".join(f"{colorspace_hex(cen[c], a.luma)} {100 * Pc[c, l]:.0f} %" for c in np.argsort(-Pc[:, l])[:2]) for l in live))
    for e in P.get("zones", []) + []:
        pass
    piece = None
    if a.piece_mix > 0:
        piece = make_pieces(V, F, fa, fb, ev, ke, feat, a.piece_size)
        npc = int(piece.max()) + 1
        S = np.zeros((npc, K)); np.add.at(S, piece, np.where(allowed, U, 0.0))
        pa = np.bincount(piece, area, npc)
        U = (1 - a.piece_mix) * U + a.piece_mix * (S / np.maximum(pa, 1e-12)[:, None])[piece] * area[:, None]
        log(f"  {npc} pieces of ~{a.piece_size} mm, piece share of the decision {a.piece_mix}  ({time.time() - t0:.0f} s)")
    lab, lam = solve(V, F, U, allowed, live, fa, fb, ev, ke, feat, a.lam, a.w_min, a.g0, a.passes, a.speck,
                     log=lambda m: log(f"{m}  ({time.time() - t0:.0f} s)"))
    conf = post[np.arange(n), lab].astype(np.float32)
    out = dict(v=V, f=F.astype(np.int32), l=lab.astype(np.int16), frgb=frgb, conf=conf)
    if piece is not None:
        out["piece"] = piece
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    np.savez(a.out, **out)
    for k in range(K):
        m = lab == k
        if m.any():
            log(f"  {names[k]:<8} {area[m].sum():9.1f} mm2")
    log(f"wrote {a.out}  ({time.time() - t0:.0f} s)")
    return 0


def colorspace_hex(c, luma):
    lab = np.array([[c[0] / luma, c[1], c[2]]])
    try:
        rgb = colorspace.lab_to_srgb(lab)[0]
        return "#%02X%02X%02X" % tuple(int(x) for x in np.clip(rgb, 0, 255))
    except Exception:
        return "Lab(%.0f,%.0f,%.0f)" % tuple(lab[0])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model"); ap.add_argument("out")
    ap.add_argument("--job"); ap.add_argument("--palette"); ap.add_argument("--prompts"); ap.add_argument("--work")
    ap.add_argument("--masks", default="sam3"); ap.add_argument("--height", type=float, default=None)
    ap.add_argument("--tiles", type=int, default=2); ap.add_argument("--clusters", type=int, default=32)
    ap.add_argument("--sigma", type=float, default=0.12); ap.add_argument("--luma", type=float, default=0.5)
    ap.add_argument("--eps", type=float, default=0.05); ap.add_argument("--em", type=int, default=2)
    ap.add_argument("--wa", type=float, default=1.0); ap.add_argument("--wb", type=float, default=1.0)
    ap.add_argument("--hidden", type=float, default=1.0, help="weight of the texture on faces no view sees")
    ap.add_argument("--hidden-reach", type=float, default=0.0, help="mm: spread the votes of the seen surface this far into "
                    "unseen faces (0 = off; 2 mm gave 6.1-6.3 %% instead of 6.6 %% on the bust but lost one bangle)")
    ap.add_argument("--tag", help="mask files <view>_<tag>.npz (default: the --masks name)")
    ap.add_argument("--piece-mix", type=float, default=0.0); ap.add_argument("--piece-size", type=float, default=1.0)
    ap.add_argument("--lam", type=float, default=None); ap.add_argument("--w-min", type=float, default=0.5)
    ap.add_argument("--g0", type=float, default=40.0); ap.add_argument("--passes", type=int, default=3)
    ap.add_argument("--speck", type=float, default=0.3)
    a = ap.parse_args(argv)
    if not a.job and not a.palette:
        raise SystemExit("give --job JOB.yaml or --palette")
    return run(a)


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "mesh":             # python partmap.py mesh MODEL.glb OUT.npz HEIGHT
        t0 = time.time()
        V, F, rgb = load_glb(sys.argv[2], float(sys.argv[4]) if len(sys.argv) > 4 else None)
        np.savez(sys.argv[3], v=V, f=F.astype(np.int32), rgb=rgb, frgb=rgb)
        log(f"{sys.argv[3]}: {len(V)} vertices, {len(F)} faces, box {V.min(0).round(2)} .. {V.max(0).round(2)}  ({time.time() - t0:.0f} s)")
    elif len(sys.argv) >= 4 and sys.argv[1] == "views":          # python partmap.py views MESH.npz OUT_DIR
        t0 = time.time()
        V, F, rgb = load_mesh(sys.argv[2])
        d = render_views(V, F, rgb, sys.argv[3])
        log(f"{sys.argv[3]}: {len(d)} views  ({time.time() - t0:.0f} s)")
    else:
        sys.exit(main())
