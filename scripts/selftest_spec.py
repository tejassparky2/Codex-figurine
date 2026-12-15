"""selftest_spec.py: the perfect-colouring test tools on a synthetic sheet (no customer data, no GPU, ~10 s).
  scripts/qa/clay_parts.py, inject_faults.py, disagreement.py, art_pixel_test.py
usage: python scripts/selftest_spec.py [--big]      (--big: timing on a 2 M-face sheet)
"""
from __future__ import annotations

import json
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts" / "qa"))
from qa_az.core import Part  # noqa: E402
import clay_parts as CP  # noqa: E402
import inject_faults as IF  # noqa: E402
import disagreement as DG  # noqa: E402
import art_pixel_test as AP  # noqa: E402

N_OK = 0; N_BAD = 0


def check(name, cond, info=""):
    global N_OK, N_BAD
    if cond:
        N_OK += 1
    else:
        N_BAD += 1
    print(f"  {'ok  ' if cond else 'FAIL'} {name} {info}")


def sheet(n=200, h=0.1, gap=False):
    """a height-field sheet n x n cells of h mm: a raised square plateau (label 1, sculpted: creases all round), a
    raised bar (label 1) and a FLAT painted disc (label 2, no crease: the clay cannot find it)."""
    x = np.arange(n + 1) * h
    X, Y = np.meshgrid(x, x, indexing="ij")
    Z = np.zeros_like(X)
    S = n * h
    plat = (X > 0.25 * S) & (X < 0.5 * S) & (Y > 0.25 * S) & (Y < 0.5 * S)
    bar = (X > 0.6 * S) & (X < 0.9 * S) & (Y > 0.2 * S) & (Y < 0.2 * S + 1.0)
    Z[plat] = 1.0; Z[bar] = 0.6
    if gap:                                             # a 0.2 mm notch in the plateau's wall: the crease has a gap
        g = (np.abs(Y - 0.375 * S) < 0.1) & (np.abs(X - 0.25 * S) < 0.25)
        Z[g & ~plat] = 0.0
        Z[g & plat] = np.linspace(0, 1, int(g.sum()))[: int((g & plat).sum())] * 0 + 1.0
    V = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
    i, j = np.meshgrid(np.arange(n), np.arange(n), indexing="ij")
    a = (i * (n + 1) + j).ravel(); b = a + 1; c = a + n + 1; d = c + 1
    F = np.concatenate([np.stack([a, c, b], 1), np.stack([b, c, d], 1)])
    C = V[F].mean(1)
    L = np.zeros(len(F), np.int64)
    zc = V[F][:, :, 2].min(1)
    L[zc > 0.3] = 1
    disc = np.hypot(C[:, 0] - 0.75 * S, C[:, 1] - 0.7 * S) < 1.5
    L[disc] = 2
    return V, F, L


