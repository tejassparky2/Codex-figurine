"""r8 strength (RULES 8.9) at the solid level: the saint's thin loop shelves/wedges (< 2R thick) go to part 1.
Voxelise the saint inside the loop boxes (manifold slices rasterised, VOX mm), T = S - opening(S, ball R) (the parts no
ball of radius R fits in = thinner than 2R), keep T components that touch part 1 (glue side) and lie in the loop boxes,
dilate D mm, mesh it (marching cubes) = K.  saint' = saint - K, part1' = part1 + (saint & K): the outer surface keeps its
exact triangles and labels (manifold face ids), only hidden glue faces are new.  Usage: r8_open.py SAINT PART1 OUTS OUTP"""
import sys, json, time
import numpy as np, manifold3d as m3
from scipy import ndimage
from skimage.measure import marching_cubes
from PIL import Image, ImageDraw
sys.path[:0] = ["../../../../scripts"]; import meshops, pal
t0 = time.time(); VOX, R, D, MINV, TH = 0.12, 0.6, 0.2, 1.0, 1.0
si, pi, so, po = sys.argv[1:5]
S = dict(np.load(si)); P = dict(np.load(pi))
def mk(v, f, fid):
    return m3.Manifold(m3.Mesh(vert_properties=np.array(v[:, :3], np.float32, order="C"), tri_verts=np.array(f, np.uint32, order="C"), face_id=np.ascontiguousarray(fid, np.uint32)))
