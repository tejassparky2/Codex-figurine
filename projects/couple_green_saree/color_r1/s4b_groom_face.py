"""color_r1b stage 4b: HIS EYES AND BROWS designed in his face frame on the sculpt (coordinator r1b items 2 + 3;
LESSONS Top-15 #2 and #5; RULES 4.10).  Runs after s4_glasses (needs its frame mask) and before s5_body.

Face frame = work/frames.json 'groom' (yaw 16.4, roll -10.7), camera along -normal, his glasses HIDDEN (s4 mask), a
near-ortho GPU id render (fov 1 deg, 80 px/mm) gives per pixel the exact surface point -> (a, b, h) in the frame.

EYES (one mirrored almond, mirror-symmetric gaze):
  - each opening = the convex hull of face_trace's traced eye white (traced on the sculpt: eyeball sphere + crease
    min-cut, 4.02 x 1.68 mm both sides in r1); the two openings' signed distance fields are averaged with the right
    one mirrored about the mirror line (midpoint of the two openings), blurred 0.04 mm -> ONE almond, used mirrored on
    both sides (r1: the irises sat at each eye's own opening middle / bottom lid, so they looked at different points);
  - iris: radius 0.58 x the almond height when the opening is < 1.8 mm (RULES 4.10 narrow branch, with a 0.4 mm lash),
    else 0.8 x; centre = the almond's centre (between its corners, mid-height at that column) -> both irises
    mirror-symmetric about the face's mirror plane = gaze along his head direction (RULES 4.10: "Gaze = the head's
    direction ... mirror-symmetric about [the mirror plane]");  no catchlight;
  - lash: band on the upper arc from 0.5 mm off the inner corner to 0.15 mm past the outer corner, LASH_IN 0.45 mm at
    the iris centre widening to LASH_OUT 0.65 mm at the outer corner (the art's lash line thickens outward), tips
    opened 0.18 mm (r1b leaks: the 0.40 mm lash alone, past the iris, read as autocheck strands of 0.53-0.93 mm2 on
    both people, and its tapered tail as a flick);
  - eye white = almond minus iris; only the LOWER horns (white thinner than 2 x WOPEN between the iris and the lower
    lid: her inner-corner strand, 0.7 mm2) go to the lid skin; the upper horns stay white (v3-v5 opened both / made
    them black: the iris merged with the lash into a block, face/bride_eyes_v3..v5.png); pieces < WMIN merge.
BROWS (designed pads on the sculpted brow ridge, like brow_trace):
  - pad = relief above a 0.4 mm Gaussian membrane > 0.05 mm in the brow band, the upper component per side (the
    lower one is the upper lid fold), grown to the foot (relief > 0, within 0.15 mm) so the pad WALLS are painted,
    outline smoothed (SDF blur 0.08 mm); each side follows its own clay (the sculpt is near-symmetric: centres at
    -/+3.7 mm), not a mirrored copy (owner: brows follow the clay).
Every outline is a conforming cut (face_trace.cut_split) on the field sampled at the vertices' projections; labels
change only on the person's faces in the eye / brow windows that lie within DEPTH_E / DEPTH_B mm behind the front
surface (the height map), never on the frame, hair or other person.  v1 used a front-facing test (normal.en > 0.1 and
within 0.3 mm): the steep lid-crease and brow-wall faces and the underside of the lid fold kept their r1 black, which
showed as lash spikes and a stray flick from above (bride_eyes_v1.png); the depth-only test projects the design down the
camera axis onto them as well.
Faces in those windows that were black / white from the texture or r1 and fall outside the new design -> skin.
HER EYES (r1b, Top-15 #2 for both people): the same one-mirrored-almond eye design in her face frame (frames.json
'bride', yaw -12.7); her brows stay face_trace's clay pads (smooth already in r1), so only her eye windows change.
usage: s4b_groom_face.py glasses.npz out.npz [--who groom,bride]"""
import sys, json, time
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H)); sys.path.insert(0, str(H / "face")); sys.path.insert(0, str(H.parents[2] / "scripts"))
import numpy as np
from scipy import ndimage as ndi
from skimage.morphology import convex_hull_image
import job, hmap, ffcam
from face_trace import cut_split

