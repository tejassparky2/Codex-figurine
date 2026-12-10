"""A2d: ADDITIVE strength solids, the figure mesh is NOT edited (A2c works on the fists/staff in parallel).
Run from work/:  python tools/a2d_build.py
  in : figure_a2b.npz (v f l), gate_a2b_fig/fragile.json (thin features at -45)
  out: a2d_add.npz (v f l item), a2d_add.json (table), a2d_union_test.npz (figure_a2b + adds, CHECK ONLY)
Items
  hair tips  : tapered offset shell (0.55 mm at the thinnest gate weak points -> -0.2 mm inset at 2.8 mm), hugging the tip
  ear tips   : section measured perpendicular to the ear axis at 0.5..3 mm from the tip; capped only if < 1.9 mm2 at 2 mm
  cape / skirt hem : thin free sheet, thickness = 2 x local max inside distance; INSIDE (radially inward) offset shell
               of (1.25 - t) mm, clipped 0..0.9, starting 0.3 mm inside the host (fuses), outer surface untouched.
Every solid: marching cubes of a smoothed field at 0.1 mm, closed + oriented; label = label of the nearest host face."""
import sys, json, time, numpy as np
from pathlib import Path
from scipy import ndimage
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "scripts"))
from fragile_gate import voxelize
import manifold3d as mf

t0 = time.time()
VX = 0.1
z = np.load("figure_a2b.npz"); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
G = json.load(open("gate_a2b_fig/fragile.json"))
FE = {f["id"]: f for f in G["features"]}
cent = V[F].mean(1); ctree = cKDTree(cent)
log = lambda *a: print(f"[{time.time() - t0:6.1f}s]", *a, flush=True)


def vox(lo, hi, vx=VX):
    box = [lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]]
    S, org = voxelize(V, F, vx, box)
    return S, org


def centres(shape, org, vx):
    ii = np.indices(shape).reshape(3, -1).T
    return org + (ii + 0.5) * vx


def mc(phi, org, vx):
    """closed surface phi = 0 (inside phi < 0), oriented outward."""
    big = float(np.abs(phi).max() + 1)
    p = np.pad(phi, 2, constant_values=big)
    if p.min() >= 0:
        return None, None
    vv, ff, _, _ = marching_cubes(p, 0.0)
    vv = (vv - 2 + 0.5) * vx + org
    ff = ff.astype(np.int64)
    a, b, c = vv[ff[:, 0]], vv[ff[:, 1]], vv[ff[:, 2]]
    vol = np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6
    if vol < 0:
        ff = ff[:, ::-1]
    return vv, ff


def to_manifold(vv, ff):
    m = mf.Manifold(mf.Mesh(vert_properties=vv.astype(np.float32), tri_verts=ff.astype(np.uint32)))
    return m


def host_label(vv, ff):
    _, i = ctree.query(vv[ff].mean(1))
    return L[i]


ITEMS = []        # dict(item, name, v, f, l, volume, before, after, visible)


def add_item(name, vv, ff, before, visible, note=""):
    m = to_manifold(vv, ff)
    st = str(m.status())
    parts = m.decompose()
    if len(parts) > 1:                                 # keep the pieces > 0.05 mm3 (marching cube crumbs)
        parts = [q for q in parts if q.volume() > 0.05]
        m = mf.Manifold.batch_boolean(parts, mf.OpType.Add)
    mesh = m.to_mesh(); vv2 = np.asarray(mesh.vert_properties)[:, :3].astype(np.float64); ff2 = np.asarray(mesh.tri_verts).astype(np.int64)
    it = len(ITEMS) + 1
    ITEMS.append(dict(item=it, name=name, v=vv2, f=ff2, l=host_label(vv2, ff2), volume=round(m.volume(), 2),
                      bodies=len(m.decompose()), status=st, before=before, visible=visible, note=note))
    log(f"item {it} {name}: {len(ff2)} faces, {m.volume():.2f} mm3, bodies {len(m.decompose())}, {st}")