nS, nP = len(S["f"]), len(P["f"])
MS = mk(S["v"], S["f"], np.arange(nS)); MP = mk(P["v"], P["f"], nS + np.arange(nP))
BOX = [(-56, -10), (10, 30), (30, 56)]; Y0, Y1, Z0_, Z1_ = -25.0, 30.0, 42.0, 70.0
rep = {"vox": VOX, "R": R, "dilate": D, "thicken": TH}; K = None; Gs = []
cent = S["v"][S["f"].astype(np.int64)].mean(1); sar = meshops.face_areas(S["v"], S["f"].astype(np.int64))
for bx in BOX:
    x0, x1 = bx; nx = int((x1 - x0) / VOX) + 1; ny = int((Y1 - Y0) / VOX) + 1; nz = int((Z1_ - Z0_) / VOX) + 1
    crop = MS ^ m3.Manifold.cube([x1 - x0 + 4, Y1 - Y0 + 4, Z1_ - Z0_ + 4]).translate([x0 - 2, Y0 - 2, Z0_ - 2])
    vol = np.zeros((nx, ny, nz), bool)
    for k in range(nz):
        polys = crop.slice(Z0_ + k * VOX).to_polygons()
        if not len(polys): continue
        im = Image.new("1", (ny, nx), 0)
        for p in polys:
            p = np.asarray(p); q = [((pp[1] - Y0) / VOX, (pp[0] - x0) / VOX) for pp in p]
            m_ = Image.new("1", (ny, nx), 0); ImageDraw.Draw(m_).polygon(q, fill=1)
            im = Image.fromarray(np.asarray(im) ^ np.asarray(m_))
        vol[:, :, k] = np.asarray(im)
    # opening by a ball of radius R via two distance transforms
    din = ndimage.distance_transform_edt(vol, sampling=VOX)
    core = din > R
    dcore = ndimage.distance_transform_edt(~core, sampling=VOX)
    opened = dcore <= R
    T = vol & ~opened
    # keep components that touch part 1 (thin because the joint cut them) - part 1 voxels within 2 voxels
    cropP = MP ^ m3.Manifold.cube([x1 - x0 + 4, Y1 - Y0 + 4, Z1_ - Z0_ + 4]).translate([x0 - 2, Y0 - 2, Z0_ - 2])
    volP = np.zeros_like(vol)
    for k in range(nz):
        polys = cropP.slice(Z0_ + k * VOX).to_polygons()
        if not len(polys): continue
        im = np.zeros((nx, ny), bool)
        for p in polys:
            p = np.asarray(p); q = [((pp[1] - Y0) / VOX, (pp[0] - x0) / VOX) for pp in p]
            m_ = Image.new("1", (ny, nx), 0); ImageDraw.Draw(m_).polygon(q, fill=1); im ^= np.asarray(m_)
        volP[:, :, k] = im
    nearP = ndimage.binary_dilation(volP, iterations=1)
    lab, n = ndimage.label(T)
    cnt = np.bincount(lab.ravel(), minlength=n + 1); cP = np.bincount(lab[T & nearP], minlength=n + 1)
    keep = np.flatnonzero((np.arange(n + 1) > 0) & (cnt * VOX**3 >= MINV) & (cP >= 0.15 * cnt))   # real shelves: >= MINV mm3, >= 15 % against part 1
    # components whose saint outer faces are not all black (the forearm back over the strip) stay on the saint and are
    # thickened from behind instead: the saint takes part-1 coil within TH mm of them (part 1 there is black coil)
    cs = cent[(cent[:, 0] > x0) & (cent[:, 0] < x1) & (cent[:, 1] > Y0) & (cent[:, 1] < Y1) & (cent[:, 2] > Z0_) & (cent[:, 2] < Z1_)]
    sel = np.flatnonzero((cent[:, 0] > x0) & (cent[:, 0] < x1) & (cent[:, 1] > Y0) & (cent[:, 1] < Y1) & (cent[:, 2] > Z0_) & (cent[:, 2] < Z1_))
    vi = np.clip(np.round((cent[sel] - [x0, Y0, Z0_]) / VOX).astype(int), 0, np.array(vol.shape) - 1)
    labd = ndimage.grey_dilation(lab, size=(3, 3, 3)); fl = labd[vi[:, 0], vi[:, 1], vi[:, 2]]
    colour = []
    for kk in keep:
        m_ = fl == kk; la_ = S["l"][sel[m_]]; arr_ = sar[sel[m_]]
        nb_ = arr_[np.isin(la_, [pal.SKIN, pal.RED])].sum(); rep.setdefault("comp_skin_red_mm2", []).append([round(float(nb_), 1), round(float(arr_.sum()), 1)])
        if nb_ > 2.0: colour.append(kk)   # part 1 prints black/orange/white/brown (+ red hem low): skin/red stay on the saint
    if "--move-all" in sys.argv: colour = []
    keep = np.array([kk for kk in keep if kk not in colour], int)
    # slide rule (saint leaves along -y): a component may go to part 1 only if no saint voxel stays BEHIND it (+y) in
    # any of its (x, z) columns - else part 1 would sit in front of saint material (undercut)
    Tall = np.isin(lab, keep); Srest = vol & ~Tall
    yi = np.arange(vol.shape[1])[None, :, None]
    lastS = np.where(Srest, yi, -1).max(1)                    # rear-most remaining saint voxel per column
    ok_ = []
    for kk in keep:
        C = lab == kk; firstC = np.where(C, yi, 10**6).min(1); colm = firstC < 10**6
        bad = int((lastS[colm] > firstC[colm] + 1).sum())
        if bad <= 2: ok_.append(kk)
        else: rep.setdefault("undercut_kept_on_saint_mm3", []).append(round(float(C.sum() * VOX**3), 1))
    keep = np.array(ok_, int)
    Tk = np.isin(lab, keep)
    if colour and "--move-only" in sys.argv:
        rep[f"box{x0}_{x1}_left_on_saint_mm3"] = round(float(np.isin(lab, colour).sum() * VOX**3), 1)
    if colour and "--move-only" not in sys.argv:
        Tc = np.isin(lab, colour)
        Gc = (ndimage.distance_transform_edt(~Tc, sampling=VOX) <= TH) & volP
        rep[f"box{x0}_{x1}_thicken"] = {"comps": len(colour), "thin_mm3": round(float(Tc.sum() * VOX**3), 1), "taken_from_part1_mm3": round(float(Gc.sum() * VOX**3), 1)}
        if Gc.any():
            Gp = np.pad(ndimage.distance_transform_edt(~Gc, sampling=VOX) <= 0.15, 1)
            vv, ff, _, _ = marching_cubes(Gp.astype(np.float32), 0.5); vv = (vv - 1) * VOX + np.array([x0, Y0, Z0_]); ff = ff[:, [0, 2, 1]]
            Mg = m3.Manifold(m3.Mesh(vert_properties=np.array(vv, np.float32, order="C"), tri_verts=np.array(ff, np.uint32, order="C")))
            if Mg.volume() < 0: Mg = m3.Manifold(m3.Mesh(vert_properties=np.array(vv, np.float32, order="C"), tri_verts=np.array(ff[:, [0, 2, 1]], np.uint32, order="C")))
            Gs.append(Mg)
    rep[f"box{x0}_{x1}"] = {"solid_mm3": round(float(vol.sum() * VOX**3), 1), "thin_mm3": round(float(T.sum() * VOX**3), 1), "thin_touching_part1_mm3": round(float(Tk.sum() * VOX**3), 1), "comps": int(len(keep))}
    print(bx, rep[f"box{x0}_{x1}"], rep.get(f"box{x0}_{x1}_thicken"), round(time.time() - t0, 1), flush=True)
    if not Tk.any(): continue
    Kd = ndimage.distance_transform_edt(~Tk, sampling=VOX) <= D
    Kd = np.pad(Kd, 1)
    vv, ff, _, _ = marching_cubes(Kd.astype(np.float32), 0.5)
    vv = (vv - 1) * VOX + np.array([x0, Y0, Z0_]); ff = ff[:, [0, 2, 1]]
    Mk = m3.Manifold(m3.Mesh(vert_properties=np.array(vv, np.float32, order="C"), tri_verts=np.array(ff, np.uint32, order="C")))
    if Mk.volume() < 0: ff = ff[:, [0, 2, 1]]; Mk = m3.Manifold(m3.Mesh(vert_properties=np.array(vv, np.float32, order="C"), tri_verts=np.array(ff, np.uint32, order="C")))
    K = Mk if K is None else K + Mk
    print(bx, rep[f"box{x0}_{x1}"], round(time.time() - t0, 1), flush=True)
