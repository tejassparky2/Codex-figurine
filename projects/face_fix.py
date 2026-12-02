"""Face finishing for the Pixar couples, after maroon_paint.py and before maroon_refine.py (user rules, 2026-11-18).

Run inside <job>/print_maroon*:  python ../../face_fix.py         (edits labels_true.npy in place, keeps a backup)
- Eyes: each eye found from its eye-white pieces; iris = perfect disc on the eyeball (centre/radius fitted to the
  brown iris ring of Tripo's texture) -> solid black; eyelid skin inside the disc stays skin; eye white = white with
  no skin holes; one round white shine dot (upper side of the iris).
- Mouths: NEVER black. Dark inside the lips -> red, pale -> white (teeth). Groom: the strip between moustache and
  teeth becomes teeth (moustache sits on the teeth, as in the art).
- Hair edges: the thin skin-coloured rim along the hair (bride's face outline, sideburns) -> black.
- Brows / hair: skin specks enclosed by black -> black.
"""
import os, sys, numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, '../../../scripts'); import meshutil, colorspace

W, K, R, M, S, G = range(6); NP = 6
d = np.load('bust_r.npz'); v, f = d['v'], d['f']; vc = d['c'].astype(float)
if os.path.exists('labels_true_before_facefix.npy') and os.environ.get('FRESH') != '1':
    lab = np.load('labels_true_before_facefix.npy').astype(np.int64)
else:
    lab = np.load('labels_true.npy').astype(np.int64); np.save('labels_true_before_facefix.npy', lab.astype(np.int32))
n = len(f); cen = v[f].mean(1); z = cen[:, 2]; area = meshutil.face_areas(v, f)
tex = colorspace.srgb_to_lab(vc[f].mean(1)); tL = tex[:, 0]; tC = np.hypot(tex[:, 1], tex[:, 2]); th = np.degrees(np.arctan2(tex[:, 2], tex[:, 1])) % 360
tree = cKDTree(cen)
fn_ = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); fn_ /= np.linalg.norm(fn_, axis=1)[:, None] + 1e-12
e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); key = np.sort(e, 1); fid = np.tile(np.arange(n), 3)
o = np.lexsort((key[:, 1], key[:, 0])); k2 = key[o]; same = (k2[1:] == k2[:-1]).all(1); ea, eb = fid[o][:-1][same], fid[o][1:][same]
def comps():
    m = lab[ea] == lab[eb]
    nc, cid = connected_components(coo_matrix((np.ones(m.sum()), (ea[m], eb[m])), shape=(n, n)), directed=False)
    carea = np.bincount(cid, area, nc); clab = np.zeros(nc, int); clab[cid] = lab; dd = ~m
    bc = np.bincount(np.r_[cid[ea[dd]] * NP + lab[eb[dd]], cid[eb[dd]] * NP + lab[ea[dd]]], minlength=nc * NP).reshape(nc, NP).astype(float)
    fr = bc / np.maximum(bc.sum(1, keepdims=True), 1)
    ccen = np.stack([np.bincount(cid, area * cen[:, k], nc) for k in range(3)], 1) / np.maximum(carea, 1e-12)[:, None]
    return cid, nc, carea, clab, bc, fr, ccen
def near(mask, r):
    idx = np.nonzero(mask)[0]
    return np.isfinite(cKDTree(cen[idx]).query(cen, distance_upper_bound=r)[0]) if len(idx) else np.zeros(n, bool)
def say(msg, k): print('%-55s %8d faces' % (msg, k), flush=True)
head = z > 80

# ---------------- lips and eyes
cid, nc, carea, clab, bc, fr, ccen = comps()
lip_c = (clab == R) & (carea >= 3) & (ccen[:, 2] > 80) & (fr[:, S] + fr[:, W] + fr[:, K] >= 0.8)
white_c = (clab == W) & (carea >= 0.4) & (carea < 40) & (ccen[:, 2] > 85) & (fr[:, K] >= 0.15)
# eye whites are not teeth: farther than 3 mm from any lip-sized red region below them
lipf = lip_c[cid]
lip_tree = cKDTree(cen[lipf]) if lipf.any() else None
cand = np.nonzero(white_c)[0]
if lip_tree is not None:
    dl, _ = lip_tree.query(ccen[cand]); cand = cand[dl > 3.0]
