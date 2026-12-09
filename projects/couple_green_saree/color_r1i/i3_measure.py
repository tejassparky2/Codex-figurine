"""r1i brow measurements (front view along each brow's own normal, 50 px/mm, h1_brows.shape_stats as r1h):
length, width profile along the length (inner -> tail, 0.25 mm bins), min / mean / max width (end bins excluded),
max inscribed width, area; frame hidden (the painted brow) and frame drawn (what shows from the front);
groom: image gap brow -> frame.  Variants: in (r1e / r1g), i1 (seed), i2a (after wrap), i2 (A: wrap + smooth),
i2s (B: smooth only).  usage: i3_measure.py  -> check/brow_widths.json"""
import sys, json
import numpy as np
from scipy import ndimage as ndi
import r1i_lib as RL
from r1i_lib import hc, r6
import h1_brows as h1
from h_common import hmap

PPM = 50
ART = {"groom": dict(length=[4.7, 6.0], width=[0.65, 0.86], note="visible width; the rest behind the frame"),
       "bride": dict(length=[5.0, 5.5], width=[0.36, 0.48], note="thin arch")}
seed = json.load(open(RL.WORK / "seed.json"))


def stats_of(B, pr, who):
    st = h1.shape_stats(B, pr, who)
    if not st:
        return {}
    wp = np.array(st["width_profile_inner_to_tail_mm"]); core = wp[1:-1] if len(wp) > 4 else wp
    core = core[core > 0]
    st.update(width_min=round(float(core.min()), 3), width_mean_profile=round(float(core.mean()), 3),
              width_max=round(float(core.max()), 3))
    # coarse 10-segment profile for the report
    n = len(wp); seg = [round(float(wp[int(k * n / 10):max(int((k + 1) * n / 10), int(k * n / 10) + 1)].mean()), 2) for k in range(10)]
    st["width_10seg_inner_to_tail"] = seg
    return st


def measure(who, path, frame, side_targets):
    z = hc.load(who, path)
    V, F, L = z["V"], z["f"].astype(np.int64), z["l"].astype(np.int64)
    cen = V[F].mean(1); N, ar = r6.normals(V, F)
    ei, ej = RL.face_adj(F); Lc = np.where(frame, 9, L); _, cc0 = RL.label_cc(Lc, ei, ej)
    out = {}
    for side, tgt in side_targets.items():
        cid = RL.brow_component_ids(cen, Lc, cc0, [np.array(tgt)])[0]
        bm = cc0 == cid
        n = (N[bm] * ar[bm, None]).sum(0); n /= np.linalg.norm(n)
        c = (cen[bm] * ar[bm, None]).sum(0) / ar[bm].sum()
        sel = r6.ball(V, F, c, 9.0, cen)
        res = dict(area_3d_mm2=round(float(ar[bm].sum()), 3), faces=int(bm.sum()))
        for tag, s in (("frame_hidden", sel & ~frame), ("frame_drawn", sel)):
            if tag == "frame_drawn" and not frame.any():
                continue
            pr = hmap.Proj(V, F, c, n, [0, 0, 1], 4.5, PPM, s)
            ok = pr.ids >= 0; B = ok & bm[np.maximum(pr.ids, 0)]
            res[tag] = stats_of(B, pr, who)
            if tag == "frame_drawn":
                Fm = ok & frame[np.maximum(pr.ids, 0)]
                dF = ndi.distance_transform_edt(~Fm) / PPM
                edge = B & ~ndi.binary_erosion(B)
                res["gap_to_frame_image_mm"] = dict(min=round(float(dF[edge].min()), 3), p10=round(float(np.percentile(dF[edge], 10)), 3),
                                                    median=round(float(np.median(dF[edge])), 3),
                                                    touching_len_mm=round(float((edge & (dF < 0.05)).sum()) / PPM, 2))
        out[side] = res
    return out


if __name__ == "__main__":
    res = {"art": ART}
    for who in ("groom", "bride"):
        tg = seed[f"{who}_targets"]
        fr_in = np.load(RL.WORK / f"{who}_i1_frame.npy")
        for var, path, fr in (("in", hc.IN[who], fr_in), ("i1_seed", RL.WORK / f"{who}_i1.npz", fr_in),
                              ("i2a_wrap", RL.WORK / f"{who}_i2a.npz", fr_in),
                              ("i2_A_wrap_smooth", RL.WORK / f"{who}_i2.npz", np.load(RL.WORK / f"{who}_i2_frame.npy")),
                              ("i2s_B_smooth_only", RL.WORK / f"{who}_i2s.npz", np.load(RL.WORK / f"{who}_i2s_frame.npy")),
                              ("i5_C_final", RL.WORK / f"{who}_i5.npz", np.load(RL.WORK / f"{who}_i5_frame.npy")),
                              ("FINAL", RL.WORK / (f"{who}_i6.npz" if who == "groom" else f"{who}_i5.npz"),
                               np.load(RL.WORK / (f"{who}_i6_frame.npy" if who == "groom" else f"{who}_i5_frame.npy")))):
            if len(sys.argv) > 1 and var not in sys.argv[1:]:
                continue
            r = measure(who, path, fr, tg)
            res.setdefault(who, {})[var] = r
            for side, d in r.items():
                fh = d.get("frame_hidden", {}); fd = d.get("frame_drawn", {})
                print(f"{who:5s} {side} {var:18s} len {fh.get('length_mm')} w min/mean/max {fh.get('width_min')}/{fh.get('mean_width_mm')}/{fh.get('width_max')}"
                      f" inscr {fh.get('max_inscribed_width_mm')} area3d {d['area_3d_mm2']} seg {fh.get('width_10seg_inner_to_tail')}"
                      + (f" | VISIBLE len {fd.get('length_mm')} w {fd.get('width_min')}/{fd.get('mean_width_mm')}/{fd.get('width_max')} gap {d.get('gap_to_frame_image_mm')}" if fd else ""))
    outp = RL.I / "check" / "brow_widths.json"
    if len(sys.argv) > 1 and outp.exists():
        old = json.load(open(outp))
        for who in ("groom", "bride"):
            old.setdefault(who, {}).update(res.get(who, {}))
        res = old
    json.dump(res, open(outp, "w"), indent=1)