moved = MS ^ K; S2 = MS - K; P2 = MP + moved
if Gs:
    Gm = m3.Manifold.batch_boolean(Gs, m3.OpType.Add); took = P2 ^ Gm; rep["thicken_taken_mm3"] = round(took.volume(), 1)
    S2 = S2 + took; P2 = P2 - Gm
# fragments: saint pieces cut loose -> part 1 when they touch it (else back to the saint); part-1 loose pieces -> saint
bs = sorted(S2.decompose(), key=lambda p: -p.volume()); frag = [b for b in bs[1:] if b.volume() < 200]
rep["saint_fragments"] = {"n": len(frag), "mm3": round(sum(b.volume() for b in frag), 2)}
if frag:
    Fm = m3.Manifold.batch_boolean(frag, m3.OpType.Add); S2 = m3.Manifold.batch_boolean([b for b in bs if b.volume() >= 200], m3.OpType.Add); P2 = P2 + Fm
bp = sorted(P2.decompose(), key=lambda p: -p.volume()); pf = [b for b in bp[1:] if b.volume() < 200]
rep["part1_fragments"] = {"n": len(pf), "mm3": round(sum(b.volume() for b in pf), 2)}
if pf:   # dust (< 0.5 mm3) is dropped; bigger loose pieces go to the saint
    P2 = m3.Manifold.batch_boolean([b for b in bp if b.volume() >= 200], m3.OpType.Add)
    big = [b for b in pf if b.volume() >= 0.5]
    if big: S2 = S2 + m3.Manifold.batch_boolean(big, m3.OpType.Add)
bs = sorted(S2.decompose(), key=lambda p: -p.volume()); dust = [b for b in bs[1:] if b.volume() < 0.5]
rep["saint_dust_dropped_mm3"] = round(sum(b.volume() for b in dust), 3)
if dust: S2 = m3.Manifold.batch_boolean([b for b in bs if b.volume() >= 0.5], m3.OpType.Add)
rep["moved_mm3"] = round(moved.volume(), 1)
def out(M, name, fn, src):
    o = M.to_mesh(); v = np.asarray(o.vert_properties)[:, :3].astype(float); f = np.asarray(o.tri_verts).astype(np.int64)
    fid = np.asarray(o.face_id).astype(np.int64); ri = np.asarray(o.run_index).astype(np.int64); ro = np.asarray(o.run_original_id).astype(np.int64)
    orig = np.repeat(ro, np.diff(ri) // 3)
    idS = int(np.asarray(MS.to_mesh().run_original_id)[0]); idP = int(np.asarray(MP.to_mesh().run_original_id)[0])
    isS = (orig == idS) & (fid < nS); isP = (orig == idP) & (fid >= nS)
    l = np.full(len(f), pal.BLACK, np.int64); cap = np.ones(len(f), bool); newcap = np.ones(len(f), bool)
    l[isS] = S["l"][fid[isS]]; cap[isS] = S["cap"][fid[isS]]; newcap[isS] = S["newcap"][fid[isS]]
    l[isP] = P["l"][fid[isP] - nS]; cap[isP] = P["cap"][fid[isP] - nS]; newcap[isP] = P["newcap"][fid[isP] - nS]
    new = ~(isS | isP)
    if name == "saint" and new.any():        # new hidden glue faces on the saint: nearest saint outer colour, never black
        from scipy.spatial import cKDTree
        cc = v[f].mean(1); src_ = ~cap & ~newcap & (l != pal.BLACK)
        l[new] = l[src_][cKDTree(cc[src_]).query(cc[new], workers=-1)[1]]
    rep[name] = {"faces": int(len(f)), "volume": round(M.volume(), 1), "bodies": len(M.decompose()), "new_glue_mm2": round(float(meshops.face_areas(v, f)[new].sum()), 1)}
    np.savez(fn, v=v, f=f.astype(np.int32), l=l.astype(np.int8), cap=cap, newcap=newcap)
out(S2, "saint", so, S); out(P2, "part1", po, P)
rep["sec"] = round(time.time() - t0, 1)
print(json.dumps(rep)); json.dump(rep, open(so.replace(".npz", "_open.json"), "w"), indent=1)
