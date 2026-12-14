"""color_v8 regression freeze check (coordinator 2026-12-14, ChatGPT/Gemini brainstorm): after every stage, the labels
may change ONLY inside that stage's edit corridor.  Faces of the stage output are matched to the stage input by the
nearest face centroid (cKDTree; cut faces map to the face they were cut from, < 0.05 mm); a face whose label differs
from its source is a change; the change area outside the corridor must be 0.  Frozen regions (face_trace protect:
eyes, lash band, brows, lips; the nath) are reported on their own.
usage: fz_corridor.py   -> work/fz.json + table on stdout
       FZ_SET=s2 fz_corridor.py   (stage-2 chain: adopt -> brows -> bindi -> islands -> borders -> slivers -> x1) -> work/fz_s2.json"""
import sys, json
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import numpy as np, v8
from scipy.spatial import cKDTree

W = H / "work"
hd = {w: v8.frame(w) for w in ("groom", "bride")}
um = json.load(open(W / "n1.json"))["umid"]


def load(p):
    z = np.load(W / p); V = z["v"].astype(float); F = z["f"].astype(np.int64)
    c = V[F].mean(1); a = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
    return dict(c=c, a=a, l=z["l"].astype(int), per=z["person"].astype(int) if "person" in z.files else None,
                prot=z["protect"].astype(bool) if "protect" in z.files else None)


def hf(c, who):
    o, R, U, N, D = hd[who]; r = c - o
    return r @ R, r @ U, r @ N, D


def box(c, per, who, u0, u1, v0, v1, n0=-99, n1=99, mirror=False):
    u, v, n, D = hf(c, who); pid = 0 if who == "groom" else 1
    uu = np.abs(u) if mirror else u
    return (per == pid) & (uu > u0) & (uu < u1) & (v > v0) & (v < v1) & (n > n0) & (n < n1)


def corr_design(A):     # s3: bindi + sindoor on her forehead midline
    return box(A["c"], A["per"], "bride", -2.5, 3.0, 0.8, 13.0)


def corr_glasses(A):    # s4: his frame + the eye openings behind it
    return box(A["c"], A["per"], "groom", 0, 14, -6, 6, mirror=True)


def corr_clean(A):      # colour_cleanup: anywhere NOT protected
    return ~A["prot"]


def corr_ear(A):        # e1: her earring boxes (both ears)
    return box(A["c"], A["per"], "bride", 5.0, 11.5, -15, -2, -15.5, -5.0, mirror=True)


def corr_pearl(A):      # n4: the pearl
    nj = json.load(open(W / "nath.json")); pu, pv = nj["pearl"]
    u, v, n, D = hf(A["c"], "bride")
    return (A["per"] == 1) & (np.hypot(u - um - pu, v - pv) < 0.6)


def corr_g1(A):         # g1: his brow boxes above the frame (both sides: mirror target + sliver strip)
    return box(A["c"], A["per"], "groom", 0, 0.98 * 7.80, 0.05 * 7.80, 0.66 * 7.80, -0.5 * 7.80, 99, mirror=True)


def corr_x1(A):         # x1: her skin pieces low on the back (z < 62 mm)
    return (A["per"] == 1) & (A["c"][:, 2] < 62.0)


def corr_adopt(A):      # stage 2 adopt.sh lash: both eye zones (planar upper lash band + merge seam)
    return box(A["c"], A["per"], "groom", 0, 7.5, -3.5, 3.0, mirror=True) | box(A["c"], A["per"], "bride", 0, 7.5, -3.5, 3.0, mirror=True)


def corr_b4(A):         # stage 2 b3_brows (outline/stroke): her brow boxes
    D = hd["bride"][4]
    return box(A["c"], A["per"], "bride", 0.2, 1.0 * D, 0.12 * D, 0.66 * D, -0.5 * D, 99, mirror=True)


def corr_body(A):       # stage 2 k1 islands / c3 borders / k2 slivers: below each chin
    m = np.zeros(len(A["c"]), bool)
    for who, pid in (("groom", 0), ("bride", 1)):
        o, R, U, N, D = hd[who]
        m |= (A["per"] == pid) & ((((A["c"] - o) @ U) < -8.5) | (A["c"][:, 2] < o[2] - 8.5))
    return m


STAGES = [("s3 design (bindi, sindoor)", "ft.npz", "design.npz", corr_design),
          ("s4 glasses by thickness", "design.npz", "glasses.npz", corr_glasses),
          ("colour_cleanup", "glasses.npz", "clean.npz", corr_clean),
          ("e1 earrings gold", "clean.npz", "ear.npz", corr_ear),
          ("n4 pearl", "ear.npz", "pearl.npz", corr_pearl),
          ("g1 his brow mirror + slivers", "pearl.npz", "g1out.npz", corr_g1),
          ("x1 her back-leg skin -> saree", "g1out.npz", "final.npz", corr_x1)]