# cluster eye-white pieces into eyes (pieces of one eye lie within 7 mm)
eyes = []
for c in cand[np.argsort(-carea[cand])]:
    for e_ in eyes:
        if np.linalg.norm(ccen[c] - e_['c']) < 7.0: e_['m'].append(c); break
    else: eyes.append({'c': ccen[c].copy(), 'm': [c]})
eyes = [e_ for e_ in eyes if sum(carea[m] for m in e_['m']) >= 1.5]
for e_ in eyes: e_['wf'] = np.nonzero(np.isin(cid, e_['m']))[0]       # this eye's white faces at detection time
print('eyes found: %d' % len(eyes))
dots = 0; irisn = 0; scl = 0
for e_ in eyes:
    # eye zone: faces within 2.8 mm of this eye's white pieces (and 4.5 mm of their centre)
    wf = np.isin(cid, e_['m']); ec = (cen[wf] * area[wf, None]).sum(0) / area[wf].sum()
    reg = np.array(tree.query_ball_point(ec, 4.5))
    reg = reg[np.isfinite(cKDTree(cen[wf]).query(cen[reg], distance_upper_bound=2.8)[0])]
    # texture decides inside the eye: brown iris / dark pupil+lashes -> black; grey-white -> white; highlight -> white
    iris_t = ((tL[reg] < 50) & (tC[reg] >= 12) & (th[reg] > 25) & (th[reg] < 85)) | (tL[reg] < 25) |              ((tL[reg] < 58) & (tC[reg] >= 15) & (th[reg] > 25) & (th[reg] < 50))
    white_t = ((tL[reg] >= 66) & (tC[reg] < 18)) | ((tL[reg] >= 60) & (tC[reg] < 12))     # eye white; the faint grey-brown iris rim (L 40-55) stays iris
    k_ = reg[iris_t & (lab[reg] != R)]; w_ = reg[white_t & (lab[reg] != R)]
    lab[k_] = K; lab[w_] = W; irisn += len(k_); scl += len(w_)
    hl = reg[(tL[reg] >= 80) & (tC[reg] < 15)]
    dots += int(len(hl) > 0)
    print('   eye at x %5.1f z %5.1f: %d black, %d white (incl. %d highlight)' % (ec[0], ec[2], len(k_), len(w_), len(hl)))
say('eyes: iris / pupil / lashes from texture -> black', irisn); say('eyes: whites + highlights from texture -> white', scl); say('eyes with a highlight', dots)
cid, nc, carea, clab, bc, fr, ccen = comps()
eye_zone = np.zeros(n, bool)
for e_ in eyes: eye_zone[tree.query_ball_point(e_['c'], 6.0)] = True
k_ = (clab == S) & (carea < 6) & (fr[:, W] + fr[:, K] >= 0.9) & eye_zone[np.r_[[0]] * 0 + np.argmax(np.eye(1))] if False else None
hole = (clab == S) & (carea < 6) & (fr[:, W] + fr[:, K] >= 0.9)
hole_f = hole[cid] & eye_zone; lab[hole_f] = np.where(tL[hole_f] >= 60, W, K); say('skin holes inside eyes -> white / black', int(hole_f.sum()))

# ---------------- mouths: never black
cid, nc, carea, clab, bc, fr, ccen = comps()
lip_c = (clab == R) & (carea >= 3) & (ccen[:, 2] > 80) & (fr[:, S] + fr[:, W] + fr[:, K] >= 0.8)
if eyes:
    eye_z = {np.sign(e_['c'][0]): e_['c'][2] for e_ in eyes}
    lz = np.array([eye_z.get(np.sign(ccen[c, 0]), 999) for c in range(nc)])
    lip_c &= ccen[:, 2] < lz - 3                                # lips are below that person's eyes (not bindi / tilak)