# ------------------------------------------------------------------ hair tips
def section_along(S, org, vx, tip, axis, ss=(0.5, 1.0, 1.5, 2.0, 2.5, 3.0), slab=0.1, rmax=3.0):
    """cross-section area (mm2) of S at distance s from tip along axis, inside a cylinder of radius rmax."""
    P = centres(S.shape, org, vx)[S.ravel()]
    w = P - tip; t = w @ axis; rr = np.linalg.norm(w - np.outer(t, axis), axis=1)
    out = {}
    for s in ss:
        k = (np.abs(t - s) <= slab / 2) & (rr <= rmax)
        out[s] = round(k.sum() * vx ** 3 / slab, 2)
    return out


def tip_axis(S, org, vx, chain):
    """tip = solid voxel farthest from the chain's thick end along the chain direction; axis points into the tip."""
    P = centres(S.shape, org, vx)[S.ravel()]
    thick, thin = chain[-1], chain[0]                  # weak points come sorted by section (thinnest first)
    d = thin - thick; d /= max(np.linalg.norm(d), 1e-9)
    near = np.linalg.norm(P - thin, axis=1) < 2.5
    Q = P[near]
    tip = Q[np.argmax((Q - thick) @ d)]
    back = P[(np.linalg.norm(P - tip, axis=1) < 3.0)]
    ax = back.mean(0) - tip; ax /= np.linalg.norm(ax)
    return tip, ax


def tip_shell(fid, r_tip=0.55, R0=1.0, R1=2.8, inset=-0.2, smax=2.3, visible="n"):
    f = FE[fid]
    W = np.array([w[:3] for w in f["weak_points"] if w[3] < smax])
    if len(W) == 0:
        W = np.array([f["weak_points"][0][:3]])
    lo = W.min(0) - R1 - 1.2; hi = W.max(0) + R1 + 1.2
    S, org = vox(lo, hi)
    P = centres(S.shape, org, VX)
    dW = cKDTree(W).query(P)[0].reshape(S.shape)
    zone = dW <= R1 + 0.3
    lab, n = ndimage.label(S & zone)
    seed_idx = np.floor((W - org) / VX).astype(int)
    seed_idx = np.clip(seed_idx, 0, np.array(S.shape) - 1)
    ids = set(lab[tuple(seed_idx.T)].tolist()) - {0}
    if not ids:                                        # weak point sits on the boundary voxel: nearest solid voxel
        di, ind = ndimage.distance_transform_edt(~(S & zone), return_indices=True)
        ids = {int(lab[tuple(ind[:, a, b, c])]) for a, b, c in seed_idx}
    comp = np.isin(lab, list(ids))
    din = ndimage.distance_transform_edt(S) * VX
    dout = ndimage.distance_transform_edt(~comp) * VX
    sd = np.where(S, -din, dout)
    s = np.clip((dW - R0) / (R1 - R0), 0, 1)
    r = r_tip + (inset - r_tip) * s
    phi = np.maximum(sd - r, dW - (R1 + 0.15))
    phi = ndimage.gaussian_filter(phi, 0.7)
    tip, ax = tip_axis(S, org, VX, W)
    before = section_along(S, org, VX, tip, ax)
    vv, ff = mc(phi, org, VX)
    # section after: voxelize host + add together in the same box
    A = phi < 0
    after = section_along(S | A, org, VX, tip, ax)
    add_item(f"hair tip gate#{fid} at {np.round(f['centre'], 1).tolist()}", vv, ff,
             dict(gate_section_min=f["section_min_mm2"], gate_free_section_min=f.get("free_section_min_mm2"),
                  section_from_tip_before=before, section_from_tip_after=after, tip=np.round(tip, 2).tolist()),
             visible, note=f"offset {r_tip} mm at the weak points, tapered to {inset} at {R1} mm")