import os
if os.environ.get("FZ_SET") == "s2":
    STAGES = [("adopt.sh planar lash (both)", "frozen_g1out.npz", "adopt_lash/whole_adopted.npz", corr_adopt),
              ("b3 her brows (hybD shape)", "adopt_lash/whole_adopted.npz", os.environ.get("FZ_BROWS", "b4.npz"), corr_b4),
              ("d1 bindi circle", os.environ.get("FZ_BROWS", "b4.npz"), "d1b.npz", corr_design),
              ("k1 clothes islands", "d1b.npz", "k1.npz", corr_body),
              ("c3 border smoothing", "k1.npz", "c3b.npz", corr_body),
              ("k2 slivers", "c3b.npz", "k2.npz", corr_body),
              ("x1 her back-leg skin -> saree", "k2.npz", "final.npz", corr_x1)]
def corr_l1(A):         # stage 3 l1 lash ends: 3.2 mm round each iris (region 3.0 + leftovers 3.2)
    import sys as _s; _s.path.insert(0, str(W.parent / "xlib/lib")); import common as _C
    m = np.zeros(len(A["c"]), bool)
    for who, pid in (("groom", 0), ("bride", 1)):
        for c0 in _C.iris_centres(who):
            m |= (A["per"] == pid) & (np.linalg.norm(A["c"] - c0, axis=1) < 3.25)
    return m


def corr_c5(A):         # stage 3 c5: the back-collar ball
    return (A["per"] == 0) & (np.linalg.norm(A["c"] - np.array([-14.35, 7.68, 172.69]), axis=1) < 3.05)


if os.environ.get("FZ_SET") == "s3":
    STAGES = [("l1 lash ends (both)", "s2final.npz", "l1.npz", corr_l1),
              ("c5 back-collar tooth", "l1.npz", "final.npz", corr_c5)]
def corr_s4brow(A):     # stage 4 s4_brows: her brow boxes (same terms as s4_brows.py: 0.2-1.0 D, v 0.08-0.7 D, n > -0.6 D)
    u, v, n, D = hf(A["c"], "bride")
    return (A["per"] == 1) & (np.abs(u) > 0.2) & (np.abs(u) < 1.0 * D) & (v > 0.08 * D) & (v < 0.7 * D) & (n > -0.6 * D)


def corr_s4eye(A):      # stage 4 s4_eyes: 2.9 mm (ZONE) round each iris point of work/frames.json, both heads
    fr = json.load(open(W / "frames.json")); m = np.zeros(len(A["c"]), bool)
    for who, pid in (("groom", 0), ("bride", 1)):
        for k in ("eye_l_3d", "eye_r_3d"):
            m |= (A["per"] == pid) & (np.linalg.norm(A["c"] - np.asarray(fr[who][k], float), axis=1) < 2.95)
    return m


def corr_s4strand(A):   # stage 4 s4_strands: his hair region above VMIN 4.6 mm in the head frame
    u, v, n, D = hf(A["c"], "groom")
    return (A["per"] == 0) & (v > 4.6)


def corr_s4hl(A):       # stage 4 s4_hairline: her three windows (HALF 2.6 mm square -> 3.7 mm ball)
    m = np.zeros(len(A["c"]), bool)
    for p in ((23.5, -1.7, 176.9), (22.7, -3.2, 179.1)):
        m |= (A["per"] == 1) & (np.linalg.norm(A["c"] - np.asarray(p), axis=1) < 3.7)
    # 4b: his groom_fringe window
    m |= (A["per"] == 0) & (np.linalg.norm(A["c"] - np.asarray((-8.723, -15.562, 189.533)), axis=1) < 3.7)
    return m


def corr_s4all(A):
    return corr_s4brow(A) | corr_s4eye(A) | corr_s4hl(A) | corr_s4strand(A)


if os.environ.get("FZ_SET") == "s4":
    STAGES = [("s4 frame mask (no paint)", "final.npz", "s4_0.npz", lambda A: np.zeros(len(A["c"]), bool)),
              ("s4 her brows (clay ridge)", "s4_0.npz", "s4a0.npz", corr_s4brow),
              ("s4b brow tail speck", "s4a0.npz", "s4a.npz", corr_s4brow),
              ("s4 eyes (both heads)", "s4a.npz", "s4b.npz", corr_s4eye),
              ("s4 eye enclosed-skin fill", "s4b.npz", "s4b2.npz", corr_s4eye),
              ("s4b his strand tips (no caps)", "s4b2.npz", "s4c0.npz", corr_s4strand),
              ("s4b his enclosed fringe skin", "s4c0.npz", "s4c.npz", corr_s4strand),
              ("s4 hairline windows (+his fringe)", "s4c.npz", "s4d.npz", corr_s4hl),
              ("s4 whole: final -> final_s4", "final.npz", "final_s4.npz", corr_s4all)]