PPM, HALF, AB = 80, 7.0, (0.0, 1.2)
LASH, BLUR_EYE = 0.40, 0.04
# r1b leaks: a 0.40 mm lash alone (outer third, where the iris does not touch it) read as autocheck strands
# (0.53-0.93 mm2, both people) and its tapered tail past the outer corner as a flick; the art has a lash line that
# thickens to the outer corner -> width LASH_IN at the iris centre to LASH_OUT at the outer corner, tips opened.
LASH_IN, LASH_OUT, LASH_OPEN = 0.45, 0.65, 0.18
# eye-white pieces: horns where the clipped iris meets the lids (strands) opened with WOPEN; pieces < WMIN mm2 merge
# into the lid (coordinator r1b item 5); removed pixels next to the iris -> iris black, at the corners -> lid skin
WOPEN, WMIN, HORN = 0.22, 0.5, 0.3
BROW_MEMB, BROW_T, BROW_GROW, BLUR_BROW = 0.4, 0.05, 0.15, 0.08
DEPTH_E, DEPTH_B = 1.0, 0.6     # design depth below the front surface (mm), eyes / brows
BROW_HMAX = 1.25                # a pad is at most this tall (mm) per column


def sdf(m, ppm):
    return (ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)) / ppm


def disk(r_px):
    r = max(1, int(round(r_px)))
    y, x = np.mgrid[-r:r + 1, -r:r + 1]
    return x * x + y * y <= r * r


def main(src, dst, whos=("groom", "bride")):
    z = dict(np.load(src))
    V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
    per = z["person"].astype(np.int8); prot = z["protect"].astype(bool)
    gl = np.load(src.replace(".npz", "_glasses.npy"))
    extra = [k for k in z if k not in ("v", "f", "l", "person", "protect") and np.asarray(z[k]).shape[:1] == (len(F),)]
    rest = [z[k] for k in extra]
    allinfo = {}
    for who in whos:
        V, F, L, per, prot, gl, rest, info = design(V, F, L, per, prot, gl, rest, who)
        allinfo[who] = info
    print(json.dumps(allinfo, indent=1))
    z.update(v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.uint8), person=per, protect=prot)
    for k_, arr in zip(extra, rest):
        z[k_] = arr
    np.savez(dst, **z)
    np.save(dst.replace(".npz", "_glasses.npy"), gl.astype(bool))
    json.dump(allinfo, open(H / "face/s4b.json", "w"), indent=1)