lipf = lip_c[cid]; mz = near(lipf, 2.0) & head
groom_side = cen[:, 0] > 7          # bride mouth spans x -12..3 mm, groom mouth 12..32 mm
# bride: every black face at her mouth; groom: only reddish-dark mouth faces or faces between teeth and lips
_tw = near((lab == W) & mz, 1.0); _tl = near(lipf, 1.0)
km = mz & (lab == K) & (~groom_side | ((tC >= 20) & (th < 50)) | (_tw & _tl))
teethlike = (tL >= 70) & (tC < 20); skinlike_t = (tC >= 20) & (th > 42) & (th < 64) & (tL >= 50)
lab[km & teethlike] = W; lab[km & skinlike_t & ~teethlike] = S; lab[km & ~teethlike & ~skinlike_t] = R
say('black inside mouths -> red / white / skin', int(km.sum()))
# groom: strip between moustache and teeth -> teeth
cid, nc, carea, clab, bc, fr, ccen = comps()
teeth = (lab == W) & mz
must = (lab == K) & groom_side & head
if teeth.any() and must.any():
    up = mz & groom_side & (lab == R) & near(teeth, 1.2) & near(must, 1.2)
    tz = np.median(z[teeth & groom_side]) if (teeth & groom_side).any() else 0
    up &= z > tz; lab[up] = W; say('groom upper-lip strip -> teeth', int(up.sum()))
    tmax = np.percentile(z[teeth & groom_side], 95) if (teeth & groom_side).any() else 999
    up2 = np.nonzero(mz & groom_side & (lab == R) & (z > tmax - 0.4))[0]
    if len(up2):
        dk = cKDTree(cen[must]).query(cen[up2])[0]; dw = cKDTree(cen[teeth]).query(cen[up2])[0]
        lab[up2] = np.where(dk < dw, K, W); say('groom red above the teeth -> moustache / teeth', len(up2))
# groom: black set back inside the mouth (deeper than the nearest lip surface by > 0.25 mm) -> red
kk = np.nonzero(mz & groom_side & (lab == K))[0]
lipi = np.nonzero(lipf & groom_side)[0]
if len(kk) and len(lipi):
    _, j = cKDTree(cen[lipi][:, [0, 2]]).query(cen[kk][:, [0, 2]])
    deep = cen[kk, 1] > cen[lipi[j], 1] + 0.25
    tg = np.nonzero((lab == W) & mz & groom_side)[0]
    if len(tg):
        x0_, x1_ = np.percentile(cen[tg, 0], [3, 97]); ztop = np.percentile(z[tg], 97)
        lowlip = cen[lipi[j], 2]
        between = (cen[kk, 0] > x0_) & (cen[kk, 0] < x1_) & (z[kk] < ztop) & (z[kk] > lowlip - 0.3) & near((lab == W) & mz, 1.8)[kk]
        deep &= between
    lab[kk[deep]] = R; say('groom: black between teeth and lower lip -> red', int(deep.sum()))
cid, nc, carea, clab, bc, fr, ccen = comps()
sk_in = (clab == S) & (carea < 4) & (fr[:, W] + fr[:, R] + fr[:, K] >= 0.9)
f_in = sk_in[cid] & mz; lab[f_in] = W; say('skin specks inside mouths -> white', int(f_in.sum()))

