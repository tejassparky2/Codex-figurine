"""r6 (owner 2026-12-15 "for saint do whichever better and looks same like art from front"): an ASSEMBLABLE saint|serpent
split. The r5 Voronoi joint interleaves (glue_fit --slide >= 2,073 mm3 in every direction) and its seam put the rear of
both hip coil balls on the saint (painted orange). New joint = a HEIGHTFIELD along +y: serpent = U n {y > h(x,z)},
saint = U - that, so the serpent always slides off along +y.
  U   = exact union of the r5 saint + serpent (labels and ownership carried by face_id; the shared glue faces cancel)
  own = colour ownership from s2a_serp.py (serp_seed, raw faces mapped into the r5 frame: z - 0.35, x1.002339)
  S(x,z) = rear-most saint outer surface, P(x,z) = front-most serpent outer surface, on a 0.4 mm column grid
  balls = serpent outer faces in front of the saint's rear (S - 0.3): the two hip coil balls
  h = between S and P' (P' without the balls), smoothed and clamped; balls end up in front of h.
Options (argv[1]):  b = balls stay on the saint part;  e = balls cut off the saint as separate black pieces (Voronoi
between the ball surface and the saint surface, box round each ball);  a = h in front of the balls (the saint's robe
behind the balls goes to the serpent) - scored only (faces + colours), not built.
out: r6<opt>_{saint,serpent,ballL,ballR}.npz (v f l cap) + r6<opt>_split.json"""
import sys, os, json, time
import numpy as np, manifold3d as m3
from scipy import ndimage
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from skimage.measure import marching_cubes
sys.path[:0] = ["../../../../scripts"]
import meshops, pal
t0 = time.time(); OPT = sys.argv[1] if len(sys.argv) > 1 else "e"; rep = {"option": OPT}
A_, B_ = np.load("r5_saint.npz"), np.load("r5_serpent.npz")
def mk(v, f, fid=None):
    fid = np.full(len(f), 2**31, np.uint32) if fid is None else np.ascontiguousarray(fid, np.uint32)
    return m3.Manifold(m3.Mesh(vert_properties=np.array(np.asarray(v)[:, :3], np.float32, order="C", copy=True),
                               tri_verts=np.array(f, np.uint32, order="C", copy=True), face_id=fid))
na = len(A_["f"])
Ma = mk(A_["v"], A_["f"], np.arange(na)); Mb = mk(B_["v"], B_["f"], na + np.arange(len(B_["f"])))
IDS = {int(np.asarray(Ma.to_mesh().run_original_id)[0]), int(np.asarray(Mb.to_mesh().run_original_id)[0])}
if OPT.startswith("b7"):   # r7: the base joins part 1 (serpent + seat + base)
    C_ = np.load("r5_base.npz"); nb_ = len(C_["f"]); Mc = mk(C_["v"], C_["f"], na + len(B_["f"]) + np.arange(nb_))
    IDS.add(int(np.asarray(Mc.to_mesh().run_original_id)[0])); U = Ma + Mb + Mc
else:
    U = Ma + Mb