# ------------------------------------------------------------------ ears
def ear(sign):
    sk = (L == 0)
    Fs = F[sk]; P = V[np.unique(Fs.ravel())]
    side = P[(P[:, 0] * sign > 22) & (P[:, 2] > 95) & (P[:, 2] < 118)]
    tip = side[np.argmax(side[:, 0] * sign)]
    lo, hi = tip - 7, tip + 7
    S, org = vox(lo, hi, 0.05)
    Pv = centres(S.shape, org, 0.05)[S.ravel()]
    near = Pv[np.linalg.norm(Pv - tip, axis=1) < 5.0]
    ax = near.mean(0) - tip; ax /= np.linalg.norm(ax)
    sec = section_along(S, org, 0.05, tip, ax, ss=(0.5, 1.0, 1.5, 2.0, 2.5, 3.0), slab=0.1, rmax=4.0)
    return tip, ax, sec


# ------------------------------------------------------------------ cape / skirt inside thickening
def sheet(fid, name, target=1.25, maxoff=0.9, core_r=1.75, axis_xy=(0.0, 0.0)):
    f = FE[fid]
    lo = np.array(f["bbox_min"]) - 1.5; hi = np.array(f["bbox_max"]) + 1.5
    S, org = vox(lo, hi)
    din = ndimage.distance_transform_edt(S) * VX
    er = din > core_r
    core = S & (ndimage.distance_transform_edt(~er) * VX <= core_r + 0.5 * VX) if er.any() else np.zeros_like(S)
    thin = S & ~core
    dcore = ndimage.distance_transform_edt(~core) * VX if core.any() else np.full(S.shape, 1e3)
    lab, n = ndimage.label(thin)
    fx = np.array(f["free_xyz"]); fi = np.clip(np.floor((fx - org) / VX).astype(int), 0, np.array(S.shape) - 1)
    ids = set(lab[tuple(fi.T)].tolist()) - {0}
    if not ids:
        _, ind = ndimage.distance_transform_edt(~thin, return_indices=True)
        ids = {int(lab[tuple(ind[:, a, b, c])]) for a, b, c in fi}
    comp = np.isin(lab, list(ids))
    free = comp & (dcore > 4.0)                         # beyond the join zone: the hanging sheet
    fi_ = np.flatnonzero(free.ravel())                  # garment only (white / gold host): no hair strands that touch it
    Pf = org + (np.array(np.unravel_index(fi_, S.shape)).T + 0.5) * VX
    keep_ = np.isin(L[ctree.query(Pf)[1]], [2, 3])
    free.ravel()[fi_[~keep_]] = False
    log(f"{name}: free voxels kept as garment {keep_.mean():.3f}")
    mx = ndimage.maximum_filter(np.where(comp, din, 0), size=11)
    tvox = 2 * mx - 0.05
    ridge = free & (din >= ndimage.maximum_filter(np.where(comp, din, 0), size=3) - 1e-6)
    tr = tvox[ridge]
    # edge band: the lowest 4 mm of the free sheet per 10 deg azimuth
    P = centres(S.shape, org, VX)
    az = np.degrees(np.arctan2(P[:, 1] - axis_xy[1], P[:, 0] - axis_xy[0])).reshape(S.shape)
    zz = P[:, 2].reshape(S.shape)
    edge = np.zeros_like(free)
    b = np.floor((az + 180) / 10).astype(int)
    for k in np.unique(b[free]):
        m = free & (b == k)
        z0 = zz[m].min(); edge |= m & (zz <= z0 + 4.0)
    te = tvox[ridge & edge]
    st = lambda a: dict(n=int(len(a)), p5=round(float(np.percentile(a, 5)), 2) if len(a) else None,
                        median=round(float(np.median(a)), 2) if len(a) else None,
                        pct_below_1p2=round(100 * float((a < 1.2).mean()), 1) if len(a) else None)
    before = dict(free_sheet=st(tr), edge_4mm=st(te))
    log(f"{name}: free sheet thickness {before['free_sheet']}, edge {before['edge_4mm']}")
    need = np.where(free, np.clip(target - tvox, 0, maxoff), 0.0)
    need = ndimage.maximum_filter(need, size=3) * free  # no holes from ridge noise
    # inward direction (radial toward the figure axis)
    rx = axis_xy[0] - P[:, 0]; ry = axis_xy[1] - P[:, 1]; rn = np.hypot(rx, ry) + 1e-9
    inw = np.stack([rx / rn, ry / rn, np.zeros_like(rx)], 1).astype(np.float32).reshape(S.shape + (3,))
    del rx, ry, rn
    # outside voxels: nearest solid voxel q, offset vector p - q must point inward
    dout, ind = ndimage.distance_transform_edt(~S, return_indices=True)
    dout = dout * VX
    q = tuple(ind)
    vec = (np.indices(S.shape, dtype=np.int32) - ind).astype(np.float32).transpose(1, 2, 3, 0) * VX
    vn = np.linalg.norm(vec, axis=-1) + 1e-9
    cosq = (vec * inw[q]).sum(-1) / vn
    A_out = ~S & (need[q] > 0) & (dout <= need[q]) & (cosq > 0.5)
    # inside voxels within 0.3 mm of the INNER surface (nearest outside voxel lies inward)
    din2, ind2 = ndimage.distance_transform_edt(S, return_indices=True)
    din2 = din2 * VX
    del vec, vn, cosq, ind
    vec2 = (ind2 - np.indices(S.shape, dtype=np.int32)).astype(np.float32).transpose(1, 2, 3, 0) * VX
    cos2 = (vec2 * inw).sum(-1) / (np.linalg.norm(vec2, axis=-1) + 1e-9)
    A_in = S & free & (need > 0) & (din2 <= 0.3) & (cos2 > 0.3)
    A = A_out | A_in
    A = ndimage.binary_closing(A, iterations=1) & (A_out | S)
    lab2, n2 = ndimage.label(A)
    if n2 > 1:
        cnt = np.bincount(lab2.ravel()); keep = np.flatnonzero(cnt * VX ** 3 > 0.2); keep = keep[keep > 0]
        A = np.isin(lab2, keep)
    phi = ndimage.gaussian_filter(A.astype(np.float32), 0.8)
    vv, ff = mc(0.5 - phi, org, VX)
    # after: thickness of host + add
    U = S | (phi > 0.5)
    dinu = ndimage.distance_transform_edt(U) * VX
    mxu = ndimage.maximum_filter(np.where(U, dinu, 0), size=11)
    tu = (2 * mxu - 0.05)
    fu = U & ndimage.binary_dilation(free, iterations=6)
    ridge_u = fu & (dinu >= ndimage.maximum_filter(np.where(U, dinu, 0), size=3) - 1e-6)
    edge_u = ndimage.binary_dilation(edge, iterations=6)
    after = dict(free_sheet=st(tu[ridge_u]), edge_4mm=st(tu[ridge_u & edge_u]))
    log(f"{name}: after {after}")
    add_item(name, vv, ff, dict(thickness_before=before, thickness_after=after,
                                gate_free_span=f["free_span_mm"], gate_joined=f["joined_pct"]), "n (inside, seen only from below)",
             note=f"inside offset (target {target} mm, max {maxoff} mm), from 0.3 mm inside the host")
    return A