# ---------------- hair edges and brow specks
cid, nc, carea, clab, bc, fr, ccen = comps()
hair = ((clab == K) & (carea > 300))[cid] & head
protect = near(lab == W, 1.5) | near(lab == R, 1.5) | near(lab == G, 0.4) | eye_zone
rim = (lab == S) & near(hair, 0.55) & ~protect & head
lab[rim] = K; say('skin rim along hair edges -> black', int(rim.sum()))
cid, nc, carea, clab, bc, fr, ccen = comps()
sp = ((clab == S) & (carea < 3) & (fr[:, K] >= 0.85))[cid] & head & ~mz
lab[sp] = K; say('skin specks inside brows / hair -> black', int(sp.sum()))
# groom soul patch / chin hair below the lower lip reads reddish-brown -> black; pale skin wrongly white near the
# groom's mouth -> skin
cid, nc, carea, clab, bc, fr, ccen = comps()
glip = lipf & groom_side
if glip.any():
    lipbot = np.percentile(z[glip], 3); lx0, lx1 = np.percentile(cen[glip, 0], [2, 98])
    sp_ = (np.isin(clab, (R, M)) & (carea < 25) & (ccen[:, 2] < lipbot) & (ccen[:, 0] > lx0) & (ccen[:, 0] < lx1) & (fr[:, K] + fr[:, S] >= 0.5))[cid] & head
    lab[sp_] = K; say('groom chin hair (soul patch) -> black', int(sp_.sum()))
cid, nc, carea, clab, bc, fr, ccen = comps()
pw = (lab == W) & groom_side & near(glip, 4.0) & (tC >= 20) & (th > 40) & (th < 64) & (tL < 80) if glip.any() else np.zeros(n, bool)
lab[pw] = S; say('skin read as white around the groom mouth -> skin', int(pw.sum()))
# groom mouth surround (within 4 mm of his lips): re-read straight from the (de-lit) texture, last word
if glip.any():
    zone = near(glip, 4.0) & groom_side & head
    zi = np.nonzero(zone)[0]
    Lz, Cz, hz = tL[zi], tC[zi], th[zi]
    newl = np.full(len(zi), -1)
    newl[(Cz >= 20) & (hz > 42) & (hz < 64) & (Lz >= 50)] = S                     # skin
    newl[(Lz < 40) & (Cz < 42)] = K                                              # beard, moustache, soul patch
    newl[((Cz >= 45) & (hz < 46)) | ((hz < 45) & (Cz >= 35) & (Lz >= 40))] = R    # lips / inner mouth
    newl[(Lz >= 70) & (Cz < 20)] = W                                             # teeth
    ok_ = newl >= 0; lab[zi[ok_]] = newl[ok_]; say('groom mouth surround re-read from texture', int(ok_.sum()))
    inner = zone & (lab == S) & near(zone & (lab == W), 1.0) & near(zone & (lab == R), 1.0)
    lab[inner] = R; say('groom inner mouth (skin between teeth and lip) -> red', int(inner.sum()))
cid, nc, carea, clab, bc, fr, ccen = comps()
rb = ((clab == R) & (carea < 6) & (fr[:, K] >= 0.5))[cid] & head
lab[rb] = K; say('red specks in beard / hair -> black', int(rb.sum()))
# raised brows: paint the whole sculpted relief black (texture black stops short of the raised edge -> skin rim)
from scipy.sparse import csr_matrix, diags
nv = len(v); evv = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
Aa = csr_matrix((np.ones(2 * len(evv)), (np.r_[evv[:, 0], evv[:, 1]], np.r_[evv[:, 1], evv[:, 0]])), shape=(nv, nv)); Aa.data[:] = 1
Aa = diags(1.0 / np.asarray(Aa.sum(1)).ravel()) @ Aa
vs = v.copy()
for _ in range(25): vs = Aa @ vs
vn = np.zeros((nv, 3)); fnn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
for k in range(3): np.add.at(vn, f[:, k], fnn)
vn /= np.linalg.norm(vn, axis=1)[:, None] + 1e-12
hgt = ((v - vs) * vn).sum(1)[f].mean(1)                 # > 0 on raised relief
cid, nc, carea, clab, bc, fr, ccen = comps()
eye_cz = np.array([e_['c'] for e_ in eyes]) if eyes else np.zeros((0, 3))
def _above_eye(c):
    if not len(eye_cz): return True
    j = np.argmin(np.linalg.norm(eye_cz[:, [0, 2]] - c[[0, 2]], axis=1)); return c[2] > eye_cz[j, 2] + 2.0