def main():
    V, F, L = sheet()
    P = Part(V, F, L)
    print("clay_parts")
    part, _, _ = CP.clay_parts(P, log=lambda *a: None)
    L01 = np.where(L == 2, 0, L)
    c, _ = CP.ceiling(P, part, L01)
    check("sculpted parts found (plateau + bar)", c["area_accuracy"] > 0.985, f"acc {c['area_accuracy']:.4f}, {c['parts']} parts")
    check("true edges lie on part edges", c["edge_on_part_share"] > 0.9, f"{c['edge_on_part_share']:.3f}, p95 {c['edge_p95_mm']:.3f} mm")
    c2, _ = CP.ceiling(P, part, L)
    check("a flat painted disc is NOT a clay part (ceiling drops)", c2["per_label_recall"][2] < 0.2,
          f"disc recall {c2['per_label_recall'][2]:.2f}")
    area = np.bincount(part, P.area)
    check("no part below the minimum area", area.min() >= 0.5, f"min {area.min():.2f} mm2")
    Vg, Fg, Lg = sheet(gap=True)
    Pg = Part(Vg, Fg, Lg)
    pg, _, _ = CP.clay_parts(Pg, log=lambda *a: None)
    cg, _ = CP.ceiling(Pg, pg, np.where(Lg == 2, 0, Lg))
    check("crease with a 0.2 mm gap still separates", cg["area_accuracy"] > 0.98, f"acc {cg['area_accuracy']:.4f}")

    print("inject_faults + score")
    tmp = Path(tempfile.mkdtemp(prefix="selftest_spec_"))
    good = tmp / "good.npz"
    np.savez(good, v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.int16))
    np.savez(tmp / "parts.npz", part=part)
    IF.main([str(good), str(tmp / "inj"), "--n", "4", "--spacing", "1.5", "--parts", str(tmp / "parts.npz")])
    truth = json.loads((tmp / "inj" / "truth.json").read_text())
    lim = dict(leak=(0.25, 8), halo=(0.25, 6), jitter=(0.25, 6), strand=(0.25, 4), deleted=(0.5, 20), wrong_part=(1, 40))
    for cls, e in truth["classes"].items():
        z = np.load(tmp / "inj" / e["file"])
        diff = np.flatnonzero(z["l"] != L)
        tf = np.unique(np.concatenate([f["faces"] for f in e["faults"]])) if e["faults"] else np.zeros(0, int)
        ar = [f["area_mm2"] for f in e["faults"]]
        check(f"{cls}: truth == changed faces, sizes in range",
              len(e["faults"]) >= 1 and np.array_equal(diff, tf) and all(lim[cls][0] <= x <= lim[cls][1] for x in ar),
              f"{len(e['faults'])} faults, {np.round(ar, 2).tolist()}")
    # perfect findings, none, and one far false alarm
    fnd = []
    for cls, e in truth["classes"].items():
        for f in e["faults"]:
            fnd.append(dict(type="x", fixture=Path(e["file"]).stem, faces=f["faces"], area_mm2=f["area_mm2"], printable=True))
    far = int(np.argmin(np.linalg.norm(P.cent - [0.3, 0.3, 0], axis=1)))
    fnd.append(dict(type="x", fixture="good__leak", faces=[far], area_mm2=1.0, printable=True))
    (tmp / "f.json").write_text(json.dumps(dict(findings=fnd)))
    rep = IF.score(truth, [tmp / "f.json"], None, 0.3, P)
    check("score: perfect findings -> recall 1", all(r["recall"] == 1.0 for r in rep["classes"].values()))
    check("score: one far finding = one false alarm", rep["classes"]["leak"]["false_alarms"] == 1
          and sum(r["false_alarms"] for r in rep["classes"].values()) == 1)
    (tmp / "e.json").write_text(json.dumps(dict(findings=[])))
    rep0 = IF.score(truth, [tmp / "e.json"], None, 0.3, P)
    check("score: no findings -> recall 0 / unscored", all(not r["caught"] for r in rep0["classes"].values()))

    print("disagreement")
    keep, _, _ = DG.clean_mask(P, np.zeros(len(F), bool))
    check("A vs A: nothing", not keep.any())
    e = truth["classes"]["leak"]
    Lf = np.load(tmp / "inj" / e["file"])["l"]
    keep, ids, tab = DG.clean_mask(P, Lf != L, 0.3, 0.3)
    big = [f for f in e["faults"] if f["area_mm2"] >= 0.6]
    rows = DG.circle_report(P, keep, [(str(i), np.asarray(f["at"]), 1.0) for i, f in enumerate(big)])
    check("printable leaks are disagreement pieces and their circles are hit", bool(big) and all(r["hit"] for r in rows),
          f"{len(big)} leaks, {len(tab['area'])} pieces")
    rows = DG.circle_report(P, keep, [("far", np.array([0.3, 0.3, 0.0]), 0.3)], hit_mm=0.3)
    check("a circle on clean surface is a miss", not rows[0]["hit"])
    one = np.zeros(len(F), bool); one[far] = True
    check("a single 0.005 mm2 face is below print resolution", not DG.clean_mask(P, one)[0].any())

    print("art_pixel_test")
    d = float(AP.de2000([50, 2.6772, -79.7751], [50, 0, -82.7485]))
    d2 = float(AP.de2000([60.2574, -34.0099, 36.2677], [60.4626, -34.1751, 39.4387]))
    check("CIEDE2000 reference pairs (Sharma)", abs(d - 2.0425) < 1e-3 and abs(d2 - 1.2644) < 1e-3, f"{d:.4f} {d2:.4f}")
    img = np.zeros((40, 80, 3), np.uint8); img[:, :40] = AP.hex_rgb("#F2C84B"); img[:, 40:] = AP.hex_rgb("#E0B09C")
    pal = dict(gold="#FFCC33", skin="#E6BAA8", black="#0E0E10")
    m = np.zeros((40, 80), bool); m[:, :40] = True
    check("gold patch is nearer gold", AP.test(img, m, pal, "gold", "skin")["share_a_nearer"] == 1.0)
    check("skin patch is nearer skin", AP.test(img, ~m, pal, "gold", "skin")["share_a_nearer"] == 0.0)

    print("edge_score + edge_lock")
    sys.path.insert(0, str(Path(__file__).resolve().parent / "auto"))
    import edge_score as ES
    import edge_lock as ELK
    P0 = Part(V, F, L)
    r = ES.score(P0, L, L)["all"]
    check("edge_score: a colouring scores 1.0 against itself", r["F@0.2"] == 1.0 and r["missing_mm@0.4"] == 0 and r["extra_mm@0.4"] == 0)
    perm = np.array([1, 0, 2, 3, 4, 5, 6, 7])[: int(L.max()) + 1] if L.max() >= 1 else np.arange(int(L.max()) + 1)
    r = ES.score(P0, L, perm[L])["all"]
    check("edge_score: renaming the colours changes nothing", r["F@0.2"] == 1.0 and r["region_acc_renamed"] > 0.999,
          f"F {r['F@0.2']:.3f} regions {r['region_acc_renamed']:.3f} labels {r['label_acc']:.3f}")
    zs = np.load(tmp / "inj" / truth["classes"]["strand"]["file"])["l"].astype(np.int64)
    r = ES.score(P0, L, zs)["all"]
    check("edge_score: strands are EXTRA edge length, nothing missing", r["extra_mm@0.4"] > 1.0 and r["precision@0.2"] < 1.0
          and r["recall@0.2"] > 0.97, f"extra {r['extra_mm@0.4']:.1f} mm, P {r['precision@0.2']:.3f}, R {r['recall@0.2']:.3f}")
    zd = np.load(tmp / "inj" / truth["classes"]["deleted"]["file"])["l"].astype(np.int64)
    r = ES.score(P0, L, zd)["all"]
    check("edge_score: a deleted part is MISSING edge length", r["missing_mm@0.4"] > 1.0 and r["recall@0.2"] < 1.0,
          f"missing {r['missing_mm@0.4']:.1f} mm")
    quiet = lambda *a_, **k_: None
    zj = np.load(tmp / "inj" / truth["classes"]["jitter"]["file"])["l"].astype(np.int64)
    Pj = Part(V, F, zj)
    Lk, cx = ELK.edge_lock(Pj, do_snap=False, log=quiet)
    rb = ELK.repair_report(Pj, zj, Lk, L, truth["classes"]["jitter"]["faults"], c=cx)
    check("edge_lock --no-snap: a jagged edge gets nearer the accepted one", rb["wrong_after_mm2"] < rb["wrong_before_mm2"],
          f"{rb['wrong_before_mm2']:.2f} -> {rb['wrong_after_mm2']:.2f} mm2")
    Lg_, cg_ = ELK.edge_lock(P0, do_snap=False, log=quiet)
    rg = ELK.repair_report(P0, L, Lg_, L, c=cg_)
    check("edge_lock --no-snap: a clean colouring has no printable damage", rg["damage_printable_mm2"] < 0.05,
          f"{rg['damage_printable_mm2']:.3f} mm2 printable, {rg['wrong_after_mm2']:.2f} mm2 in all")

    if "--big" in sys.argv:
        print("timing, 2 M faces")
        Vb, Fb, Lb = sheet(n=1000, h=0.1)
        Pb = Part(Vb, Fb, Lb)
        t = time.time(); pb, _, _ = CP.clay_parts(Pb); t1 = time.time() - t
        t = time.time(); IF.inject(Pb, "leak", 20, np.random.default_rng(0)); t2 = time.time() - t
        t = time.time(); DG.clean_mask(Pb, Lb == 2); t3 = time.time() - t
        print(f"  clay_parts {t1:.1f} s, inject 20 leaks {t2:.1f} s, disagreement clean {t3:.1f} s on {len(Fb)} faces")
    print("edge_cut")
    sys.path.insert(0, str(ROOT / "scripts" / "auto"))
    import edge_cut as EC
    n, h = 120, 0.1
    x = np.arange(n + 1) * h; X, Y = np.meshgrid(x, x, indexing="ij")
    Vc = np.stack([X.ravel(), Y.ravel(), np.zeros(X.size)], 1)
    i, j = np.meshgrid(np.arange(n), np.arange(n), indexing="ij")
    a_ = (i * (n + 1) + j).ravel(); b_ = a_ + 1; c_ = a_ + n + 1; d_ = c_ + 1
    Fc = np.concatenate([np.stack([a_, c_, b_], 1), np.stack([b_, c_, d_], 1)])
    Cc = Vc[Fc].mean(1)
    # a flat sheet with a DIAGONAL colour edge: on a grid it is a staircase (the sawtooth the owner circles)
    Lc = (Cc[:, 1] > 0.37 * Cc[:, 0] + 3.0).astype(np.int64)
    free = np.ones(len(Fc), bool)
    V2, F2, L2, par = EC.cut_region(Vc, Fc, Lc, free, sigma=0.25, drift=0.35, band=0.7, log=quiet)
    def dev(V, F, L):
        e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
        fid = np.tile(np.arange(len(F)), 3)
        o = np.lexsort((e[:, 1], e[:, 0])); e, fid = e[o], fid[o]
        same = (e[1:] == e[:-1]).all(1)
        be = np.flatnonzero(same & (L[fid[1:]] != L[fid[:-1]]))
        m = (V[e[be, 0]] + V[e[be, 1]]) / 2
        m = m[(m[:, 0] > 1) & (m[:, 0] < 11)]
        return float(np.abs(m[:, 1] - (0.37 * m[:, 0] + 3.0)).max())
    d0, d1 = dev(Vc, Fc, Lc), dev(V2, F2, L2)
    check("edge_cut: a staircase edge becomes a straight line", d1 < 0.4 * d0 and d1 < 0.03, f"(max deviation {d0:.3f} -> {d1:.3f} mm)")
    e2 = np.sort(np.concatenate([F2[:, [0, 1]], F2[:, [1, 2]], F2[:, [2, 0]]]), 1)
    ue, cnt = np.unique(e2, axis=0, return_counts=True)
    om = (V2[ue[cnt == 1, 0]] + V2[ue[cnt == 1, 1]]) / 2          # open edges may only lie on the sheet's own border
    S_ = n * h
    on_border = (np.minimum(np.minimum(om[:, 0], S_ - om[:, 0]), np.minimum(om[:, 1], S_ - om[:, 1])) < 1e-9)
    check("edge_cut: no hole inside the sheet, no non-manifold edge", bool(on_border.all()) and int((cnt > 2).sum()) == 0,
          f"({int((~on_border).sum())} open edges inside)")
    ar = lambda V, F: float(np.linalg.norm(np.cross(V[F][:, 1] - V[F][:, 0], V[F][:, 2] - V[F][:, 0]), axis=1).sum() / 2)
    check("edge_cut: surface area unchanged, parent valid", abs(ar(Vc, Fc) - ar(V2, F2)) < 1e-6 and par.max() < len(Fc) and len(par) == len(F2))
    a2 = lambda V, F, L: float((np.linalg.norm(np.cross(V[F][:, 1] - V[F][:, 0], V[F][:, 2] - V[F][:, 0]), axis=1) / 2)[L == 1].sum())
    check("edge_cut: colour areas kept within 0.5 %", abs(a2(V2, F2, L2) - a2(Vc, Fc, Lc)) < 0.005 * a2(Vc, Fc, Lc))
    fr2 = np.zeros(len(Fc), bool)
    V3, F3, L3, par3 = EC.cut_region(Vc, Fc, Lc, fr2, log=quiet)
    check("edge_cut: nothing free = nothing changes", len(F3) == len(Fc) and (L3 == Lc).all())
    # face_features --keep-labels: kept faces come back exactly (by parent); nothing else may take a kept label
    sys.path.insert(0, str(Path(__file__).resolve().parent / "auto"))
    import face_features as FFK
    L_in = np.array([0, 3, 5, 1, 0]); par = np.array([0, 1, 1, 2, 3, 4, 4]); keep_in = np.isin(L_in, [3, 5])
    L_out = np.array([1, 0, 3, 0, 1, 3, 0])       # face 1 lost gold, face 4 took gold, face 0 skin->black (allowed)
    Lr, n = FFK.restore_keep(L_out, L_in, par, keep_in, [3, 5])
    check("face_features --keep-labels: jewellery restored exactly, no new jewellery colour, other changes kept",
          Lr.tolist() == [1, 3, 3, 5, 1, 0, 0] and n == 3, f"({Lr.tolist()}, {n} restored)")
    # face_features --parts wall: a raised hair block whose sloped WALL is painted skin (the pale hairline rim, saree
    # bride 2026-12-15).  Above the eye line the wall turns hair; below it (sideburn) nothing moves; the flat skin
    # stays skin; a thin fringe strand at the wall foot is never eaten.
    nw, hw_ = 200, 0.1
    xw = np.arange(nw + 1) * hw_; Xw, Yw = np.meshgrid(xw, xw, indexing="ij")
    dout = np.hypot(np.maximum(np.abs(Xw - 10) - 4, 0), np.maximum(np.abs(Yw - 10) - 4, 0))
    Vw = np.stack([Xw.ravel(), Yw.ravel(), (0.8 * np.clip(1 - dout / 0.8, 0, 1)).ravel()], 1)
    iw, jw = np.meshgrid(np.arange(nw), np.arange(nw), indexing="ij")
    aw = (iw * (nw + 1) + jw).ravel(); bw = aw + 1; cw = aw + nw + 1; dw_ = cw + 1
    Fw = np.concatenate([np.stack([aw, cw, bw], 1), np.stack([bw, cw, dw_], 1)])
    Cw = Vw[Fw].mean(1); zmn = Vw[Fw][:, :, 2].min(1); zmx = Vw[Fw][:, :, 2].max(1)
    Lw = np.where(zmn >= 0.799, 1, 0)
    Lw[(np.abs(Cw[:, 0] - 12.0) < 0.09) & (Cw[:, 1] > 3.0) & (Cw[:, 1] < 5.25)] = 1
    Pw = Part(Vw, Fw, Lw)
    L2w, _ = FFK.hair_wall(Pw, Lw, [dict(at=[10.0, 10.0, 0.0], iod_mm=10.0, up=[0.0, 1.0, 0.0], hair_lab=1, skin_lab=0)], log=quiet)
    wl = (zmx > 0.01) & (zmn < 0.799) & (Lw == 0); abv = (Cw[:, 1] - 10) > 0.5
    from scipy.spatial import cKDTree as _KD
    far = (Lw == 0) & (zmx <= 0.01) & (_KD(Cw[(zmx > 0.01) & (zmn < 0.799)]).query(Cw)[0] > 0.3)
    r_up, r_lo = np.mean(L2w[wl & abv] == 1), np.mean(L2w[wl & ~abv & (Cw[:, 1] < 9)] == 0)
    r_far, r_hair = np.mean(L2w[far] == 0), np.mean(L2w[Lw == 1] == 1)
    check("face_features --parts wall: skin-painted hair wall -> hair above the eye line only, flat skin and strands kept",
          r_up > 0.97 and r_lo == 1.0 and r_far > 0.999 and r_hair == 1.0,
          f"(wall above {r_up:.3f} hair, below {r_lo:.3f} skin, flat {r_far:.4f} skin, hair kept {r_hair:.4f})")
    # face_features --parts corners: an almond eye whose white stops 0.45 mm short of both corners under a lash that
    # runs to the corners (the skin wedges the owner circled on the saree bride).  The rule closes the outline: the
    # wedge (detect mode = the gate number) drops, the skin inside the true opening drops, nothing changes > 0.3 mm away.
    nx, ny, hc = 160, 100, 0.05
    xc = np.arange(nx + 1) * hc; yc = np.arange(ny + 1) * hc; Xc, Yc = np.meshgrid(xc, yc, indexing="ij")
    Vq = np.stack([Xc.ravel(), Yc.ravel(), np.zeros(Xc.size)], 1)
    iq, jq = np.meshgrid(np.arange(nx), np.arange(ny), indexing="ij")
    aq = (iq * (ny + 1) + jq).ravel(); bq = aq + 1; cq = aq + ny + 1; dq = cq + 1
    Fq = np.concatenate([np.stack([aq, cq, bq], 1), np.stack([bq, cq, dq], 1)])
    Cq = Vq[Fq].mean(1); ex_, ey_ = 4.0, 2.5
    alm = ((Cq[:, 0] - ex_) / 1.6) ** 2 + ((Cq[:, 1] - ey_) / 0.6) ** 2 <= 1
    topq = ey_ + 0.6 * np.sqrt(np.clip(1 - ((Cq[:, 0] - ex_) / 1.6) ** 2, 0, 1))
    lashq = (Cq[:, 1] >= topq - 0.02) & (Cq[:, 1] <= topq + 0.35) & (np.abs(Cq[:, 0] - ex_) < 1.62)
    Lq = np.zeros(len(Fq), np.int64); Lq[alm & (np.abs(Cq[:, 0] - ex_) < 1.15)] = 2; Lq[lashq] = 1
    Lq[(np.hypot(Cq[:, 0] - ex_, Cq[:, 1] - ey_) < 0.45) & alm] = 1
    lmq = [None] * 478; tq = np.linspace(0, 2 * np.pi, 17)[:-1]
    for k_, idx in enumerate(FFK.EYE["R"]):
        lmq[idx] = [ex_ + 1.6 * np.cos(tq[k_]), ey_ + 0.6 * np.sin(tq[k_]), 0.0]
    lmq[33] = [ex_ - 1.6, ey_, 0.0]; lmq[133] = [ex_ + 1.6, ey_, 0.0]
    fq = dict(at=[ex_, ey_, 0.0], iod_mm=8.0, up=[0, 1.0, 0], view_d=[0, 0, -1.0], hair_lab=1, skin_lab=0, landmarks_3d=lmq)
    Kq = dict(skin=0, black=1, white=2)
    Pq = Part(Vq, Fq, Lq)
    _, r0q = FFK.eye_corners(Pq, Lq, [fq], Kq, detect_only=True, log=quiet)
    L2q, _ = FFK.eye_corners(Pq, Lq, [fq], Kq, length=0.6, width=0.42, log=quiet)
    _, r2q = FFK.eye_corners(Part(Vq, Fq, L2q), L2q, [fq], Kq, detect_only=True, log=quiet)
    from scipy.spatial import cKDTree as _KD2
    farq = _KD2(Cq[alm | lashq]).query(Cq)[0] > 0.3
    w0q = r0q[0]["wedge_inner_mm2"] + r0q[0]["wedge_outer_mm2"]; w2q = r2q[0]["wedge_inner_mm2"] + r2q[0]["wedge_outer_mm2"]
    s0q, s2q = Pq.area[alm & (Lq == 0)].sum(), Pq.area[alm & (L2q == 0)].sum()
    check("face_features --parts corners: skin wedges at the eye corners closed, nothing changed away from the eye",
          w0q > 0.2 and w2q < 0.03 and s2q < 0.2 * s0q and not (L2q != Lq)[farq].any(),
          f"(wedge {w0q:.3f} -> {w2q:.3f} mm2, skin in the opening {s0q:.3f} -> {s2q:.3f} mm2, far changes {int((L2q != Lq)[farq].sum())})")
    print(f"selftest_spec: {N_OK} passed, {N_BAD} failed")
    return 1 if N_BAD else 0


if __name__ == "__main__":
    sys.exit(main())
