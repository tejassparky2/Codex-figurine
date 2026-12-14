"""selftest for scripts/qa_az (synthetic, offline, no GPU): a clean part passes; planted faults fail the right check.

Mesh: a UV sphere r = 10 mm (rings follow mesh edges, so a latitude boundary is perfectly smooth).
  clean      skin cap + black band 0.6 mm wide + white below  -> islands/thin/roughness/contacts PASS
  speck      one black face in the skin                         -> islands FAIL
  gap        the black band broken by a 0.16 mm skin gap      -> thin FAIL (skin strand across the band)
  thin band  a black band one row (0.16 mm) wide               -> thin FAIL (strand)
  contact    white touching skin, forbidden in the config      -> contacts FAIL
  zig-zag    the skin|black boundary alternates one row per column -> roughness FAIL
  regression a 1 mm2 patch changed vs the accepted clean part  -> regression FAIL (and clean vs clean PASS)
  report     qa_report.html + qa.json written (embree renders)
  protected  the speck on the npz 'protect' (designed) mask       -> islands WARN, not FAIL
  art        the art = our own render (PASS); a 2 mm patch painted over (FAIL)
  gcode      registration finds a 104 deg turn + plate move again (median < 0.05 mm)
usage: python scripts/selftest_qa_az.py      exit 0 = all pass
"""
import math
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))

from qa_az.core import Part, Palette  # noqa: E402
from qa_az import mesh_checks as MC  # noqa: E402
from qa_az.runner import load_config, run  # noqa: E402

PAL = Palette.parse("skin=#E6BAA8,black=#0E0E10,white=#FFFFFF")
NLAT, NLON, R = 200, 400, 10.0


def sphere():
    th = np.linspace(0, math.pi, NLAT + 1)[1:-1]            # ring polar angles
    ph = np.linspace(0, 2 * math.pi, NLON, endpoint=False)
    T, Ph = np.meshgrid(th, ph, indexing="ij")
    V = np.c_[R * np.sin(T).ravel() * np.cos(Ph).ravel(), R * np.sin(T).ravel() * np.sin(Ph).ravel(), R * np.cos(T).ravel()]
    V = np.vstack([[0, 0, R], V, [0, 0, -R]])
    top, bot = 0, len(V) - 1
    vid = lambda i, j: 1 + i * NLON + (j % NLON)
    F, row, col = [], [], []
    for j in range(NLON):                                    # top cap: row 0
        F.append([top, vid(0, j), vid(0, j + 1)]); row.append(0); col.append(j)
    for i in range(NLAT - 2):
        for j in range(NLON):
            a, b, c, d = vid(i, j), vid(i, j + 1), vid(i + 1, j), vid(i + 1, j + 1)
            F.append([a, c, b]); row.append(i + 1); col.append(j)
            F.append([b, c, d]); row.append(i + 1); col.append(j)
    for j in range(NLON):
        F.append([vid(NLAT - 2, j), bot, vid(NLAT - 2, j + 1)]); row.append(NLAT - 1); col.append(j)
    F = np.array(F)
    # outward winding
    C = V[F].mean(1); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    flip = (n * C).sum(1) < 0
    F[flip] = F[flip][:, [0, 2, 1]]
    return V, F, np.array(row), np.array(col)


def base_labels(row, band=(96, 100)):
    L = np.zeros(len(row), np.int64)                         # skin on top
    L[(row >= band[0]) & (row < band[1])] = 1                # black band (4 rows = 0.63 mm)
    L[row >= band[1]] = 2                                    # white below
    return L