brow_c = (clab == K) & (carea >= 2) & (carea < 80) & (ccen[:, 2] > 85) & (fr[:, W] == 0) & np.array([_above_eye(ccen[c]) for c in range(nc)])
brow_f = brow_c[cid]
grow = 0
for _ in range(6):                                       # grow brows over the raised rim, 0.25 mm per step
    cand = (lab == S) & head & near(brow_f, 0.25) & (hgt > 0.04) & ~near(lab == W, 0.8) & ~near(lab == R, 0.8)
    lab[cand] = K; brow_f |= cand; grow += int(cand.sum())
say('raised brow rims -> black', grow)
# clean eyes (user: "fix eyes"): inside each eye opening -> round black iris + white eye white + round shine dot.
# Opening = this eye's white + black faces that are not the upper lash line (black with eyelid skin just above it).
# Iris circle: centre = pupil/iris core below the lash line, radius = median distance from that centre to the
# iris / eye-white boundary (clamped 1.6-2.8 mm). Fitted in the eye's tangent plane.
dots_added = 0
for e_ in eyes:
    reg = np.array(tree.query_ball_point(e_['c'], 4.8))
    wnear = reg[lab[reg] == W]
    if len(wnear) < 5: continue
    wc = (cen[wnear] * area[wnear, None]).sum(0) / area[wnear].sum()
    kreg = reg[lab[reg] == K]
    skin_r = reg[lab[reg] == S]
    if len(kreg) < 20 or len(skin_r) < 5: continue
    # lash line: black faces with eyelid skin within 0.45 mm ABOVE them
    dsk, jsk = cKDTree(cen[skin_r]).query(cen[kreg], k=8, distance_upper_bound=0.45)
    lash = np.zeros(len(kreg), bool)
    for kk in range(8):
        ok_ = np.isfinite(dsk[:, kk]); lash[ok_] |= z[skin_r[np.minimum(jsk[ok_, kk], len(skin_r) - 1)]] > z[kreg[ok_]] + 0.05
    lash &= z[kreg] > wc[2] - 0.5                        # only the upper lid
    irisk = kreg[~lash]
    irisk = irisk[np.isfinite(cKDTree(cen[wnear]).query(cen[irisk], distance_upper_bound=3.2)[0])]
    if len(irisk) < 20: print('   eye near x %.1f: no iris' % e_['c'][0]); continue
    # keep only the part of (white + non-lash black) that is CONNECTED on the surface to this eye's white pieces
    # (stops the search spilling onto the other person's hair or the brow)
    cand_m = np.zeros(n, bool); cand_m[wnear] = True; cand_m[irisk] = True
    em = cand_m[ea] & cand_m[eb]
    _nc, _cl = connected_components(coo_matrix((np.ones(em.sum()), (ea[em], eb[em])), shape=(n, n)), directed=False)
    seed = np.zeros(n, bool); seed[e_['wf']] = True; seed &= cand_m
    if not seed.any(): seed[wnear[np.argmin(np.linalg.norm(cen[wnear] - e_['c'], axis=1))]] = True
    keep_c = np.unique(_cl[seed]); conn = cand_m & np.isin(_cl, keep_c)
    wnear = wnear[conn[wnear]]; irisk = irisk[conn[irisk]]
    opening = np.r_[wnear, irisk]
    pc = cen[opening].mean(0); U_, S_, Vt = np.linalg.svd(cen[opening] - pc)
    ax1, ax2 = Vt[0], Vt[1]
    nonk = reg[lab[reg] != K]
    core = irisk[cKDTree(cen[nonk]).query(cen[irisk])[0] > 0.6] if len(nonk) else irisk
    if len(core) < 5: core = irisk
    c0 = (cen[core] * area[core, None]).sum(0) / area[core].sum()
    # radius from the iris / white boundary (centre = iris core below the lash line)
    fit_ok = False
    dwk = cKDTree(cen[wnear]).query(cen[irisk])[0]
    rim = irisk[dwk < 0.3]
    rel = cen[rim] - c0
    r = float(np.clip(np.median(np.hypot(rel @ ax1, rel @ ax2)) if len(rim) >= 8 else 2.2, 1.6, 2.8))
    # ART-STYLE placement (user: eyes must look like the art, i.e. at the viewer): the iris is a circle in the FRONT
    # view (x, z), centred in the eye opening, diameter 80 % of the opening height; shine dot upper-right.
    op = opening; fx, fz = cen[op, 0], cen[op, 2]; wgt = area[op]
    zlo_, zhi_ = np.percentile(fz, [3, 97]); xlo_, xhi_ = np.percentile(fx, [3, 97])
    c0 = np.array([np.average(fx, weights=wgt), 0.0, 0.5 * (zlo_ + zhi_)])
    r = float(np.clip(0.40 * (zhi_ - zlo_), 1.2, 2.8))
    r = min(r, 0.45 * (xhi_ - xlo_))
    ax1 = np.array([1.0, 0, 0]); ax2 = np.array([0, 0, 1.0])
    relo = cen[opening] - c0; d2 = np.hypot(relo @ ax1, relo @ ax2)
    lab[opening[d2 <= r]] = K
    outs = opening[d2 > r]
    lab[outs[tL[outs] >= 22]] = W                         # eye white; near-black lashes / lid lines stay black
    dr = max(0.6, 0.3 * r)
    dc = c0 + np.array([0.30 * r, 0, 0.32 * r])
    reld = cen[opening] - dc
    dot = opening[(np.hypot(reld[:, 0], reld[:, 2]) <= dr) & (d2 <= r - 0.1)]
    lab[dot] = W; dots_added += 1
    print('   clean eye at x %5.1f z %5.1f: iris r %.2f mm (%s), opening %d faces, lash %d, dot %d' % (c0[0], c0[2], r, 'circle fit' if fit_ok else 'fallback', len(opening), int(lash.sum()), len(dot)))
