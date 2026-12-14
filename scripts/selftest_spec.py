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
    print(f"selftest_spec: {N_OK} passed, {N_BAD} failed")
    return 1 if N_BAD else 0


if __name__ == "__main__":
    sys.exit(main())