def main():
    cfg = load_config()
    cfg["forbidden_contacts"] = [["white", "skin"]]
    V, F, row, col = sphere()
    rh = math.pi * R / NLAT
    ok = True

    def expect(name, P, check, want, kind_has=None, extra_cfg=None):
        nonlocal ok
        c = dict(cfg, **(extra_cfg or {}))
        fn = {"islands": MC.check_islands, "thin": MC.check_thin, "roughness": MC.check_roughness,
              "contacts": MC.check_contacts}[check]
        st, m, fs = fn(P, c)
        hit = [f for f in fs if (kind_has is None or kind_has in f.kind)]
        good = (st == want) if kind_has is None else (bool(hit) == (want != "PASS"))
        ok &= good
        print(f"{'ok  ' if good else 'FAIL'} {name:12s} {check:10s} -> {st} ({len(fs)} finding(s)"
              f"{', e.g. ' + fs[0].kind + ' %.3g' % fs[0].value if fs else ''})  want {want}")
        return fs

    L0 = base_labels(row)
    P = Part(V, F, L0, PAL, name="clean")
    print(f"sphere: {len(F)} faces, row height {rh:.3f} mm, band {4 * rh:.2f} mm")
    for chk in ("islands", "thin", "roughness", "contacts"):
        expect("clean", P, chk, "PASS")
    st, m, fs = MC.check_topology(P, cfg)
    ok &= st == "PASS"; print(f"{'ok  ' if st == 'PASS' else 'FAIL'} clean        topology   -> {st} {m}")

    L = L0.copy(); L[np.flatnonzero((row == 40) & (col == 7))[0]] = 1
    expect("speck", Part(V, F, L, PAL), "islands", "FAIL")

    L = L0.copy(); L[((row >= 96) & (row < 100)) & (col == 50)] = 0      # one column (0.157 mm) of skin through the band
    expect("gap", Part(V, F, L, PAL), "thin", "FAIL", kind_has="skin")

    L = L0.copy(); L[(row >= 96) & (row < 100)] = 0; L[row == 97] = 1   # one-row black band
    L[row >= 100] = 0; L[row >= 160] = 2
    expect("thin band", Part(V, F, L, PAL), "thin", "FAIL", kind_has="strand")

    L = L0.copy(); L[(row >= 96) & (row < 100) & (col >= 100) & (col < 140)] = 2
    expect("contact", Part(V, F, L, PAL), "contacts", "FAIL")

    L = L0.copy(); zz = (row == 96) & (col % 2 == 0); L[zz] = 0              # boundary jumps one row every column
    expect("zig-zag", Part(V, F, L, PAL), "roughness", "FAIL")

    # regression
    A = Part(V, F, L0, PAL)
    st, m, fs = MC.check_regression(Part(V, F, L0, PAL), cfg, A)
    good = st == "PASS"; ok &= good; print(f"{'ok  ' if good else 'FAIL'} same         regression -> {st} {m}")
    L = L0.copy(); L[(row >= 30) & (row < 37) & (col >= 0) & (col < 7)] = 1
    st, m, fs = MC.check_regression(Part(V, F, L, PAL), cfg, A)
    good = st == "FAIL"; ok &= good; print(f"{'ok  ' if good else 'FAIL'} patch        regression -> {st} {m}")

    # report end to end (embree renders, no GPU)
    with tempfile.TemporaryDirectory() as td:
        npz = Path(td) / "zig.npz"
        L = L0.copy(); L[np.flatnonzero((row == 40) & (col == 7))[0]] = 1
        np.savez(npz, v=V, f=F, l=L)
        res = run(str(npz), palette="skin=#E6BAA8,black=#0E0E10,white=#FFFFFF", cfg=cfg,
                  checks=["topology", "labels", "islands", "thin", "roughness", "contacts"], out=Path(td) / "out",
                  log=lambda *a: None)
        # the same speck on a designed-feature mask (npz 'protect'): islands only warns
        pr = np.zeros(len(F), bool); pr[(row >= 38) & (row <= 42) & (col >= 5) & (col <= 9)] = True
        np.savez(Path(td) / "prot.npz", v=V, f=F, l=L, protect=pr)
        rp = run(str(Path(td) / "prot.npz"), palette="skin=#E6BAA8,black=#0E0E10,white=#FFFFFF",
                 cfg=dict(cfg, protect_mode="warn"),
                 checks=["islands"], out=None, html=False, log=lambda *a: None)
        gp = rp["status"] != "FAIL" and rp.get("protect_demoted", 0) >= 1; ok &= gp
        print(f"{'ok  ' if gp else 'FAIL'} protected    islands    -> {rp['status']} "
              f"(demoted {rp.get('protect_demoted')})  want WARN")
        h = Path(td) / "out" / "qa_report.html"
        good = h.exists() and (Path(td) / "out" / "qa.json").exists() and res["status"] == "FAIL" and \
            h.stat().st_size > 20000
        ok &= good
        print(f"{'ok  ' if good else 'FAIL'} report       html {h.stat().st_size if h.exists() else 0} bytes, "
              f"status {res['status']}, top: {res['ranked'][0].check if res['ranked'] else None}")
    # art fidelity: the art = our own render of the clean part (PASS), then a 2 mm patch painted over (FAIL)
    import json
    from PIL import Image
    from qa_az.render import EmbreeIds, ortho
    from qa_az.view_checks import check_art
    with tempfile.TemporaryDirectory() as td:
        Pc = Part(V, F, L0, PAL)
        E = EmbreeIds(V, F)
        view = dict(d=[0, 1, 0], centre=[0, 0, 0], half_w=4.0, half_h=4.0, ppm=40)
        ids, fr = ortho(E, Pc, np.array(view["d"], float), view["centre"], 4.0, 4.0, 40)
        art = np.where(ids >= 0, L0[np.clip(ids, 0, None)], 255).astype(np.uint8)
        Image.fromarray(art).save(Path(td) / "art.png")
        (Path(td) / "art.json").write_text(json.dumps({"views": [dict(view, labels="art.png", features={
            "band": {"label": 1}})]}))
        st, m, fs = check_art(Pc, E, cfg, Path(td) / "art.json")
        good = st == "PASS"; ok &= good
        print(f"{'ok  ' if good else 'FAIL'} art same     art        -> {st} {m}")
        L = L0.copy(); cc = Pc.cent
        L[(np.abs(cc[:, 0]) < 1.0) & (np.abs(cc[:, 2] - 2.5) < 1.0) & (cc[:, 1] < 0)] = 1
        st, m, fs = check_art(Part(V, F, L, PAL), E, cfg, Path(td) / "art.json")
        good = st == "FAIL" and any("patch" in f.kind for f in fs); ok &= good
        print(f"{'ok  ' if good else 'FAIL'} art patch    art        -> {st} ({len(fs)} finding(s): "
              f"{[f.kind for f in fs][:3]})")
    # G-code registration: a leaning figure's visible paths, turned 104 deg about Z and moved on the plate (Orca does
    # this), must be found again (median distance < 0.05 mm)
    from scipy.spatial import cKDTree
    from qa_az.printcheck import _register_xy
    rng = np.random.default_rng(5)
    z = rng.uniform(0, 100, 200000); a = rng.uniform(0, 2 * np.pi, len(z))
    rad = 12 + 4 * np.sin(z / 9)
    G = np.c_[rad * np.cos(a) * 0.7 - 0.5 * z, rad * np.sin(a), z]           # an elliptic body leaning to -X
    th = np.radians(104); Rt = np.array([[np.cos(th), np.sin(th), 0], [-np.sin(th), np.cos(th), 0], [0, 0, 1]])
    Gp = (G - G.mean(0)) @ Rt + G.mean(0) + np.array([37.0, -21.0, 0])
    Qm = G[rng.choice(len(G), 30000, replace=False)]
    tree = cKDTree(Gp)
    Rz, sh = _register_xy(tree, Gp, Qm, lambda *x: None)
    d, _ = tree.query((Qm - Qm.mean(0)) @ Rz + Qm.mean(0) + sh)
    good = float(np.median(d)) < 0.05; ok &= good
    print(f"{'ok  ' if good else 'FAIL'} gcode register turned 104 deg + moved -> median {np.median(d):.4f} mm")
    print("ALL PASS" if ok else "SOME FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
