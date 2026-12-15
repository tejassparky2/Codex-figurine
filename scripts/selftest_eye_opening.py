"""selftest_eye_opening.py: scripts/eye_opening.py (the sculpted eye opening trace + the "skin inside the eye" check).

  python scripts/selftest_eye_opening.py            synthetic eye only (no job files, no GPU needed), ~1 min
  python scripts/selftest_eye_opening.py --jobs     + the real fixtures (skipped when a file is missing), ~10 min:
        MUST FAIL  couple bust groom r3c, r3d (white on the cornea only), bride r3c
        MUST PASS  couple bust groom r3e (head frame and the owner's front camera)
        REPORT     approved faces (saree bride / groom v8, teal bust, white tee = Pixar): printed, not asserted
     writes projects/_perfect_colour_review/work/eye_open/fixtures.md + one debug image per fixture.

Synthetic eye (mm, eye distance 13.93): eyeball sphere r 6, cornea dome r 1.1 (+0.30), lids (0.35 step + a 0.6 bulge) in front of the ball
outside an almond 5.4 x 1.9 (so the lids clip the cornea, as on the couple bust groom).
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import eye_opening as EO  # noqa: E402

D = 13.93
AW, AH = 2.7, 0.95          # almond half width / half height
N_OK = 0; N_BAD = 0
DISH = None


def check(name, cond, info=""):
    global N_OK, N_BAD
    if cond:
        N_OK += 1
    else:
        N_BAD += 1
    print(f"  {'ok  ' if cond else 'FAIL'} {name} {info}")


def almond_sd(x, y):
    """> 0 outside the almond |y| < AH (1 - (x/AW)^2)."""
    h = AH * (1 - (x / AW) ** 2)
    return np.where(np.abs(x) < AW, np.abs(y) - h, np.hypot(np.abs(x) - AW, y) + 0.0)


def surface(x, y):
    ball = np.sqrt(np.maximum(36.0 - x ** 2 - y ** 2, 1.0)) - 6.0
    r = np.hypot(x, y)
    cornea = 0.30 * np.clip(1 - (r / 1.1) ** 2, 0, None)
    if DISH is not None:                                       # iris dish instead of the cornea dome
        rd = np.hypot(x - DISH[0], y - DISH[1]); cornea = -0.10 * (1 - np.clip((rd - DISH[2] + 0.06) / 0.12, 0, 1))
    d = almond_sd(x, y)
    tt = np.clip(d / 0.12, 0, 1)
    # a lid = a 0.35 step at the margin, then a bulge that rises and falls back to the face (an exact offset of the
    # ball would be a second "eyeball" for the surface fit: real lids are not)
    lid = 0.35 * tt * tt * (3 - 2 * tt) + 0.6 * np.sin(np.clip(d / 2.5, 0, 1) * np.pi)
    return ball + np.where(d > 0, lid, cornea)


def make_mesh(step=0.05, scale=1.0):
    hu, hv = 0.60 * D, 0.36 * D
    xs = np.arange(-hu, hu + step, step); ys = np.arange(-hv, hv + step, step)
    X, Y = np.meshgrid(xs, ys)
    Z = surface(X, Y)
    V = np.stack([X.ravel(), Z.ravel(), Y.ravel()], 1)          # right = +x, normal = +y, up = +z
    nx, ny = len(xs), len(ys)
    i = (np.arange(ny - 1)[:, None] * nx + np.arange(nx - 1)[None, :]).ravel()
    F = np.concatenate([np.stack([i, i + 1, i + nx], 1), np.stack([i + 1, i + nx + 1, i + nx], 1)])
    return V * scale, F


def paint(V, F, kind, scale=1.0):
    C = V[F].mean(1) / scale
    x, y = C[:, 0], C[:, 2]
    d = almond_sd(x, y); r = np.hypot(x, y)
    L = np.zeros(len(F), np.int64)
    inside = d < 0
    if kind == "cornea_only":
        L[inside & (r < 1.3)] = 2
    elif kind in ("full", "white_on_lid", "lower_strip"):
        L[inside] = 2
        if kind == "white_on_lid":
            L[(d >= 0) & (d < 1.0) & (y > 0) & (np.abs(x) < 1.5)] = 2
        if kind == "lower_strip":
            L[inside & (d > -0.30) & (y < 0)] = 0
    L[inside & (r < 0.75)] = 1                                 # iris
    L[(d >= 0) & (d < 0.3) & (y > 0)] = 1 if kind != "white_on_lid" else L[(d >= 0) & (d < 0.3) & (y > 0)]
    return L


FRAME = dict(right=[1, 0, 0], up=[0, 0, 1], normal=[0, 1, 0])


def synthetic():
    print("synthetic eye")
    V, F = make_mesh()
    e = np.array([0, surface(0.0, 0.0), 0.0])
    t0 = time.time()
    t = EO.trace_eye(V, F, e, FRAME["right"], FRAME["up"], FRAME["normal"], D)
    check("trace found", t is not None, f"({time.time() - t0:.0f} s)")
    if t is None:
        return
    check("width = the almond, corner to corner", abs(t["W"] - 2 * AW) < 0.35, f"W {t['W']:.2f} (true {2 * AW})")
    check("height = lid to lid", abs(t["H"] - 2 * AH) < 0.25, f"H {t['H']:.2f} (true {2 * AH})")
    check("the cornea alone is much narrower (the old opening)", t["cornea_W"] < 0.7 * t["W"], f"cornea {t['cornea_W']:.2f}")
    check("outline sits on the lid margins", t["support"] >= 0.9, f"support {t['support']:.2f}")
    check("outline polygon + 3-D + corners + face mask", len(t["outline_mm"]) > 50 and t["outline_3d"].shape[1] == 3
          and len(t["corners"]) == 2 and len(t["faces"]) > 1000)
    xs_ = t["outline_mm"][:, 0]
    check("corner points at +-half width", abs(t["corners"][0]["mm"][0] + AW) < 0.25 and abs(t["corners"][1]["mm"][0] - AW) < 0.25,
          f"{t['corners'][0]['mm'][0]:.2f} .. {t['corners'][1]['mm'][0]:.2f}; outline x {xs_.min():.2f} .. {xs_.max():.2f}")
    for kind, want, key in (("cornea_only", "FAIL", "skin_inside_mm2"), ("full", "PASS", "skin_inside_mm2"),
                            ("white_on_lid", "PASS", "white_outside_mm2"), ("lower_strip", "FAIL", "skin_inside_mm2")):
        c = EO.check_paint(t, paint(V, F, kind))
        check(f"paint '{kind}' -> {want}", c["verdict"] == want, f"skin inside {c['skin_inside_mm2']}, white on lids {c['white_outside_mm2']}")
        if kind == "white_on_lid":
            check("white on the lid is a WARN, a FAIL with fail_white", len(c["warns"]) == 1
                  and EO.check_paint(t, paint(V, F, kind), fail_white=True)["verdict"] == "FAIL")
        if kind == "full":
            check("clean paint: no warning", not c["warns"])
    # old checker's opening = the cornea: a cornea-only white fills it completely (that is why it was never caught)
    c = EO.check_paint(dict(t, O=t["cornea"], alts=[]), paint(V, F, "cornea_only"))
    check("vs the CORNEA outline the cornea-only paint has no skin inside (the old blind spot)", c["skin_inside_mm2"] < 0.15,
          f"{c['skin_inside_mm2']}")
    # scale: a head half the size
    V2, F2 = make_mesh(scale=0.5)
    t2 = EO.trace_eye(V2, F2, e * 0.5, FRAME["right"], FRAME["up"], FRAME["normal"], D * 0.5)
    check("half-size head: same almond x 0.5", t2 is not None and abs(t2["W"] - AW) < 0.2, f"W {t2['W']:.2f}" if t2 else "")
    if t2 is not None:
        c = EO.check_paint(t2, paint(V2, F2, "cornea_only", 0.5))
        check("half-size cornea-only paint still FAILs", c["verdict"] == "FAIL", f"skin inside {c['skin_inside_mm2']}")
    # tilted / turned head: rotate mesh and frame together
    a, b = np.radians(25), np.radians(-18)
    Rz = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, np.cos(b), -np.sin(b)], [0, np.sin(b), np.cos(b)]])
    M = Rz @ Rx
    t3 = EO.trace_eye(V @ M.T + 5.0, F, e @ M.T + 5.0, M @ np.array(FRAME["right"], float), M @ np.array(FRAME["up"], float),
                      M @ np.array(FRAME["normal"], float), D)
    check("turned + tilted head: same almond", t3 is not None and abs(t3["W"] - t["W"]) < 0.08 and abs(t3["H"] - t["H"]) < 0.08,
          f"{t3['W']:.2f} x {t3['H']:.2f}" if t3 else "")
    # glasses: a lens plate 1.2 mm in front of the eye, hidden by the mask
    gx = np.array([[-4, 1.2, -2.5], [4, 1.2, -2.5], [4, 1.2, 2.5], [-4, 1.2, 2.5]], float) + e
    Vg = np.concatenate([V, gx]); Fg = np.concatenate([F, len(V) + np.array([[0, 1, 2], [0, 2, 3]])])
    keep = np.ones(len(Fg), bool); keep[-2:] = False
    t4 = EO.trace_eye(Vg, Fg, e, FRAME["right"], FRAME["up"], FRAME["normal"], D, keep=keep)
    check("glasses hidden by the mask: same almond", t4 is not None and abs(t4["W"] - t["W"]) < 0.05, f"W {t4['W']:.2f}" if t4 else "")
    t5 = EO.trace_eye(Vg, Fg, e, FRAME["right"], FRAME["up"], FRAME["normal"], D)
    check("glasses NOT hidden: no almond is reported as sure", t5 is None or not t5["sure"] or abs(t5["W"] - t["W"]) > 0.5,
          "(a lens in front of the eye hides it: pass --exclude)")
    # sculpted iris disc (2026-12-16): a shallow DISH r 1.0 at (-0.6, 0.05) instead of the cornea dome
    global DISH
    DISH = (-0.6, 0.05, 1.0)
    Vd, Fd = make_mesh(); DISH = None
    ed = np.array([0, float(Vd[np.argmin(np.hypot(Vd[:, 0], Vd[:, 2])), 1]), 0.0])
    td = EO.trace_eye(Vd, Fd, ed, FRAME["right"], FRAME["up"], FRAME["normal"], D)
    check("dish eye: trace found", td is not None)
    if td is not None:
        dd = EO.iris_disc(td)
        check("dish disc found, polarity DISH", dd["found"] and dd["polarity"] == 1, f"support {dd['support']} arc {dd['arc']} polarity {dd.get('polarity')}")
        check("dish disc centre x and radius within 0.12 mm", abs(dd["cx"] + 0.6) < 0.12 and abs(dd["r"] - 1.0) < 0.12, f"cx {dd['cx']:.2f} cy {dd['cy']:.2f} r {dd['r']:.2f}")
        Cd = Vd[Fd].mean(1); xd, yd = Cd[:, 0], Cd[:, 2]; ins_ = almond_sd(xd, yd) < 0
        def pd(cx):
            L_ = np.zeros(len(Fd), np.int64); L_[ins_] = 2; L_[ins_ & (np.hypot(xd - cx, yd - 0.05) < 1.0)] = 1
            L_[(almond_sd(xd, yd) >= 0) & (almond_sd(xd, yd) < 0.3) & (yd > 0)] = 1                      # lash
            return L_
        c1 = EO.check_iris(td, pd(-0.6), disc=dd); c2 = EO.check_iris(td, pd(0.0), disc=dd)
        check("iris painted on the disc -> PASS", c1["verdict"] == "PASS", f"edge off {c1.get('edge_off_mm')}")
        check("iris painted 0.6 mm beside the disc -> FAIL", c2["verdict"] == "FAIL", f"edge off {c2.get('edge_off_mm')}")
        d0 = EO.iris_disc(t)
        check("cornea-dome eye: no DISH disc (a dome, or none)", not (d0["found"] and d0["polarity"] == 1), f"found {d0['found']} polarity {d0.get('polarity')} r {d0.get('r')}")
    # frames.json helpers
    fr = dict(origin=[D / 2, 0, 0], interocular_mm=D, eye_l_3d=e.tolist(), **FRAME)
    check("eye_points reads eye_l_3d, derives the other from origin", np.allclose(EO.eye_points(fr)["l"], e)
          and np.allclose(EO.eye_points(fr)["r"], [D, 0, 0]))


J = "projects/couple_bust_glasses_saree"; CA = "projects/_perfect_colour_review/cache"
JOBS = [  # name, npz, frames ("auto" = MediaPipe), who, exclude, style, expect
    ("couple bust groom r3c", f"{J}/color_r3c/parts/groom.npz", f"{J}/color_r1/work/frames.json", "groom", f"{J}/color_r3/work/groom_frame_d.npy", "semi_real", "FAIL"),
    ("couple bust groom r3d", f"{J}/color_r3d/parts/groom.npz", f"{J}/color_r1/work/frames.json", "groom", f"{J}/color_r3d/work/glasses_d.npy", "semi_real", "FAIL"),
    ("couple bust bride r3c", f"{J}/color_r3c/parts/bride.npz", f"{J}/color_r1/work/frames.json", "bride", None, "semi_real", "FAIL"),
    ("couple bust groom r3e (head frame)", f"{J}/color_r3e/parts/groom.npz", f"{J}/color_r1/work/frames.json", "groom", f"{J}/color_r3e/work/glasses_e.npy", "semi_real", "PASS"),
    ("couple bust groom r3e (front camera)", f"{J}/color_r3e/parts/groom.npz", f"{J}/color_r3e/work/frames_front.json", "groom", f"{J}/color_r3e/work/glasses_e.npy", "semi_real", "PASS"),
    ("couple bust bride r3i (iris off the sculpted disc)", f"{J}/color_r3i/parts/bride.npz", f"{J}/color_r1/work/frames.json", "bride", None, "semi_real", "FAIL"),
    ("couple bust bride r3k (iris on the disc)", f"{J}/color_r3k/parts/bride.npz", f"{J}/color_r1/work/frames.json", "bride", None, "semi_real", "IRIS_OK"),
    ("saree bride v8 (approved)", f"{CA}/saree_bride.npz", "auto", "face0", None, "semi_real", None),
    ("saree groom v8 (approved)", f"{CA}/saree_groom.npz", "auto", "face0", None, "semi_real", None),
    ("teal bust (printed)", f"{CA}/teal_bust.npz", "auto", "face0", None, "semi_real", None),
    ("white tee (Pixar, approved)", f"{CA}/white_tee.npz", "auto", "face0", None, "pixar", None),
]


# The disc check is NOT asserted on these: the couple bust groom has sculpted discs too (dish, r 1.30 mm) and his
# painted irises (r 1.54, RULES 4.10 "0.8 x opening") reach 0.56 / 0.60 mm past their right edges.  The owner accepted
# his eyes and circled only hers, so whether his are a fault is an OPEN question (reported 2026-12-16, r3k); the
# fixture keeps asserting what was approved (the almond paint) and prints the disc result in the table.
DISC_REPORT_ONLY = {"couple bust groom r3e (head frame)", "couple bust groom r3e (front camera)"}


def jobs():
    from PIL import Image
    out = ROOT / "projects/_perfect_colour_review/work/eye_open"; out.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, npz, frames, who, excl, style, expect in JOBS:
        p = ROOT / npz
        if not (p.exists() or Path(str(p) + ".packed.json").exists()):
            print(f"  skip {name}: {npz} not here"); continue
        tag = name.split("(")[0].strip().replace(" ", "_") + ("_front" if "front" in name else "")
        if frames == "auto":
            fj = out / f"frames_auto_{tag}.json"
            if not fj.exists():
                fj.write_text(json.dumps(EO.auto_frames(p, log=lambda *_: None), indent=1))
            frs = json.loads(fj.read_text())
        else:
            frs = json.loads((ROOT / frames).read_text())
        if who not in frs:
            print(f"  skip {name}: no face found"); continue
        V, F, L, z = EO.load_mesh(p)
        keep = ~np.load(ROOT / excl).astype(bool) if excl else None
        tr = EO.trace_person(V, F, frs[who], keep=keep)
        verd = []; pics = []; iris_bad = []
        dd = dict(zip(("l", "r"), EO.iris_discs(tr["l"], tr["r"]))) if tr.get("l") is not None and tr.get("r") is not None else {}
        both = bool(dd) and dd["l"]["found"] and dd["r"]["found"]
        for k, t in tr.items():
            if t is None:
                rows.append((name, k, "-", "-", "-", "-", "no trace", "-")); verd.append("UNSURE"); continue
            dish = both and dd[k]["polarity"] == 1
            c = EO.check_paint(t, L, fail_white=dish)
            ci = EO.check_iris(t, L, disc=dd[k]) if both else dict(verdict="NO_DISC")
            if ci["verdict"] == "FAIL":
                iris_bad.append(k)
                if dish and c["verdict"] != "UNSURE" and name not in DISC_REPORT_ONLY:
                    c["verdict"] = "FAIL"
            disc_txt = (f"{'dish' if dd[k]['polarity'] == 1 else 'dome'} r {ci['disc_r']}, paint edge off {ci.get('edge_off_mm', '-')} mm: {ci['verdict']}" if both else "none")
            v = c["verdict"] if not (style == "pixar" and c["verdict"] == "FAIL") else "INFO"
            verd.append(v); pics.append(EO.debug_image(t, L, check=c))
            rows.append((name, k, f"{t['W']:.2f} x {t['H']:.2f}", f"{t['cornea_W']:.2f}", c["skin_inside_mm2"], c["white_outside_mm2"],
                         f"{v}{' +WARN white' if c['warns'] else ''} (lid support {t['support']:.2f})", disc_txt))
        if pics:
            w = max(q.shape[1] for q in pics)
            Image.fromarray(np.concatenate([np.pad(q, ((0, 0), (0, w - q.shape[1]), (0, 0))) for q in pics], 0)).save(out / f"fx_{tag}.jpg", quality=88)
        got = "FAIL" if "FAIL" in verd else ("UNSURE" if ("UNSURE" in verd or "INFO" in verd) else "PASS")
        if expect == "IRIS_OK":
            check(f"{name}: painted iris on the sculpted disc in both eyes, no eye FAILs", both and not iris_bad and got != "FAIL", f"got {got}, iris off in {iris_bad}")
        elif expect:
            check(f"{name}: must {expect}", got == expect, f"got {got}")
        else:
            print(f"  info {name}: {got}")
    md = ["| model | eye | almond W x H mm | cornea W | skin inside mm2 | white on lids mm2 | verdict | sculpted iris disc |", "|---|---|---|---|---|---|---|---|"]
    md += ["| " + " | ".join(str(x) for x in r) + " |" for r in rows]
    (out / "fixtures.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    synthetic()
    if "--jobs" in sys.argv:
        print("job fixtures")
        jobs()
    print(f"selftest_eye_opening: {N_OK} ok, {N_BAD} failed")
    sys.exit(1 if N_BAD else 0)