if __name__ == "__main__":
    which = sys.argv[1:] or ["hair", "ears", "sheets"]
    # hair tips: every silver (label 4) gate feature with a section under 2.0 mm2; #9 is a front lock: thinner shell
    hair = [f["id"] for f in G["features"] if f["label"] == 4 and f["section_min_mm2"] < 2.0]
    log("hair tips", hair)
    EARS = {}
    if "hair" in which:
        for fid in hair:
            front = FE[fid]["centre"][1] < -5
            tip_shell(fid, r_tip=0.4 if front else 0.55, visible="slightly (front lock, +0.4 mm)" if front else "n (back/side tip, +0.55 mm)")
    if "ears" in which:
        for sgn, nm in ((-1, "right ear (-X)"), (1, "left ear (+X)")):
            tip, ax, sec = ear(sgn)
            EARS[nm] = dict(tip=np.round(tip, 2).tolist(), axis=np.round(ax, 3).tolist(), section_from_tip=sec,
                            pass_2mm=bool(sec[2.0] >= 1.9))
            log(nm, EARS[nm])
    if "sheets" in which:
        sheet(6, "cape edge inside thickening (gate#6)", target=1.5)
        sheet(8, "skirt hem inside thickening (gate#8)", target=1.5)
    # ------------------------------------------------ write
    vs, fs, ls, its = [], [], [], []; off = 0
    for it in ITEMS:
        vs.append(it["v"]); fs.append(it["f"] + off); ls.append(it["l"]); its.append(np.full(len(it["f"]), it["item"], np.int16)); off += len(it["v"])
    np.savez_compressed("a2d_add.npz", v=np.vstack(vs).astype(np.float32), f=np.vstack(fs).astype(np.int32),
                        l=np.concatenate(ls).astype(np.int16), item=np.concatenate(its))
    tab = [{k: it[k] for k in ("item", "name", "volume", "bodies", "status", "before", "visible", "note")} for it in ITEMS]
    json.dump(dict(items=tab, ears=EARS), open("a2d_add.json", "w"), indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))
    log("wrote a2d_add.npz / a2d_add.json", len(ITEMS), "items")
    # ------------------------------------------------ test union (CHECK ONLY, the coordinator does the real one)
    fig = mf.Manifold(mf.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32),
                              face_id=np.arange(len(F), dtype=np.uint32)))
    log("figure status", fig.status())
    adds = []; LBL = [L]; base = len(F)
    for it in ITEMS:
        n = len(it["f"])
        adds.append(mf.Manifold(mf.Mesh(vert_properties=it["v"].astype(np.float32), tri_verts=it["f"].astype(np.uint32),
                                        face_id=np.arange(base, base + n, dtype=np.uint32))))
        LBL.append(it["l"]); base += n
    LBL = np.concatenate(LBL)
    U = mf.Manifold.batch_boolean([fig] + adds, mf.OpType.Add)
    mesh = U.to_mesh()
    uv = np.asarray(mesh.vert_properties)[:, :3]; uf = np.asarray(mesh.tri_verts).astype(np.int32)
    fid = np.asarray(mesh.face_id).astype(np.int64)
    ul = LBL[fid]
    kind = np.where(fid < len(F), 0, 20).astype(np.int8)
    np.savez_compressed("a2d_union_test.npz", v=uv.astype(np.float32), f=uf, l=ul.astype(np.int16), kind=kind)
    # watertight: every edge used exactly twice
    e = np.sort(np.vstack([uf[:, [0, 1]], uf[:, [1, 2]], uf[:, [2, 0]]]), 1)
    _, c = np.unique(e, axis=0, return_counts=True)
    log(f"union: {len(uf)} faces, bodies {len(U.decompose())}, status {U.status()}, volume {U.volume():.1f} "
        f"(figure {fig.volume():.1f}), edges !=2: {(c != 2).sum()}, add faces kept {int((fid >= len(F)).sum())}")
    J = json.load(open("a2d_add.json"))
    J["union_test"] = dict(faces=int(len(uf)), bodies=len(U.decompose()), status=str(U.status()), volume=round(U.volume(), 1),
                           figure_volume=round(fig.volume(), 1), bad_edges=int((c != 2).sum()))
    json.dump(J, open("a2d_add.json", "w"), indent=1)