def to_np(M):
    o = M.to_mesh(); v = np.asarray(o.vert_properties)[:, :3].astype(float); f = np.asarray(o.tri_verts).astype(np.int64)
    fid = np.asarray(o.face_id).astype(np.int64); ri = np.asarray(o.run_index).astype(np.int64); ro = np.asarray(o.run_original_id).astype(np.int64)
    orig = np.repeat(ro, np.diff(ri) // 3); fid[~np.isin(orig, list(IDS))] = -1
    return v, f, fid
V, F, FID = to_np(U)
LA = np.r_[A_["l"], B_["l"]].astype(np.int64); CA = np.r_[A_["cap"], B_["cap"]].astype(bool); OW = np.r_[np.zeros(na, int), np.ones(len(B_["f"]), int)]
if OPT.startswith("b7"):
    LA = np.r_[LA, C_["l"].astype(np.int64)]; CA = np.r_[CA, C_["cap"].astype(bool)]; OW = np.r_[OW, np.ones(nb_, int)]
L = LA[FID]; own_r5 = OW[FID]; capleft = CA[FID]
if os.environ.get("R9_RECOLOR"):   # r9b: union faces to print black (skin texture film on a coil top; indices from the r9_state dump)
    L[np.load(os.environ["R9_RECOLOR"])] = pal.BLACK
rep["union"] = {"faces": len(F), "bodies": len(U.decompose()), "glue_faces_left": int(capleft.sum()), "topology": meshops.topology(F, len(V))}
print(rep, f"{time.time()-t0:.0f}s", flush=True)
c = V[F].mean(1); nrm, ar = meshops.face_normals_areas(V, F)
# colour ownership from the s2a seeds
raw = np.load("raw.npz"); cr = raw["v"][raw["f"].astype(np.int64)].mean(1); cr = (cr - [0, 0, 0.35]) * 1.002339
seed = np.load("serp_seed.npy"); labseed = np.load("lab_seed.npy")
j = cKDTree(cr).query(c, workers=-1)[1]
own = np.where(seed[j], 1, 0)
own[(L == pal.BLACK) & (c[:, 2] < 105)] = 1          # the saint has no black below the eyes: all of it is coil
fix = (own == 1) & (own_r5 == 0)               # the r5 seam put these serpent faces on the saint (ball rears painted orange)
L[fix] = np.where(np.isin(labseed[j[fix]], [pal.ORANGE, pal.WHITE]), labseed[j[fix]], pal.BLACK)
fix2 = (own == 0) & (own_r5 == 1) & (L == pal.BLACK)
if OPT.startswith(("b7", "b8")):   # the brown seat block and the base belong to part 1
    own[(L == pal.BROWN) | (FID >= na + len(B_["f"]))] = 1
rep["ownership_fix"] = {"saint_to_serpent_mm2": round(float(ar[fix].sum()), 1), "serpent_to_saint_mm2": round(float(ar[(own == 0) & (own_r5 == 1)].sum()), 1),
                        "black_on_new_saint_side_mm2": round(float(ar[fix2].sum()), 2)}
# column grid
G = 0.4; X0, Z0 = -56.0, 7.0; NX, NZ = int(112 / G) + 1, int((152 - Z0) / G) + 1
ix = np.clip(np.floor((c[:, 0] - X0) / G).astype(int), 0, NX - 1); iz = np.clip(np.floor((c[:, 2] - Z0) / G).astype(int), 0, NZ - 1)
S = np.full((NX, NZ), -np.inf); np.maximum.at(S, (ix[own == 0], iz[own == 0]), c[own == 0, 1])
Pall = np.full((NX, NZ), np.inf); np.minimum.at(Pall, (ix[own == 1], iz[own == 1]), c[own == 1, 1])
Sd = ndimage.grey_dilation(np.where(np.isfinite(S), S, -1e3), size=(3, 1))     # one cell of slack in x only
ball = (own == 1) & (c[:, 1] < Sd[ix, iz] - 0.3)
# keep only the big ball components (>= 20 mm2); report all
fa, fb, ev = meshops.face_adjacency(F, len(V))
s_ = ball[fa] & ball[fb]; n = len(F)
nc, cp = connected_components(coo_matrix((np.ones(s_.sum()), (fa[s_], fb[s_])), shape=(n, n)), directed=False)
ca_ = np.bincount(cp, weights=ar * ball, minlength=nc)
zc_ = np.bincount(cp, weights=c[:, 2] * ar * ball, minlength=nc) / np.maximum(ca_, 1e-9)
big = ball & (ca_[cp] >= 20.0) & (zc_[cp] > 40) & (zc_[cp] < 75)     # the hip coil loops only
comps = sorted([k for k in np.unique(cp[ball & (ca_[cp] >= 20.0)])], key=lambda k: -ca_[k])
rep["ball_components"] = [{"mm2": round(float(ca_[k]), 1), "centre": np.round(c[cp == k].mean(0), 1).tolist(),
                           "bbox": [np.round(c[cp == k].min(0), 1).tolist(), np.round(c[cp == k].max(0), 1).tolist()]} for k in comps]
rep["ball_small_mm2"] = round(float(ar[ball & ~big].sum()), 2)
print(json.dumps(rep["ball_components"]), rep["ball_small_mm2"], flush=True)
Pn = np.full((NX, NZ), np.inf); m = (own == 1) & ~big; np.minimum.at(Pn, (ix[m], iz[m]), c[m, 1])
Pb = np.full((NX, NZ), np.inf); np.minimum.at(Pb, (ix[big], iz[big]), c[big, 1])
if OPT == "a":   # the serpent keeps the balls: everything behind the ball front goes to the serpent
    Pn = np.minimum(Pn, Pb)
lo = np.where(np.isfinite(S), S + 0.15, -np.inf); hi = np.where(np.isfinite(Pn), Pn - 0.15, np.inf)
hs = np.where(np.isfinite(lo) & np.isfinite(hi), 0.5 * (lo + hi), np.where(np.isfinite(lo), lo + 1.5, np.where(np.isfinite(hi), hi - 1.5, np.nan)))
conf = np.isfinite(lo) & np.isfinite(hi) & (lo > hi)
rep["conflict_columns_mm2"] = round(float(conf.sum() * G * G), 1)
ci, ck = np.nonzero(conf); rep["conflict_where"] = [[round(X0 + G * a, 1), round(Z0 + G * b, 1)] for a, b in zip(ci[::max(1, len(ci) // 40)], ck[::max(1, len(ci) // 40)])]
np.save(f"r6{OPT}_conf.npy", conf)
# conflict columns (saint surface behind the serpent front): the seat (brown, or z < 28) goes to the serpent (h at the
# serpent front); anything else stays on the saint (h behind the saint rear, the coil surface in front moves to the saint)
sb = (own == 0) & ~capleft & (c[:, 1] > hi[ix, iz]) & ((L != pal.BROWN) & (c[:, 2] >= 28))
if OPT.startswith(("b7", "b8")):   # r7: part 1 prints black/orange/white/brown -> only skin/red saint faces force the saint side
    sb = (own == 0) & ~capleft & (c[:, 1] > hi[ix, iz]) & np.isin(L, [pal.SKIN, pal.RED])
nb = np.zeros((NX, NZ)); np.add.at(nb, (ix[sb], iz[sb]), 1.0)
choice = np.where(nb > 0, lo, hi)
hs = np.where(conf, choice, hs)
rep["conflict_to_serpent_mm2"] = round(float((conf & (nb == 0)).sum() * G * G), 1); rep["conflict_to_saint_mm2"] = round(float((conf & (nb > 0)).sum() * G * G), 1)
known = np.isfinite(hs); hfill = hs.copy()
if (~known).any():
    d, (ii, jj) = ndimage.distance_transform_edt(~known, return_indices=True); hfill = hs[ii, jj]
h = hfill
for _ in range(6):                              # smooth, then clamp back between the two surfaces
    h = ndimage.gaussian_filter(h, 1.0 / G * 0.6)
    h = np.where(np.isfinite(lo) & ~conf, np.maximum(h, lo), h); h = np.where(np.isfinite(hi) & ~conf, np.minimum(h, hi), h)
    h = np.where(conf, choice, h)
if OPT.startswith("b8") and os.path.exists("r8_hfix.npz"):   # r8 strength (RULES 8.9): node targets from r8_thin.py
    # (iterated): A = joint in front of a thin saint shelf (it goes whole to part 1), B = joint behind it
    hf = np.load("r8_hfix.npz")
    for k_, op in (("A", np.minimum), ("B", np.maximum)):
        if len(hf[k_ + "i"]):
            t_ = np.full((NX, NZ), np.inf if k_ == "A" else -np.inf); (np.minimum if k_ == "A" else np.maximum).at(t_, (hf[k_ + "i"], hf[k_ + "k"]), hf[k_ + "y"])
            h = np.where(np.isfinite(t_), op(h, t_), h)
    rep["b8_hfix_nodes"] = {"A": int(len(hf["Ai"])), "B": int(len(hf["Bi"]))}
if OPT.startswith("b8"):   # r8 seat rim: the seat top is horizontal; the joint's ramp between two z rows cut it, so
    # 114 mm2 of brown seat top/edge landed on the saint. Wherever brown (part 1) faces lie in front of the joint
    # (joint interpolated at the face, as the slab mesh is), pull the 4 surrounding grid nodes in front of the face.
    bsel = (L == pal.BROWN) & (own == 1) & ~capleft   # all seat-rim brown (z 7-28): at z 7-10 the red robe hem lies on the seat front and moves into part 1 with it (kept red)
    fx = (c[:, 0] - X0) / G; fz = (c[:, 2] - Z0) / G
    for it in range(6):
        hi_ = ndimage.map_coordinates(h, [fx[bsel], fz[bsel]], order=1, mode="nearest")
        bad = c[bsel, 1] < hi_ + 0.1
        if not bad.any(): break
        sel = np.flatnonzero(bsel)[bad]; yb = c[sel, 1] - 0.25
        i0_ = np.clip(np.floor(fx[sel]).astype(int), 0, NX - 2); k0_ = np.clip(np.floor(fz[sel]).astype(int), 0, NZ - 2)
        for di in (0, 1):
            for dk in (0, 1):
                np.minimum.at(h, (i0_ + di, k0_ + dk), yb)
    rep["b8_seat_rim"] = {"iterations": it + 1, "brown_faces_still_in_front": int(bad.sum())}
if OPT == "b8r9":   # r9: dump the split state for scripts/joint_minwall.py, or take the joint it returned (R9_H)
    if os.environ.get("R9_H"):
        h = np.load(os.environ["R9_H"]); rep["r9_h"] = os.environ["R9_H"]
    else:
        np.savez("r9_state.npz", V=V, F=F.astype(np.int32), L=L.astype(np.int8), own=own.astype(np.int8), capleft=capleft, big=big, h=h,
                 lo=lo, hi=hi, conf=conf, choice=choice, S=S, Pn=Pn, Pb=Pb, G=G, X0=X0, Z0=Z0)
if OPT.startswith("b7t"):   # r7 strength: the loops on the saint had 0.05-0.4 mm walls where the joint ran close
    # behind them -> push the joint 1.5 mm further back on the loop columns (+1 mm round), never past 2 mm before the
    # serpent's rear; the coil faces in front of the new joint print black on the saint (black is loaded there)
    lc = np.zeros((NX, NZ), bool); lc[ix[big], iz[big]] = True; lc = ndimage.binary_dilation(lc, iterations=3)
    Pmax = np.full((NX, NZ), -np.inf); mm_ = own == 1; np.maximum.at(Pmax, (ix[mm_], iz[mm_]), c[mm_, 1])
    hn = np.minimum(h + float(OPT[3:] or 1.5), Pmax - 2.0); h = np.where(lc & np.isfinite(Pmax), np.maximum(h, hn), h)
    rep["thicken_cols_mm2"] = round(float(lc.sum() * G * G), 1)
if OPT == "a":
    am = np.zeros(n, bool); am = (own == 0) & (c[:, 1] > h[ix, iz])
    rep["a_saint_faces_to_serpent_mm2"] = {pal.NAMES[k]: round(float(ar[am & (L == k)].sum()), 1) for k in range(7) if (am & (L == k)).any()}
    np.save("r6a_moved.npy", am); np.savez("r6a_union.npz", v=V, f=F.astype(np.int32), l=L.astype(np.int8), own=own)
    print(json.dumps(rep)); json.dump(rep, open("r6a_split.json", "w"), indent=1); sys.exit()
# slab mesh R = {y > h} (front = heightfield, back plane y = 45)
xs = X0 + G * np.arange(NX); zs = Z0 + G * np.arange(NZ)
XX, ZZ = np.meshgrid(xs, zs, indexing="ij")
Vf = np.stack([XX, h, ZZ], -1).reshape(-1, 3); Vb = Vf.copy(); Vb[:, 1] = 45.0
idx = np.arange(NX * NZ).reshape(NX, NZ); a0 = idx[:-1, :-1].ravel(); a1 = idx[1:, :-1].ravel(); a2 = idx[1:, 1:].ravel(); a3 = idx[:-1, 1:].ravel()
Ff = np.r_[np.c_[a0, a2, a1], np.c_[a0, a3, a2]]          # front faces normal -y
Fb = np.r_[np.c_[a0, a1, a2], np.c_[a0, a2, a3]] + NX * NZ
rim = np.r_[idx[:, 0], idx[-1, 1:], idx[-2::-1, -1], idx[0, -2:0:-1]]
r0 = rim; r1 = np.roll(rim, -1); Fs = np.r_[np.c_[r0, r1, r1 + NX * NZ], np.c_[r0, r1 + NX * NZ, r0 + NX * NZ]]
Rv = np.r_[Vf, Vb]; Rf = np.r_[Ff, Fb, Fs]
R = mk(Rv, Rf)
if R.status() != m3.Error.NoError or R.volume() < 0:
    R = mk(Rv, Rf[:, ::-1])
rep["slab"] = {"status": str(R.status()), "volume": round(R.volume(), 1)}
Mu = mk(V, F, np.arange(n)); UID = int(np.asarray(Mu.to_mesh().run_original_id)[0])
Serp = Mu ^ R; Saint = Mu - R
def bodies(Mx):
    return sorted(Mx.decompose(), key=lambda p: -p.volume())
bs = bodies(Saint); bp = bodies(Serp)
rep["bodies_before"] = {"saint": [round(p.volume(), 2) for p in bs[:5]], "serpent": [round(p.volume(), 2) for p in bp[:5]]}
# small free bodies: give them to the other part (they share the cut faces exactly)
if len(bs) > 1: Serp = m3.Manifold.batch_boolean([Serp] + bs[1:], m3.OpType.Add); Saint = bs[0]
bp = bodies(Serp)
if len(bp) > 1: Saint = m3.Manifold.batch_boolean([Saint] + bp[1:], m3.OpType.Add); Serp = bp[0]
def out(M, name, base=None):
    o = M.to_mesh(); v = np.asarray(o.vert_properties)[:, :3].astype(float); f = np.asarray(o.tri_verts).astype(np.int64)
    fid = np.asarray(o.face_id).astype(np.int64); ri = np.asarray(o.run_index).astype(np.int64); ro = np.asarray(o.run_original_id).astype(np.int64)
    orig = np.repeat(ro, np.diff(ri) // 3); isu = orig == UID
    l = np.full(len(f), -1, np.int64); l[isu] = L[np.clip(fid[isu], 0, n - 1)]; cap = ~isu
    cap[isu] = capleft[np.clip(fid[isu], 0, n - 1)]          # the old glue faces (base sole, pot seat) stay glue faces
    newcap = ~isu
    if base is not None:                     # r8: base faces keep their own labels and glue flags
        isb = orig == base[0]; l[isb] = base[1]["l"][np.clip(fid[isb], 0, len(base[1]["f"]) - 1)]
        cap[isb] = base[1]["cap"][np.clip(fid[isb], 0, len(base[1]["f"]) - 1)].astype(bool); newcap[isb] = False
    cc = v[f].mean(1)
    po = 0 if name == "saint" else 1
    if name == "saint":                      # hidden glue faces: nearest saint-owned outer colour, never black (no extra head)
        src = ~newcap & (l != pal.BLACK) & (l >= 0)
        if newcap.any() and src.any(): l[newcap] = l[src][cKDTree(cc[src]).query(cc[newcap], workers=-1)[1]]
    else:
        l[newcap] = pal.BLACK
    ow = np.full(len(f), -1); ow[isu] = own[np.clip(fid[isu], 0, n - 1)]
    mv = ~cap & (ow >= 0) & (ow != po)
    ar_ = meshops.face_areas(v, f)
    rep[name + "_moved_outer_mm2"] = {pal.NAMES[k]: round(float(ar_[mv & (l == k)].sum()), 1) for k in range(7) if (mv & (l == k)).any()}
    np.savez(f"{OUTTAG}_{name}.npz", v=v, f=f.astype(np.int32), l=l.astype(np.int8), cap=cap, newcap=newcap)
    rep[name] = {"faces": len(f), "volume": round(M.volume(), 1), "bodies": len(M.decompose()), "topology": meshops.topology(f, len(v)),
                 "cap_mm2": round(float(meshops.face_areas(v, f[cap]).sum()), 1), "new_cut_mm2": round(float(meshops.face_areas(v, f[newcap]).sum()), 1)}
    print(name, rep[name], f"{time.time()-t0:.0f}s", flush=True)
if OPT.startswith("e"):   # cut the hip coil loops off the saint side as pieces that come off FORWARD (-y): a second heightfield
    # T = {y < g(x,z)} on the loops' columns; g = where the r5 serpent solid (incl. its glue faces) ends behind the loop
    # front, i.e. the old ball|drape interface.  Columns with saint surface in front of the loop are left out (the hand/pot).
    R5s = np.load("r5_saint.npz"); R5p = np.load("r5_serpent.npz")
    cs5 = R5s["v"][R5s["f"]].mean(1); cp5 = R5p["v"][R5p["f"]].mean(1)
    npn, _ = meshops.face_normals_areas(R5p["v"].astype(float), R5p["f"].astype(np.int64))
    def cols(cc): return (np.clip(np.floor((cc[:, 0] - X0) / G).astype(int), 0, NX - 1), np.clip(np.floor((cc[:, 2] - Z0) / G).astype(int), 0, NZ - 1))
    hips = [k for k in comps if 40 < zc_[k] < 75]
    gm = np.zeros(n, bool); gm[np.isin(cp, hips)] = True; gm &= big
    Bf = np.full((NX, NZ), np.inf); np.minimum.at(Bf, (ix[gm], iz[gm]), c[gm, 1])
    foot = np.isfinite(Bf)
    Sf = np.full((NX, NZ), np.inf); i5, k5 = cols(cs5); np.minimum.at(Sf, (i5, k5), cs5[:, 1])   # front-most r5 saint surface
    clash = foot & (Sf < Bf - 0.3)
    Br = np.full((NX, NZ), np.inf); i6, k6 = cols(cp5)
    ex = npn[:, 1] > 0.05
    # first rear-facing serpent surface behind the loop front, per column
    order = np.argsort(cp5[ex, 1]); ii, kk, yy = i6[ex][order], k6[ex][order], cp5[ex, 1][order]
    okb = yy > Bf[ii, kk] + 0.3
    np.minimum.at(Br, (ii[okb], kk[okb]), yy[okb])
    foot = foot & ~clash & np.isfinite(Br)
    foot = ndimage.binary_fill_holes(ndimage.binary_closing(ndimage.binary_dilation(foot, iterations=2), iterations=3)) & ~clash
    # smooth cut sheet (r6e v1 used the raw per-column Br: the cut broke out of the loop surface in speckles)
    Brf = np.where(np.isfinite(Br), Br, np.nan); okc = np.isfinite(Brf)
    _, (ii2, kk2) = ndimage.distance_transform_edt(~okc, return_indices=True); Brf = Brf[ii2, kk2]
    Bff = np.where(np.isfinite(Bf), Bf, np.nan); okf = np.isfinite(Bff)
    _, (ii3, kk3) = ndimage.distance_transform_edt(~okf, return_indices=True); Bff = Bff[ii3, kk3]
    gs = ndimage.gaussian_filter(Brf, 1.5 / G)
    gs = np.minimum(np.maximum(gs, Bff + 1.0), h - 0.2)
    g = np.where(foot, gs, -49.0)
    rep["e_loops"] = {"footprint_mm2": round(float(foot.sum() * G * G), 1), "clash_columns_mm2": round(float(clash.sum() * G * G), 1),
                      "depth_mm_p50_p95": [round(float(np.percentile((g - Bf)[foot], q)), 2) for q in (50, 95)]}
    Vg = np.stack([XX, g, ZZ], -1).reshape(-1, 3); Vg0 = Vg.copy(); Vg0[:, 1] = -50.0
    Tv = np.r_[Vg0, Vg]; Tf = np.r_[Ff, Fb, Fs]
    T = mk(Tv, Tf)
    if T.status() != m3.Error.NoError or T.volume() < 0: T = mk(Tv, Tf[:, ::-1])
    rep["e_loops"]["T_volume"] = round(T.volume(), 1)
    Balls = Saint ^ T; Saint = Saint - T
    pb = bodies(Balls); keepb = [p for p in pb if p.volume() >= 5.0]; back = [p for p in pb if p.volume() < 5.0]
    if back: Saint = m3.Manifold.batch_boolean([Saint] + back, m3.OpType.Add)
    ps = bodies(Saint)
    rep["e_loops"]["piece_volumes"] = [round(p.volume(), 1) for p in keepb]; rep["e_loops"]["saint_bodies"] = [round(p.volume(), 2) for p in ps[:6]]
    keepb = sorted(keepb, key=lambda p: p.bounding_box()[0])
    for p, nm in zip(keepb, ("loopL", "loopR", "loopC", "loopD")):
        out(p, nm)
OUTTAG = os.environ.get("R9_TAG", "r6" + OPT)
if OPT.startswith("b8"):
    C_ = np.load("r5_base.npz"); Mbase = mk(C_["v"], C_["f"], np.arange(len(C_["f"])))
    BID = int(np.asarray(Mbase.to_mesh().run_original_id)[0]); Serp = Serp + Mbase
    out(Saint, "saint"); out(Serp, "serpent", base=(BID, C_))
else:
    out(Saint, "saint"); out(Serp, "serpent")
rep["sec"] = round(time.time() - t0, 1)
json.dump(rep, open(f"{OUTTAG}_split.json", "w"), indent=1); print("done", rep["sec"])