def design(V, F, L, per, prot, gl, rest, who):
    t0 = time.time()
    PER = 0 if who == "groom" else 1
    o, eu, ev, en, D = ffcam.frame(who)
    keep = (per == PER) & ~gl
    g = hmap.grid(V, F, keep, o, eu, ev, en, ab=AB, half=HALF, ppm=PPM)
    fid = g["fid"]; Wp = g["W"]
    a = np.where(fid >= 0, g["a"], np.nan); b = np.where(fid >= 0, g["b"], np.nan)
    # pixel -> (a, b) affine (near-ortho): fit from the hit points
    jj, ii = np.meshgrid(np.arange(Wp), np.arange(Wp))
    ok = np.isfinite(a)
    Aa = np.c_[jj[ok], ii[ok], np.ones(ok.sum())]
    ca = np.linalg.lstsq(Aa, a[ok], rcond=None)[0]; cb = np.linalg.lstsq(Aa, b[ok], rcond=None)[0]
    A2 = ca[0] * jj + ca[1] * ii + ca[2]; B2 = cb[0] * jj + cb[1] * ii + cb[2]
    lab = np.where(fid >= 0, L[np.clip(fid, 0, None)], -1)
    info = {}

    # ---------------- eyes ----------------
    O = {}
    for side, sg in (("l", -1), ("r", 1)):
        win = (np.sign(A2) == sg) & (np.abs(A2) > 1.2) & (np.abs(A2) < 7.0) & (np.abs(B2 - 0.0) < 1.6)
        Wm = (lab == job.WHITE) & win
        lb, n = ndi.label(Wm)
        if n > 1:
            ar = ndi.sum(Wm, lb, range(1, n + 1)); big = 1 + np.flatnonzero(ar >= 0.05 * ar.max())
            Wm = np.isin(lb, big)
        O[side] = convex_hull_image(Wm)
    am = 0.5 * (A2[O["l"]].mean() + A2[O["r"]].mean())          # mirror line (a)
    # mirror the right SDF about a = am: pixel column j' with A2(j') = 2 am - A2(j)
    Sl, Sr = sdf(O["l"], PPM), sdf(O["r"], PPM)
    jmir = np.clip(np.round((2 * am - A2 - ca[1] * ii - ca[2]) / ca[0]).astype(int), 0, Wp - 1)
    Sr_m = Sr[ii, jmir]
    S = ndi.gaussian_filter(0.5 * (Sl + Sr_m), BLUR_EYE * PPM)        # left-side almond SDF
    almL = S < 0
    S_R = S[ii, jmir]                                                 # mirrored to the right side
    ys, xs = np.nonzero(almL)
    a_in, a_out = A2[almL].max(), A2[almL].min()                      # left eye: inner corner = larger a (to the nose)
    ac = 0.5 * (a_in + a_out)
    yy_, xx_ = np.nonzero(almL)
    jc = int(xx_[np.argmin(np.abs(A2[yy_, xx_] - ac))])
    colm = almL[:, jc]
    bt, bb_ = B2[colm, jc].max(), B2[colm, jc].min()
    oh = float(bt - bb_); ow = float(a_in - a_out)
    bc = 0.5 * (bt + bb_)
    R_iris = (0.58 if oh < 1.8 else 0.8) * oh
    # lash: above the upper arc, LASH_IN..LASH_OUT band, from 0.5 mm off the inner corner to 0.15 mm past the outer corner
    # chord between the corners (b at the corners)
    bin_ = B2[almL][np.argmax(A2[almL])]; bout = B2[almL][np.argmin(A2[almL])]
    chord = bout + (A2 - a_out) / max(a_in - a_out, 1e-6) * (bin_ - bout)
    frac = np.clip((ac - A2) / max(ac - a_out, 1e-6), 0, 1)          # 0 at the iris centre, 1 at the outer corner
    wl = LASH_IN + (LASH_OUT - LASH_IN) * frac
    lashL = (S > 0) & (S <= wl) & (B2 > chord) & (A2 < a_in - 0.5) & (A2 > a_out - 0.15)
    lashL = ndi.binary_opening(lashL, structure=disk(LASH_OPEN * PPM))
    SlashL = ndi.gaussian_filter(sdf(lashL, PPM), BLUR_EYE * PPM)
    SlashR = SlashL[ii, jmir]
    # eye white = almond minus the iris disc, horns opened, small pieces merged
    irisd = np.hypot(A2 - ac, B2 - bc) - R_iris
    w0 = almL & (irisd > 0)
    # only the LOWER horns go (the white sliver between the iris and the lower lid: the r1b autocheck strand at her
    # inner corner, 0.7 mm2): the lower lid closes onto the iris (skin).  The upper horns stay white: v3/v4/v5 turned
    # them black (or opened both) and the iris merged with the lash into a block (face/bride_eyes_v3..v5.png).
    opened = ndi.binary_opening(w0, structure=disk(WOPEN * PPM))
    removed = w0 & ~opened & (B2 <= bc)
    whiteL = w0 & ~removed
    lbw, nw = ndi.label(whiteL)
    w_areas = ndi.sum(whiteL, lbw, range(1, nw + 1)) / PPM ** 2 if nw else np.zeros(0)
    small = whiteL & ~np.isin(lbw, 1 + np.flatnonzero(w_areas >= WMIN))
    whiteL &= ~small
    blackL = almL & ((irisd <= 0) | (small & (irisd < HORN)))
    E = whiteL | blackL                                               # the drawn opening (corner tips -> lid skin)
    SE = ndi.gaussian_filter(sdf(E, PPM), BLUR_EYE * PPM)
    SW = ndi.gaussian_filter(sdf(whiteL, PPM), BLUR_EYE * PPM)
    eyes = {"l": dict(S=SE, Sw=SW, Sl=SlashL, ia=ac, ib=bc),
            "r": dict(S=SE[ii, jmir], Sw=SW[ii, jmir], Sl=SlashR, ia=2 * am - ac, ib=bc)}
    info["eyes"] = {"mirror_a_mm": round(float(am), 3), "open_w_mm": round(ow, 2), "open_h_mm": round(oh, 2),
                    "iris_r_mm": round(R_iris, 3), "iris_centres_ab": [[round(float(ac), 3), round(float(bc), 3)],
                                                                      [round(float(2 * am - ac), 3), round(float(bc), 3)]],
                    "lash_mm": LASH, "r1_open_areas_mm2": [round(O["l"].sum() / PPM ** 2, 2), round(O["r"].sum() / PPM ** 2, 2)],
                    "almond_area_mm2": round(almL.sum() / PPM ** 2, 2),
                    "lash_in_out_mm": [LASH_IN, LASH_OUT], "lash_area_mm2": round(lashL.sum() / PPM ** 2, 2),
                    "white_pieces_mm2_before_merge": [round(float(x), 3) for x in sorted(w_areas)],
                    "white_kept_mm2": round(whiteL.sum() / PPM ** 2, 3),
                    "lower_horns_to_lid_mm2": round(float(removed.sum()) / PPM ** 2, 3),
                    "small_pieces_merged_mm2": round(float(small.sum()) / PPM ** 2, 3)}

    # ---------------- brows (his only) ----------------
    hf = g["h"].copy(); med = np.nanmedian(hf)
    bad = ~np.isfinite(hf) | (hf < med - 4)
    jx = ndi.distance_transform_edt(bad, return_distances=False, return_indices=True); hf = hf[jx[0], jx[1]]
    rel = hf - ndi.gaussian_filter(hf, BROW_MEMB * PPM)
    band = (B2 > 1.0) & (B2 < 4.2) & (np.abs(A2 - am) > 0.8) & (np.abs(A2 - am) < 7.8)
    brow = {}
    for side, sg in ((("l", -1), ("r", 1)) if who == "groom" else ()):
        m = (rel > BROW_T) & band & (np.sign(A2 - am) == sg)
        # per column keep only the topmost run (the pad); the lid fold below is a second run, or the same run at the
        # inner end where the two touch -> runs are cut at BROW_HMAX below their top
        top = np.zeros_like(m)
        for jcol in np.flatnonzero(m.any(0)):
            col = m[:, jcol]; r0 = int(np.argmax(col)); r1 = r0
            while r1 + 1 < len(col) and col[r1 + 1] and (r1 + 1 - r0) < BROW_HMAX * PPM:
                r1 += 1
            top[r0:r1 + 1, jcol] = True
        lb, n = ndi.label(top)
        ar = ndi.sum(top, lb, range(1, n + 1)) / PPM ** 2
        best = 1 + int(np.argmax(ar))
        core = lb == best
        others = m & ~core
        # grow to the foot (relief > 0, within BROW_GROW) but never into the lid fold below (other components)
        grow = (ndi.binary_dilation(core, iterations=int(BROW_GROW * PPM)) & (rel > 0.0) & band
                & ~ndi.binary_dilation(others, iterations=int(0.06 * PPM)))
        lg, ng = ndi.label(grow | core)
        grow = lg == lg[np.nonzero(core)[0][0], np.nonzero(core)[1][0]]
        Sb = ndi.gaussian_filter(sdf(grow | core, PPM), BLUR_BROW * PPM)
        brow[side] = Sb
        info.setdefault("brows", {})[side] = {"area_mm2": round(float((Sb < 0).sum() / PPM ** 2), 2),
                                              "centre_ab": [round(float(A2[Sb < 0].mean()), 2), round(float(B2[Sb < 0].mean()), 2)],
                                              "len_mm": round(float(np.ptp(A2[Sb < 0])), 2)}
    Sbrow = np.minimum(brow["l"], brow["r"]) if brow else np.full_like(A2, 9.0)

    # ---------------- apply: conforming cuts + labels ----------------
    def ab_of(P):
        rel3 = P - o
        return rel3 @ eu, rel3 @ ev, rel3 @ en

    def zone_eye(aa, bb, side):
        e = eyes[side]
        return (np.abs(aa - e["ia"]) < 2.7) & (bb > e["ib"] - 1.5) & (bb < e["ib"] + 1.35)

    def zone_brow(aa, bb):
        return (bb > 0.9) & (bb < 4.3) & (np.abs(aa - am) > 0.6) & (np.abs(aa - am) < 8.0)

    fields = []
    for side in ("l", "r"):
        e = eyes[side]
        fields.append(("eye_" + side, lambda P, e=e: hmap.sample(e["S"], g, P, 9.0)))
        fields.append(("white_" + side, lambda P, e=e: hmap.sample(e["Sw"], g, P, 9.0)))
        fields.append(("lash_" + side, lambda P, e=e: hmap.sample(e["Sl"], g, P, 9.0)))
    if brow:
        fields.append(("brow", lambda P: hmap.sample(Sbrow, g, P, 9.0)))
    arrs = [L, per, prot, gl] + list(rest)
    ncut = {}
    for nm, fn in fields:
        aV, bV, _ = ab_of(V)
        side = nm[-1]
        if nm == "brow":
            vz = zone_brow(aV, bV)
        else:
            vz = zone_eye(aV, bV, side)
        vper = np.zeros(len(V), bool); vper[F[(arrs[1] == PER) & ~arrs[3]].ravel()] = True
        vgl = np.zeros(len(V), bool); vgl[F[arrs[3]].ravel()] = True
        vm = np.flatnonzero(vz & vper & ~vgl)
        s = np.full(len(V), np.nan); s[vm] = fn(V[vm])
        nf0 = len(F)
        V, F, arrs, nc = cut_split(V, F, s, arrs, tmin=0.06)
        ncut[nm] = int(nc)
    L, per, prot, gl = arrs[0], arrs[1], arrs[2], arrs[3]
    rest = arrs[4:]
    c = V[F].mean(1)
    T = V[F]; nrm = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); area = 0.5 * np.linalg.norm(nrm, axis=1)
    nrm /= np.maximum(2 * area[:, None], 1e-12)
    ac_, bc_, hc_ = ab_of(c)
    # front-most test against the height map (faces hidden under an overhang keep their label)
    hmapv = hmap.sample(np.where(np.isfinite(g["h"]), g["h"], -99), g, c, -99)
    mine = (per == PER) & ~gl & (hc_ > hmapv - DEPTH_E)
    mine_b = (per == PER) & ~gl & (hc_ > hmapv - DEPTH_B)
    old = L.copy()
    # brows
    zb = mine_b & zone_brow(ac_, bc_) & np.isin(L, [job.SKIN, job.BLACK, job.WHITE]) & bool(brow)
    sb = hmap.sample(Sbrow, g, c, 9.0)
    newb = zb & (sb < 0)
    L[newb] = job.BLACK
    L[zb & (sb >= 0) & (L == job.BLACK) & (bc_ < 3.9)] = job.SKIN       # ragged texture brow blobs -> skin
    prot[newb] = True
    # eyes
    for side in ("l", "r"):
        e = eyes[side]
        ze = mine & zone_eye(ac_, bc_, side) & np.isin(old, [job.SKIN, job.BLACK, job.WHITE]) & ~newb
        se = hmap.sample(e["S"], g, c, 9.0); sl = hmap.sample(e["Sl"], g, c, 9.0)
        sw = hmap.sample(e["Sw"], g, c, 9.0)
        lab_e = np.full(len(F), job.SKIN)
        lab_e[se < 0] = job.BLACK
        lab_e[(se < 0) & (sw < 0)] = job.WHITE
        lab_e[(se >= 0) & (sl < 0)] = job.BLACK
        # keep black that is NOT part of the eye (brow pads above, already handled) out of the reset
        L[ze] = lab_e[ze]
        prot[ze & (lab_e != job.SKIN)] = True
    # white pieces under 0.5 mm2 in the eye windows -> merged into lid / lash (item 5): report them
    chg = old != L
    info["changed_mm2"] = {f"{job.NAMES[x]}->{job.NAMES[y]}": round(float(area[chg & (old == x) & (L == y)].sum()), 2)
                           for x in range(6) for y in range(6) if x != y and (chg & (old == x) & (L == y)).any()}
    info["cuts"] = ncut; info["faces"] = int(len(F)); info["seconds"] = round(time.time() - t0, 1)
    return V, F, L, per, prot, gl, rest, info


if __name__ == "__main__":
    a = sys.argv[1:]
    whos = ("groom", "bride")
    if "--who" in a:
        i = a.index("--who"); whos = tuple(a[i + 1].split(",")); del a[i:i + 2]
    main(a[0], a[1], whos)
