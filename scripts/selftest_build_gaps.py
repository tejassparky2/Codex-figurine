"""Group `gaps` of selftest_build.py: what the first live export (family 70th parts, 2026-12-02) showed was missing.
Run it through `python scripts/selftest_build.py gaps`."""
from __future__ import annotations

import json

import numpy as np

import selftest_build as T
from selftest_build import HERE, JOB, check, column, run, sphere


def test_gaps(tmp):
    print("gaps")
    from pipeline import model as MD
    from pipeline import parts as PT
    (tmp / "JOB.yaml").write_text(JOB)
    # 1 + 2: an exported part is re-centred on the plate, and a head with a pause swap shows only its first spool
    V, F = column(30.0, 24.0, 96, 120)
    V = V + np.array([40.0, -25.0, 0.0])                              # the part is NOT at the model origin
    L = np.clip((V[F].mean(1)[:, 2] / 4.0).astype(int), 0, 5).astype(np.int16)
    np.savez(tmp / "stack.npz", v=V, f=F, l=L, cap=V[F].mean(1)[:, 2] < 0.01)
    rc, out = run(HERE / "kit.py", "export", tmp / "JOB.yaml", tmp / "out", tmp / "stack.npz", "--no-gate")
    three = tmp / "out" / "selftest-stack-U1.3mf"
    m = MD.load(three)
    check("exported 3MF loads back in MODEL mm (placement sidecar)", rc == 0 and np.abs(m.V - V).max() < 1e-3,
          f"offset {json.loads((tmp / 'out' / 'selftest-stack-U1.3mf.placement.json').read_text())['offset']}")
    check("a file with pause swaps loads with its FINISH colours (6), slots verified",
          len(m.hexes) == 6 and np.array_equal(m.L, L) and len(MD.load(three, as_printed=True).hexes) == 4)
    fixture = {"job": "t", "palette": {"red": "#BB1D11"}, "fixtures": [
        {"id": "top-band", "at": [70.0, -25.0, 18.0], "radius": 1.5, "view_dir": [-1, 0, 0],
         "expect": {"kind": "colour", "colour": "red"}}]}
    (tmp / "circles.json").write_text(json.dumps(fixture))
    rc, out = run(HERE / "circles.py", "check", three, "--circles", tmp / "circles.json")
    check("circles.py check: a model-space fixture is found on the exported, swapped part", rc == 0 and "ABSENT" not in out,
          out.strip().splitlines()[-1][:80])
    fin = tmp / "out" / "selftest-stack-U1.3mf.finish.npy"
    bad = np.load(fin)
    bad[:50] = (bad[:50] + 1) % 6
    np.save(fin, bad)
    try:
        MD.load(three)
        msg = "no error"
    except ValueError as e:
        msg = str(e)
    check("finish labels that do not reproduce the painted slots are refused", "do not reproduce" in msg)
    # 3: a shell lying on a neighbour's surface
    Vs, Fs = sphere(20.0, 64, (1.6, 1, 1))
    cen = Vs[Fs].mean(1)
    parts, rep = PT.split(Vs, Fs, (cen[:, 2] > 0).astype(int), (cen[:, 0] > 3).astype(int), ["a", "b"], log=lambda *_: None)
    a, b = dict(parts[0]), parts[1]
    real = np.flatnonzero(~b["cap"])[:300]
    a["v"] = np.vstack([parts[0]["v"], b["v"]])
    a["f"] = np.vstack([parts[0]["f"], b["f"][real] + len(parts[0]["v"])])
    for k in ("l", "cap", "src"):
        a[k] = np.r_[parts[0][k], b[k][real]]
    out_parts, dropped = PT.drop_shells_on_neighbours([a, b], log=lambda *_: None)
    check("a loose shell lying on the NEIGHBOUR's surface is detected and dropped",
          dropped == 300 and PT.check_part(out_parts[0])["bodies"] == 1)
    # 4: micro edges left by exact cuts -> degenerate triangles after a slicer's weld
    p = dict(parts[1])
    Vp, Fp = np.round(p["v"].astype(float), 4), p["f"].astype(np.int64)
    f0 = int(np.flatnonzero(~p["cap"])[10])
    va, vb = Fp[f0, 0], Fp[f0, 1]
    nb = np.flatnonzero(((Fp == va).any(1)) & ((Fp == vb).any(1)))      # the two faces on edge va-vb
    mid = len(Vp)
    Vp = np.vstack([Vp, Vp[va] + 2e-5])                               # a vertex 0.02 um from va on that edge
    newf, keep = [], np.ones(len(Fp), bool)
    for f in nb:
        tri = Fp[f].tolist()
        i = tri.index(va)
        tri = tri[i:] + tri[:i]                                       # va first
        vc = tri[2] if tri[1] == vb else tri[1]
        newf += [[va, mid, vc], [mid, vb, vc]] if tri[1] == vb else [[va, vc, mid], [mid, vc, vb]]
        keep[f] = False
    p["v"], p["f"] = Vp, np.vstack([Fp[keep], np.array(newf)]).astype(np.int32)
    for k in ("l", "cap", "src"):
        p[k] = np.r_[p[k][keep], np.repeat(p[k][nb], 2)]
    r0 = PT.check_part(p)
    q, crep = PT.clean_part(p, log=lambda *_: None)
    r1 = PT.check_part(q)
    check("a micro edge fails the weld post-check; clean_part collapses it and the part passes",
          not r0["ok"] and r0["after_weld"]["degenerate_faces"] > 0 and crep.get("applied") and r1["ok"]
          and len(q["l"]) == len(q["f"]), f"{r0['after_weld']} -> {r1['after_weld']}")
    # 5: a designed band is not a paint leak when it is declared
    Vc, Fc = column(15.0, 40.0, 96, 160)
    Vc = Vc + np.array([10.0, 5.0, 0.0])
    zc = Vc[Fc].mean(1)[:, 2]
    Lc = (((zc > 10) & (zc < 20)) | ((zc > 30) & (zc < 33))).astype(np.int16)
    np.savez(tmp / "band.npz", v=Vc, f=Fc, l=Lc)
    run(HERE / "export_paint.py", tmp / "band.npz", tmp / "band.3mf", "--palette", "#E6BAA8,#0E0E10", "--tilt-x", "0", "--no-gate")
    rc0, out0 = run(HERE / "print_gate.py", tmp / "band.3mf", "--tilt-x", "0")
    (tmp / "declared.json").write_text(json.dumps({"designed": [{"id": "stripe", "zone": [-10, 30, -15, 25, 21, 40]}]}))
    rc1, out1 = run(HERE / "print_gate.py", tmp / "band.3mf", "--tilt-x", "0", "--declared", tmp / "declared.json")
    check("print_gate: an undeclared stripe is a likely leak; declared (model mm) it is not",
          "likely paint leaks" in out0 and "likely paint leaks" not in out1)
    # 6: soles of a split part
    Vd, Fd = sphere(20.0, 96, (1.6, 1, 1))
    Vd = Vd.copy()
    Vd[:, 2] = np.where(Vd[:, 2] < 0, Vd[:, 2] * 0.15, Vd[:, 2])
    Vd[:, 2] -= Vd[:, 2].min()
    cd = Vd[Fd].mean(1)
    np.savez(tmp / "dome.npz", v=Vd, f=Fd, l=np.zeros(len(Fd), np.int16))
    np.save(tmp / "person.npy", (cd[:, 0] > 0).astype(int))
    args = [HERE / "kit.py", "split", tmp / "JOB.yaml", tmp / "dome.npz", tmp / "p", "--person", tmp / "person.npy", "--names", "a,b"]
    rc0, out0 = run(*args)
    rc1, out1 = run(*args, "--soles")
    rep = json.loads((tmp / "p" / "parts_report.json").read_text())
    check("split: curved soles FAIL the part; --soles plane-cuts first and every part is re-measured >= 80 %",
          rc0 == 1 and "soles:" in out0 and rc1 == 0 and all(r["sole"]["contact_share"] >= 0.8 for r in rep["parts"]),
          ", ".join(f"{r['name']} {r['sole']['contact_share']:.0%}" for r in rep["parts"]))


T.GROUPS["gaps"] = test_gaps
