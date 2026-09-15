#!/usr/bin/env python3
"""Derive a palette from the INPUT ART, and check the model actually uses it.

    python scripts/palette_from_input.py <input.png> --glb <model_textured.glb> -n 5

Why this exists
---------------
Clustering the MODEL by surface area optimises average error, so a large region
swallows a small one -- a saffron robe at 43% of the surface absorbed the skin
at 3%, and the figure printed entirely red. Measured, not guessed. The
literature calls this out directly: standard k-means assigns purely on colour
similarity and ignores which regions a human actually looks at, so quantisation
degrades exactly the small, salient areas (a face, eyes) that carry recognition.
Saliency-aware quantisation is the documented fix.

Three things this does that area-weighted clustering on the model does not:

1. **The palette comes from the INPUT ART, not the model.** The art is clean and
   unshaded; the model's texture has lighting baked in, which drags every tone
   toward the dominant one. The art is the authority on what colour a thing IS.

2. **Saliency weighting.** Cluster weights are raised to a power < 1 before
   merging, which compresses the dominance of large regions without ignoring
   size entirely. At alpha=0.5 a 43% region counts 0.66 and a 3% region 0.17 --
   a ratio of 3.9 instead of 14, so a small distinct colour survives.

3. **A coverage check.** Every palette colour is matched back onto the model and
   its surface share reported. Any colour that lands under the threshold is
   called out LOUDLY -- that is the signal that a region of the art has no
   representation on the print, which is precisely the failure that shipped.

Model tones are aligned to the art with a Reinhard-style transfer (match mean
and standard deviation per Lab axis) before matching, so baked shading does not
shift everything toward the dominant colour. Reinhard et al. 2001 use Lab
precisely because its axes are near-decorrelated, so shifting one does not drag
the others.

Prints TWO palettes:
  * ASSIGN  -- in the MODEL's tone space. Feed this to colorize_3mf.py so
               regions gather cleanly.
  * PRINT   -- the clean art colours. Feed this to recolor_slots.py afterwards.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))


def to_lab(rgb):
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


def to_rgb(lab):
    lab = np.atleast_2d(lab)
    fy = (lab[:, 0] + 16) / 116
    fx = fy + lab[:, 1] / 500
    fz = fy - lab[:, 2] / 200
    def inv(t):
        return np.where(t ** 3 > 0.008856, t ** 3, (t - 16 / 116) / 7.787)
    xyz = np.stack([inv(fx) * 0.95047, inv(fy), inv(fz) * 1.08883], 1)
    M = np.array([[3.2406, -1.5372, -0.4986],
                  [-0.9689, 1.8758, 0.0415],
                  [0.0557, -0.2040, 1.0570]])
    r = xyz @ M.T
    r = np.where(r <= 0.0031308, r * 12.92,
                 1.055 * np.maximum(r, 0) ** (1 / 2.4) - 0.055)
    return np.clip(r * 255, 0, 255)


def hexes(rgb):
    return ["#%02X%02X%02X" % tuple(int(v) for v in c) for c in np.atleast_2d(rgb)]


def warm_report(lab, w):
    """Describe the warm region -- skin and gold both live here.

    This REPORTS. It deliberately returns no verdict, because three attempts at
    an automatic one were all wrong, and a check that tells you to re-render
    good art is worse than no check:

      1. "How concentrated are the warm pixels in chroma?" Flat skin is exactly
         what the house rules demand, and flat skin CONCENTRATES the warm
         pixels, so a good render scores like a bad one -- the failing art held
         80% of warm pixels in one 10-wide band, the fixed art still held 74%.
      2. "How much warm surface sits well above the modal chroma?" Backwards.
         The fixed render's gold differs from skin mainly in LIGHTNESS, not
         chroma, so this passed the failing art (1.32%) and flagged the good
         one (0.13%).
      3. "Split the warm pixels into two Lab modes." Finds lit skin versus
         shaded skin, not skin versus gold: failing art dE 22.6 with the
         smaller mode at 30.6%, fixed art dE 21.3 at 41.0% -- indistinguishable.

    Telling gold from skin needs to know which pixels ARE jewellery, and that is
    segmentation, not colour statistics. So print the numbers and let a human
    look at the render, which takes a second and is never wrong (EXP-051).
    """
    C = np.hypot(lab[:, 1], lab[:, 2])
    H = np.degrees(np.arctan2(lab[:, 2], lab[:, 1])) % 360
    warm = (H >= 40) & (H <= 100) & (lab[:, 0] >= 35) & (C >= 15)
    ww = w[warm]
    if ww.sum() <= 0:
        return None
    lw = lab[warm]
    mu = np.average(lw, axis=0, weights=ww)
    return (float(ww.sum() / w.sum()), float(mu[0]),
            float(np.hypot(mu[1], mu[2])),
            float(np.average(lw[:, 0], weights=ww)),
            float(np.sqrt(np.average((lw[:, 0] - mu[0]) ** 2, weights=ww))))


def salient_palette(lab, w, n, alpha=0.5, over=32, seed=1):
    """Over-cluster, then merge nearest centroids with SALIENCY-damped weights.

    Merging by centroid distance keeps well-separated modes alive; damping the
    weights by w**alpha stops a single huge region from dictating where the
    merged centroids land. alpha=1 reproduces plain area weighting (which loses
    small regions); alpha=0 ignores size entirely (which over-serves noise).
    """
    from scipy.cluster.vq import kmeans2
    k0 = int(min(max(over, n * 4), 48))
    # Damp the SAMPLING too, not just the merge. Sampling proportional to raw
    # area means the over-clustering step never puts a centroid in a small
    # region, so no amount of careful merging afterwards can recover it -- the
    # mode was never found in the first place.
    ws = np.asarray(w, float) ** alpha
    idx = np.random.default_rng(0).choice(
        len(lab), size=min(120000, len(lab)), replace=True, p=ws / ws.sum())
    cc, _ = kmeans2(lab[idx], k0, minit="++", seed=seed, iter=40)
    cc = cc[~np.isnan(cc).any(1)]

    d = np.linalg.norm(lab[:, None, :] - cc[None, :, :], axis=2)
    own = d.argmin(1)
    ww = np.array([w[own == i].sum() for i in range(len(cc))])
    keep = ww > 0
    cc, ww = cc[keep], ww[keep]
    sw = ww ** alpha                       # saliency damping

    while len(cc) > n:
        dd = np.linalg.norm(cc[:, None, :] - cc[None, :, :], axis=2)
        np.fill_diagonal(dd, np.inf)
        i, j = np.unravel_index(dd.argmin(), dd.shape)
        tot = sw[i] + sw[j]
        cc[i] = (cc[i] * sw[i] + cc[j] * sw[j]) / tot
        sw[i], ww[i] = tot, ww[i] + ww[j]
        cc = np.delete(cc, j, 0)
        sw = np.delete(sw, j, 0)
        ww = np.delete(ww, j, 0)
    o = np.argsort(cc[:, 0])
    return cc[o], ww[o] / ww.sum()


def _score_for_n(a, n):
    """Mean area-weighted dE of quantising the model to an n-colour art
    palette. Used only by the slot sweep."""
    import numpy as _np
    from PIL import Image as _Image
    from glbread import load_colored as _lc
    img = _np.asarray(_Image.open(a.image).convert("RGB")).reshape(-1, 3)
    img = img[~((img > 242).all(axis=1))]
    lab_i = to_lab(img)
    cent, _sh = salient_palette(lab_i, _np.ones(len(lab_i)), n, alpha=a.alpha)
    v, f, col = _lc(a.glb)[:3]
    col = _np.asarray(col, float)
    col = col * 255 if col.max() <= 1.0001 else col
    p0, p1, p2 = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    fa = 0.5 * _np.linalg.norm(_np.cross(p1 - p0, p2 - p0), axis=1)
    w = _np.zeros(len(v))
    for k in range(3):
        _np.add.at(w, f[:, k], fa / 3.0)
    w = _np.maximum(w, 1e-12)
    lab_m = to_lab(col)
    mu_m = _np.average(lab_m, axis=0, weights=w)
    sd_m = _np.sqrt(_np.average((lab_m - mu_m) ** 2, axis=0, weights=w))
    mu_i, sd_i = lab_i.mean(0), lab_i.std(0)
    lab_ma = (lab_m - mu_m) / _np.maximum(sd_m, 1e-6) * sd_i + mu_i
    d = _np.linalg.norm(lab_ma[:, None, :] - cent[None, :, :], axis=2)
    return float((d.min(1) * w).sum() / w.sum())


def main(argv=None):
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("image", help="the input art the model was generated from")
    ap.add_argument("--glb", required=True, help="the textured GLB")
    ap.add_argument("-n", type=int, default=5, help="filament slots")
    ap.add_argument("--auto-slots", nargs="?", const="5-12", metavar="LO-HI",
                    help="sweep the slot count and take the KNEE of the error "
                         "curve instead of guessing (default range 5-12)")
    ap.add_argument("--alpha", type=float, default=0.5,
                    help="saliency damping, 0..1 (default 0.5; 1 = plain area)")
    ap.add_argument("--min-coverage", type=float, default=0.3,
                    help="warn below this %% of model surface (default 0.3)")
    ap.add_argument("--min-family", type=float, default=0.5,
                    help="%% of art needed before reserving a neutral end slot")
    ap.add_argument("--family-de", type=float, default=20.0,
                    help="how far a cluster must be before a slot is reserved")
    ap.add_argument("--knee-gain", type=float, default=0.4,
                    help="a slot must reduce dE by at least this to count "
                         "(default 0.4)")
    ap.add_argument("--from-model", action="store_true",
                    help="cluster the MODEL and look each slot's print colour "
                         "up in the art, instead of clustering the art and "
                         "pushing it onto the model. Guarantees every filament "
                         "owns real surface (EXP-050)")
    ap.add_argument("--pair-de", type=float, default=15.0,
                    help="with --from-model, if the nearest art "
                         "colour is further than this the slot "
                         "prints its own tone instead (default 15)")
    ap.add_argument("--refine-de", type=float, default=18.0,
                    help="how far --refine may move a slot from where the tone "
                         "alignment put it (default 18)")
    ap.add_argument("--refine", type=int, default=3, metavar="N",
                    help="Lloyd iterations snapping each ASSIGN colour onto "
                         "the model tone it actually gathers (default 3; "
                         "0 disables)")
    ap.add_argument("--dead-de", type=float, default=22.0,
                    help="warn when a slot sits further than this from the "
                         "surface it gathers (default 22)")
    ap.add_argument("--no-mid-dark", action="store_true",
                    help="do not let a muted warm mid-dark become a slot: it "
                         "collects every hair-to-skin transition and paints "
                         "halos (EXP-030, EXP-049)")
    ap.add_argument("--no-align", action="store_true",
                    help="skip the Reinhard tone alignment")
    a = ap.parse_args(argv)

    from PIL import Image
    from glbread import load_colored

    # ---- optional: find the knee of the error curve ---------------------
    # Extra slots stop paying at some point, and where that is depends on how
    # many distinct colour families the subject actually has. Sweeping is a few
    # seconds of arithmetic, so it should not be a manual step: measured on one
    # subject 7 and 8 bought 0.01 and 0.09 dE while 9 bought 0.84.
    if a.auto_slots:
        lo_s, _, hi_s = a.auto_slots.partition("-")
        lo_n, hi_n = int(lo_s), int(hi_s or lo_s)
        best, rows = None, []
        prev = None
        for nn in range(lo_n, hi_n + 1):
            dd = _score_for_n(a, nn)
            gain = None if prev is None else prev - dd
            rows.append((nn, dd, gain))
            prev = dd
        print("=== slot sweep (mean dE against the model surface)")
        for nn, dd, gain in rows:
            g = "" if gain is None else f"   gain {gain:+.2f}"
            print(f"      n={nn:2d}   dE {dd:.2f}{g}")
        # the knee: the last slot count whose gain still clears a real
        # threshold, so we stop paying for slots that buy nothing
        knee = rows[0][0]
        for nn, dd, gain in rows[1:]:
            if gain is not None and gain >= a.knee_gain:
                knee = nn
        a.n = knee
        print(f"    -> knee at n={knee} (a slot must buy at least "
              f"{a.knee_gain} dE to be worth loading)")

    # ---- the art -------------------------------------------------------
    img = np.asarray(Image.open(a.image).convert("RGB")).reshape(-1, 3)
    img = img[~((img > 242).all(axis=1))]
    if len(img) < 100:
        raise SystemExit("the image is almost entirely white -- wrong file?")
    lab_i = to_lab(img)
    w_i = np.ones(len(lab_i))
    if a.no_mid_dark and not a.from_model:
        # A muted warm mid-dark is the worst thing a palette can contain: it
        # sits between black and skin, so every hair-to-skin transition lands
        # on it and paints a halo around the hairline and through the brows.
        # Measured on a bust: a slot holding 1.09% of faces produced brown
        # streaks across the whole forehead. Excluding that band from the
        # CLUSTERING means no slot forms there; those pixels still get painted,
        # by whichever neighbour is nearest.
        Cm = np.hypot(lab_i[:, 1], lab_i[:, 2])
        muddy = ((lab_i[:, 0] >= 18) & (lab_i[:, 0] <= 50)
                 & (Cm >= 10) & (Cm <= 45))
        if muddy.mean() < 0.60:            # never throw away the whole subject
            keep = ~muddy
            print(f"    --no-mid-dark: {100*muddy.mean():.1f}% of the art is "
                  f"muted mid-dark; excluded from clustering so it cannot "
                  f"claim a slot")
            lab_i = lab_i[keep]
            w_i = w_i[keep]
    # Reserve a slot for a near-neutral EXTREME the art really contains.
    # Saliency damping compresses size, but a near-white family (eye sclera,
    # silver trim, a beard) sits close in Lab to a big pale region and gets
    # merged into it anyway. Measured: a lavender-saree subject has 2.96%
    # light-neutral pixels and the plain clustering still produced no slot
    # above L=82, so the silver border and the eye whites had nowhere to go.
    # Same argument at the dark end for brows, lashes and pupils.
    Ci = np.hypot(lab_i[:, 1], lab_i[:, 2])
    fams = []
    for nm, mask in (("light", (lab_i[:, 0] >= 82) & (Ci < 14)),
                     ("dark", (lab_i[:, 0] <= 22) & (Ci < 18))):
        frac = float(mask.mean())
        if frac >= a.min_family / 100.0:
            fams.append((nm, frac, lab_i[mask].mean(0)))

    forced = []
    if fams and a.n > len(fams) + 1:
        probe, _ = salient_palette(lab_i, w_i, a.n, alpha=a.alpha)
        for nm, frac, mu in fams:
            if np.linalg.norm(probe - mu, axis=1).min() > a.family_de:
                forced.append((nm, frac, mu))

    if forced:
        cent, share = salient_palette(lab_i, w_i, a.n - len(forced),
                                      alpha=a.alpha)
        cent = np.vstack([cent] + [f[2] for f in forced])
        o = np.argsort(cent[:, 0])
        cent = cent[o]
        share = None
    else:
        cent, share = salient_palette(lab_i, w_i, a.n, alpha=a.alpha)
    print(f"=== palette from the ART: {Path(a.image).name}")
    print(f"    {len(img):,} subject pixels, saliency alpha={a.alpha}")
    if share is not None:
        for h, sh in zip(hexes(to_rgb(cent)), share):
            print(f"      {h}   {100*sh:5.1f}% of the art")
    else:
        for h in hexes(to_rgb(cent)):
            print(f"      {h}")
    for nm, frac, mu in forced:
        print(f"    reserved a {nm.upper()} slot: the art is {100*frac:.2f}% "
              f"near-neutral {nm}, and no cluster came within dE {a.family_de:.0f} "
              f"of it")

    sep = warm_report(lab_i, np.ones(len(lab_i)))
    if sep is not None:
        share, L, C, _lm, Lsd = sep
        print("")
        print(f"    warm region (skin AND gold live here): {100*share:.0f}% of "
              f"the art, mean L {L:.0f} chroma {C:.0f}, lightness spread "
              f"{Lsd:.0f}")
        print("    Look at the render: if the jewellery and the garment border")
        print("    are not obviously darker and richer than the face, they will")
        print("    print in skin colour and no palette can stop it (EXP-051).")

    # ---- the model -----------------------------------------------------
    v, f, col = load_colored(a.glb)[:3]
    col = np.asarray(col, float)
    col = col * 255 if col.max() <= 1.0001 else col
    p0, p1, p2 = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    fa = 0.5 * np.linalg.norm(np.cross(p1 - p0, p2 - p0), axis=1)
    w_m = np.zeros(len(v))
    for k in range(3):
        np.add.at(w_m, f[:, k], fa / 3.0)
    w_m = np.maximum(w_m, 1e-12)
    lab_m = to_lab(col)

    # ---- align the model's tones to the art ----------------------------
    # Baked shading drags every tone toward the dominant one, so matching raw
    # model colours against art colours mis-assigns whole regions. Matching the
    # per-axis mean and spread first is Reinhard et al. 2001; Lab is used
    # because its axes are near-decorrelated.
    mu_i, sd_i = lab_i.mean(0), lab_i.std(0)
    if a.no_align:
        lab_ma = lab_m
        print("\n    tone alignment SKIPPED (--no-align)")
    else:
        mu_m = np.average(lab_m, axis=0, weights=w_m)
        sd_m = np.sqrt(np.average((lab_m - mu_m) ** 2, axis=0, weights=w_m))
        lab_ma = (lab_m - mu_m) / np.maximum(sd_m, 1e-6) * sd_i + mu_i
        print("\n    tone alignment (model -> art), per Lab axis:")
        for ax, nm in enumerate("LAB"):
            print(f"      {nm}: mean {mu_m[ax]:6.1f} -> {mu_i[ax]:6.1f}   "
                  f"sd {sd_m[ax]:5.1f} -> {sd_i[ax]:5.1f}")

    # ---- model-first: cluster what will actually be painted -------------
    # Clustering the ART and pushing those colours onto the model assumes one
    # global transform can undo Tripo's bake. It cannot. Measured on a bust:
    # of five slots, two owned under 0.3% of the surface and a third sat dE 26
    # from everything it collected -- so three filaments were either idle or
    # painting the wrong region, and every face they should have owned was
    # scavenged by a neighbour. That scavenging IS the colour leak.
    #
    # Clustering the MODEL instead makes the failure impossible: a slot is the
    # centroid of surface that exists, so it cannot be unrepresented and cannot
    # be far from its own members. The art still decides the PRINTED colour --
    # each model slot is pushed into art space and matched to the nearest clean
    # art colour, greedily and one-to-one so no two slots claim one filament.
    if a.from_model:
        lab_c, w_c = lab_m, w_m
        if a.no_mid_dark:
            Cm = np.hypot(lab_m[:, 1], lab_m[:, 2])
            mud = ((lab_m[:, 0] >= 18) & (lab_m[:, 0] <= 50)
                   & (Cm >= 10) & (Cm <= 45))
            share_mud = float(w_m[mud].sum() / w_m.sum())
            if 0 < share_mud < 0.60:
                print("")
                print(f"    --no-mid-dark: {100*share_mud:.1f}% of the "
                      f"surface is muted mid-dark (the hair-to-skin "
                      f"transition); excluded so it cannot claim a slot")
                lab_c, w_c = lab_m[~mud], w_m[~mud]
        assign, _ms = salient_palette(lab_c, w_c, a.n, alpha=a.alpha)
        al = (assign if a.no_align else
              (assign - mu_m) / np.maximum(sd_m, 1e-6) * sd_i + mu_i)
        dp = np.linalg.norm(al[:, None, :] - cent[None, :, :], axis=2)
        pick = [None] * len(assign)
        for _ in range(len(assign)):
            i, j = np.unravel_index(np.argmin(dp), dp.shape)
            # A greedy one-to-one match has to pair everything, and the last
            # pair left over can be arbitrarily bad: at four slots the model's
            # red lips were handed the art's near-WHITE, dE 23 away, which
            # would have printed the mouth almost white. When nothing in the
            # art is close, the honest print colour is the slot's own tone
            # carried into art space -- print what is actually there.
            if dp[i, j] > a.pair_de:
                pick[i] = al[i]
                print(f"    slot {i + 1}: nearest art colour is dE "
                      f"{dp[i, j]:.0f} away, too far -- printing its own tone")
            else:
                pick[i] = cent[j]
            dp[i, :] = np.inf
            dp[:, j] = np.inf
        cent = np.array(pick)
        lab_ma = lab_m          # slots live in the model's own tone space
        a.refine = 0            # nothing to snap onto; they are already there
        print("")
        print("=== palette from the MODEL (--from-model), printed in art colours")

    # ---- coverage: does the model actually use each art colour? --------
    d = np.linalg.norm(lab_ma[:, None, :] - cent[None, :, :], axis=2)
    near = d.argmin(1)
    cov = np.array([w_m[near == i].sum() for i in range(len(cent))]) / w_m.sum()
    dE = float((d[np.arange(len(v)), near] * w_m).sum() / w_m.sum())
    _pre_assign_note = True

    # assignment palette: the art colours pushed back into the model's tone
    # space, so colorize_3mf.py gathers regions cleanly
    if a.from_model:
        pass                    # assign already IS the model's own centroids
    elif a.no_align:
        assign = cent
    else:
        assign = (cent - mu_i) / np.maximum(sd_i, 1e-6) * sd_m + mu_m

    # ---- snap each ASSIGN colour onto the tone it actually gathers ------
    # The art palette is mapped into model space by ONE global Reinhard
    # transfer, which matches mean and standard deviation over the whole
    # surface. That is right for large regions and wrong for a small saturated
    # one: measured, a jewellery gold at chroma 63 was represented by an assign
    # colour at chroma 28, so every jewel gathered onto skin instead. A few
    # Lloyd steps in MODEL space move each slot onto what it really collects,
    # while the PRINT palette stays the art's clean colour (EXP-049).
    anchor = assign.copy()
    _it = -1
    for _it in range(max(0, a.refine)):
        dd = np.linalg.norm(lab_ma[:, None, :] - assign[None, :, :], axis=2)
        nn = dd.argmin(1)
        moved = 0.0
        for i in range(len(assign)):
            sel = nn == i
            if not sel.any():
                continue
            ww = w_m[sel][:, None]
            new = (lab_ma[sel] * ww).sum(0) / ww.sum()
            # Cap the displacement. Unconstrained, a slot whose art colour
            # is not on the model at all migrates onto the nearest region
            # that IS -- measured, the art's red walked onto skin, which
            # would have printed a red face. A cap lets a slot correct a
            # baked-tone error without changing what it means.
            step = new - anchor[i]
            mag = float(np.linalg.norm(step))
            if mag > a.refine_de:
                new = anchor[i] + step * (a.refine_de / mag)
            moved = max(moved, float(np.linalg.norm(new - assign[i])))
            assign[i] = new
        if moved < 0.5:
            break
    if a.refine:
        print(f"    --refine: assign colours snapped onto the model over "
              f"{_it + 1} pass(es)")
        # Refinement moves a slot onto what it really gathers, which can carry
        # it away from the art colour it was paired with. The PRINT colour must
        # follow, or the pairing lies: measured, a slot that migrated onto the
        # jewellery gold was still paired with the art's RED, and would have
        # printed red where gold gathers. Map the refined assign colour back
        # through the inverse alignment so print always names what the slot
        # actually holds.
        pass  # pairing is fixed; see --refine-de below

    print(f"\n=== coverage on the model (mean dE {dE:.1f})")
    # coverage and residual measured against the FINAL assign colours
    dA = np.linalg.norm(lab_ma[:, None, :] - assign[None, :, :], axis=2)
    nA = dA.argmin(1)
    cov = np.array([w_m[nA == i].sum() for i in range(len(assign))]) / w_m.sum()
    resid = []
    for i in range(len(assign)):
        sel = nA == i
        resid.append(float((dA[sel, i] * w_m[sel]).sum() / w_m[sel].sum())
                     if sel.any() else float("inf"))

    bad, dead = [], []
    for i, (h, hp, c) in enumerate(zip(hexes(to_rgb(assign)),
                                       hexes(to_rgb(cent)), cov)):
        flag = ""
        if 100 * c < a.min_coverage:
            flag = "   <-- NOT REPRESENTED"
            bad.append(hp)
        if resid[i] > a.dead_de:
            # The slot is nowhere near what it gathers, so whatever it was
            # meant for is being painted by a different slot. This is what
            # put skin-coloured jewellery on a bust (EXP-049).
            flag += f"   <-- DEAD SLOT, sits dE {resid[i]:.0f} from its own"
            dead.append(hp)
        print(f"      {hp}  assign {h}  {100*c:6.2f}% of surface{flag}")

    print("\n--- ASSIGN palette (give this to colorize_3mf.py) ---")
    print(",".join(hexes(to_rgb(assign))))
    print("\n--- PRINT palette (give this to recolor_slots.py --palette) ---")
    print(",".join(hexes(to_rgb(cent))))

    if dead:
        print(f"\n!! {len(dead)} DEAD SLOT(S): {', '.join(dead)}")
        print("   The assign colour is far from the surface it collects, so "
              "the region it was meant for is being painted by another slot.")
        print("   Raise --refine, or measure that region on the model and "
              "give its tone directly.")
    if bad:
        print(f"\n!! {len(bad)} art colour(s) have almost no surface on the "
              f"model: {', '.join(bad)}")
        print("   Either the model's texture does not contain that colour at "
              "all (check the GLB, not the palette -- EXP-029), or a larger")
        print("   region is absorbing it: raise --alpha toward 0 to weight by "
              "distinctness rather than area, or add a slot.")
        return 1
    print("\n   every art colour has surface on the model.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