def corr_4dtemple(A):   # 4d: his accepted temple csmooth windows (work/s4d_temple_wins.json, HALF 2.6 mm -> 3.7 mm ball)
    wj = json.load(open(W / "s4d_temple_wins.json")); m = np.zeros(len(A["c"]), bool)
    for k in ("groom_tL0", "groom_tL1", "groom_tR3", "groom_tR4", "groom_tL5", "groom_tR7", "groom_tR9"):
        m |= (A["per"] == 0) & (np.linalg.norm(A["c"] - np.asarray(wj[k][1], float), axis=1) < 3.7)
    return m


def corr_4dnape(A):     # 4d: his nape region of s4d_smooth.py (n < -15.5, v < -3) + 1.35 mm halo
    u, v, n, D = hf(A["c"], "groom")
    return (A["per"] == 0) & (n < -15.5 + 1.4) & (v < -3 + 1.4)


def corr_4dkurta(A):    # 4d: his kurta edge facing the bride (u > 12 in his head frame, z 60-125)
    u, v, n, D = hf(A["c"], "groom")
    return (A["per"] == 0) & (u > 12) & (A["c"][:, 2] > 60) & (A["c"][:, 2] < 125)


def corr_4dbody(A):     # 4d: accepted body windows of work/s5d_report.json (ball half + 0.4 mm)
    wj = json.load(open(W / "s5_windows.json")); rp = json.load(open(W / "s5d_report.json")); m = np.zeros(len(A["c"]), bool)
    for k, r in rp.items():
        if str(r.get("result", "")).startswith("ACC"):
            w = wj[k]; m |= (A["per"] == (0 if w["who"] == "groom" else 1)) & (np.linalg.norm(A["c"] - np.asarray(w["p"]), axis=1) < float(w.get("half", 1.6)) + 0.45)
    return m


if os.environ.get("FZ_SET") == "s4d":
    STAGES = [("4d his temples (csmooth)", "s4d.npz", "s4e5.npz", corr_4dtemple),
              ("4d his nape (smooth_binary)", "s4e5.npz", "s4e6.npz", corr_4dnape),
              ("4d kurta green -> white", "s4e6.npz", "s4e8.npz", corr_4dkurta),
              ("4d body windows (limits)", "final_s4d.npz", "final_s5d.npz", corr_4dbody),
              ("4d whole: final_s4_4c -> final_s4", "final_s4_4c.npz", "final_s4.npz",
               lambda A: corr_4dtemple(A) | corr_4dnape(A) | corr_4dkurta(A) | corr_4dbody(A))]
FROZEN = {"eyes+lash (bride)": ("bride", 0, 6.5, -2.2, 1.6), "brows (bride)": ("bride", 0.3, 7.5, 1.6, 4.8),
          "lips (bride)": ("bride", 0, 3.6, -8.2, -5.9), "eyes (groom)": ("groom", 0, 6.5, -2.2, 1.6),
          "nath": None}
rep = []
print(f"{'stage':32s} {'changed mm2':>11s} {'outside corridor mm2':>21s} {'protected changed mm2':>22s} frozen changed mm2")
for name, a, b, corr in STAGES:
    A0, B = load(a), load(b)
    t = cKDTree(A0["c"]); d, j = t.query(B["c"], k=1)
    ch = (B["l"] != A0["l"][j])
    cor = corr(B)
    tot = float(B["a"][ch].sum()); out = float(B["a"][ch & ~cor].sum())
    pr = float(B["a"][ch & B["prot"]].sum()) if B["prot"] is not None and name != "colour_cleanup" else float(B["a"][ch & B["prot"]].sum()) if B["prot"] is not None else None
    fz = {}
    for k, spec in FROZEN.items():
        if spec is None:
            nj = json.load(open(W / "nath.json")); u, v, n, D = hf(B["c"], "bride")
            m = (B["per"] == 1) & (u - um > 1.2) & (u - um < 3.4) & (v > -6.2) & (v < -3.0) & (n > -2) & ~corr_pearl(B)
        else:
            who, u0, u1, v0, v1 = spec; m = box(B["c"], B["per"], who, u0, u1, v0, v1, mirror=True)
        fz[k] = round(float(B["a"][ch & m & ~cor].sum()), 4)
    ow = ch & ~(np.isin(B["l"], [0, 1, 2]) & np.isin(A0["l"][j], [0, 1, 2]))
    fz["gold/green/red involved (must be 0)"] = round(float(B["a"][ow].sum()), 4)
    r = {"stage": name, "in": a, "out": b, "changed_mm2": round(tot, 3), "outside_corridor_mm2": round(out, 4),
         "protected_changed_mm2": None if pr is None else round(pr, 4), "frozen_changed_outside_corridor_mm2": fz,
         "unmatched_faces_gt_0p05mm": int((d > 0.05).sum())}
    rep.append(r)
    print(f"{name:32s} {tot:11.3f} {out:21.4f} {('-' if pr is None else f'{pr:.4f}'):>22s} {fz}")
json.dump(rep, open(W / (f"fz_{os.environ['FZ_SET']}.json" if os.environ.get("FZ_SET") in ("s2", "s3", "s4", "s4d") else "fz.json"), "w"), indent=1)