say('round shine dots added', dots_added)
# ---------------- DECAL EYES (user reference prints, projects/style_reference/printed_eyes_example*.jpg):
# clean almond eye = white, thin black outline (thicker on top, thickest for the bride), round black iris touching
# the top line, small white shine dot upper-right. Drawn in each eye's own frame (u = right, v = up) on the
# sculpted eye: the ellipse is fitted to the eye opening (white + iris faces) found above.
decal_n = 0
fits = []
for e_ in eyes:
    reg0 = np.array(tree.query_ball_point(e_['c'], 6.0))
    cand_m = np.zeros(n, bool); cand_m[reg0[np.isin(lab[reg0], (W, K))]] = True
    em = cand_m[ea] & cand_m[eb]
    _nc, _cl = connected_components(coo_matrix((np.ones(em.sum()), (ea[em], eb[em])), shape=(n, n)), directed=False)
    seed = np.zeros(n, bool); seed[e_['wf']] = True; seed &= cand_m
    if not seed.any(): continue
    conn = cand_m & np.isin(_cl, np.unique(_cl[seed]))
    opn = reg0[conn[reg0]]
    opn = opn[np.isfinite(cKDTree(cen[e_['wf']]).query(cen[opn], distance_upper_bound=3.2)[0])]
    # drop the lash band: dark (texture L < 25) black faces within 0.5 mm of eyelid skin
    skn = reg0[lab[reg0] == S]
    if len(skn):
        nearskin = np.isfinite(cKDTree(cen[skn]).query(cen[opn], distance_upper_bound=0.5)[0])
        opn = opn[~((lab[opn] == K) & (tL[opn] < 25) & nearskin)]
    if len(opn) < 30: continue
    nrm = (fn_[opn] * area[opn, None]).sum(0); nrm /= np.linalg.norm(nrm)
    upv = np.array([0, 0, 1.0]); uax = np.cross(upv, nrm); uax /= np.linalg.norm(uax); vax = np.cross(nrm, uax)
    cc = (cen[opn] * area[opn, None]).sum(0) / area[opn].sum()
    U = (cen[opn] - cc) @ uax; V = (cen[opn] - cc) @ vax
    a_ = 2.0 * np.sqrt(np.average(U ** 2, weights=area[opn])); b_ = 2.0 * np.sqrt(np.average(V ** 2, weights=area[opn]))
    fits.append(dict(reg0=reg0, nrm=nrm, uax=uax, vax=vax, cc=cc, a=a_, b=b_, bride=cc[0] < 7, front=-nrm[1], opn=opn))
# both eyes of a person get the size of that person's most camera-facing eye; almond aspect >= 1.2
for who in (True, False):
    grp = [q for q in fits if q['bride'] == who]
    if not grp: continue
    ref = max(grp, key=lambda q: q['front'])
    A, B = ref['a'], min(ref['b'], ref['a'] / 1.2)
    for q in grp: q['a'], q['b'] = A, B
for q in fits:
    reg0, nrm, uax, vax, cc, bride = q['reg0'], q['nrm'], q['uax'], q['vax'], q['cc'], q['bride']
    opn = q['opn']
    U = (cen[opn] - cc) @ uax; V = (cen[opn] - cc) @ vax
    vlo, vhi = np.percentile(V, [4, 96]); ulo, uhi = np.percentile(U, [4, 96])
    b_ = 0.5 * (vhi - vlo); a_ = 0.5 * (uhi - ulo); vc = 0.5 * (vhi + vlo); uc = 0.5 * (uhi + ulo)
    rel = cen[reg0] - cc; uu = rel @ uax; vv = rel @ vax; dd = rel @ nrm
    zone = ((fn_[reg0] @ nrm) > 0.1) & (np.abs(dd) < 2.5) & ~np.isin(lab[reg0], (R, G, M))
    in_opn = np.isin(reg0, opn)
    # outline: skin / lash faces hugging the socket edge; thicker along the top lid
    dist = cKDTree(cen[opn]).query(cen[reg0])[0]
    t = np.where(vv > vc, 0.9 if bride else 0.65, 0.2)
    outline = zone & ~in_opn & (dist <= t)
    clear = zone & ~in_opn & (dist > t) & (dist <= t + 0.9) & (lab[reg0] == K) & (vv < vhi + 1.2)
    ri = min(1.0 * b_, 0.68 * a_); ic = np.array([uc, vc + 0.04 * b_])     # art: iris spans the eye height
    iris = in_opn & ((uu - ic[0]) ** 2 + (vv - ic[1]) ** 2 <= ri ** 2)
    dr_ = 0.26 * ri; dcen = ic + np.array([0.36 * ri, 0.36 * ri])
    dot = iris & ((uu - dcen[0]) ** 2 + (vv - dcen[1]) ** 2 <= dr_ ** 2)
    if os.environ.get('BLANK_EYES') == '1':                # user paints irises in the slicer: eye = plain white
        iris[:] = False; dot[:] = False
    lab[reg0[clear]] = S; lab[reg0[in_opn]] = W; lab[reg0[outline]] = K; lab[reg0[iris]] = K; lab[reg0[dot]] = W
    decal_n += 1
    print('   socket eye at x %5.1f z %5.1f: opening %.2f x %.2f mm, iris r %.2f, %s' % (cc[0], cc[2], 2 * a_, 2 * b_, ri, 'bride' if bride else 'groom'))
say('decal eyes drawn', decal_n)
np.save('labels_true.npy', lab.astype(np.int32)); print('saved labels_true.npy (backup labels_true_before_facefix.npy)')
