#!/usr/bin/env python3
"""Offline checks for the 2026-12-02 consolidation: one implementation per duplicate, and the
legacy stubs.  No keys, no network, no customer data.

    python scripts/selftest_consolidate.py

Each shared function is compared with a small REFERENCE copy of the code it replaced, kept in
this file, so a later change to meshops / paintcodes that alters an old tool's result fails here.
"""
from __future__ import annotations

import importlib
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import meshops  # noqa: E402
import meshutil  # noqa: E402
import paintcodes  # noqa: E402

RESULTS = []
LEGACY = ["figurine2", "quantize", "smooth_labels", "clean_regions", "transfer_color", "segment_paint_3mf",
          "split_painted_3mf", "colorgroup_to_painted", "recolor_slots", "rescue_feature", "paint_exact",
          "confine_slot_z", "repair_3mf", "insert_m600"]


def check(name, cond, detail=""):
    RESULTS.append(bool(cond))
    print(f"  [{'PASS' if cond else 'FAIL'}] {name}" + (f"  ({detail})" if detail else ""))


def load(path):
    with np.load(path) as z:                                   # closed at once: Windows cannot delete an open file
        return {k: z[k] for k in z.files}


def run(*args):
    r = subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


# ---------------------------------------------------------------- fixtures
def box(n=6, size=10.0):
    """A closed box, n x n quads per side, as a welded mesh centred on the origin, outward winding."""
    g = np.linspace(-size / 2, size / 2, n + 1)
    V, F = [], []
    for axis in range(3):
        for sgn in (-1.0, 1.0):
            a, b = np.meshgrid(g, g, indexing="ij")
            P = np.zeros((n + 1, n + 1, 3))
            u, w = [(1, 2), (2, 0), (0, 1)][axis]
            P[..., axis] = sgn * size / 2
            P[..., u], P[..., w] = a, b
            base = sum(len(x) for x in V)
            V.append(P.reshape(-1, 3))
            idx = np.arange((n + 1) ** 2).reshape(n + 1, n + 1) + base
            q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
            t = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]
            F.append(t if sgn > 0 else t[:, ::-1])
    V, F = np.vstack(V), np.vstack(F)
    Vw, Fw, _, _ = meshops.weld(V, F, 6)
    return Vw, Fw


def soup(V, F):
    """Per-face vertex duplicates, as a 3MF or an unwelded GLB stores them."""
    return V[F].reshape(-1, 3).copy(), np.arange(len(F) * 3).reshape(-1, 3)


# ---------------------------------------------------------------- references (the code that was replaced)
def ref_weld(vertices, faces, decimals=5):
    _u, idx, inv = np.unique(np.round(vertices, decimals), axis=0, return_index=True, return_inverse=True)
    inv = np.asarray(inv).ravel()
    return vertices[idx], inv[faces], inv


def ref_topology(wv, wf):
    es = np.sort(np.vstack([wf[:, [0, 1]], wf[:, [1, 2]], wf[:, [2, 0]]]), axis=1)
    _u, counts = np.unique(es, axis=0, return_counts=True)
    parent = np.arange(len(wv))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for a, b in es:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
    return int((counts == 1).sum()), int((counts > 2).sum()), len({find(v) for v in np.unique(wf)})


def ref_pairs(faces):
    m = faces.shape[0]
    e = np.sort(np.vstack([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), axis=1)
    fid = np.tile(np.arange(m, dtype=np.int64), 3)
    order = np.lexsort((e[:, 1], e[:, 0]))
    e, fid = e[order], fid[order]
    idx = np.flatnonzero(np.all(e[1:] == e[:-1], axis=1))
    return np.stack([fid[idx], fid[idx + 1]], axis=1)


def ref_orca_decode(code, NS=8):
    nib = [int(ch, 16) for ch in reversed(code)]
    pos = [0]
    w = np.zeros(NS)

    def node(weight):
        c = nib[pos[0]]
        pos[0] += 1
        split = c & 3
        if split == 0:
            st = c >> 2
            if st == 3:
                st = nib[pos[0]] + 3
                pos[0] += 1
            w[min(st, NS - 1)] += weight
        else:
            for _ in range(split + 1):
                node(weight / (split + 1))
    if code:
        node(1.0)
    else:
        w[0] = 1.0
    return w


def random_code(rng, depth=0):
    """A valid TriangleSelector string (written so that reading it in reverse walks the tree)."""
    def node(d):
        if d < 3 and rng.random() < 0.45:
            n = int(rng.integers(1, 4))
            out = [n | (int(rng.integers(0, 4)) << 2)]
            for _ in range(n + 1):
                out += node(d + 1)
            return out
        st = int(rng.integers(0, 12))
        return [st << 2] if st < 3 else [3 << 2, st - 3]
    return "".join("%X" % x for x in reversed(node(depth)))


# ---------------------------------------------------------------- tests
def test_mesh():
    print("mesh primitives (meshops is the one implementation)")
    rng = np.random.default_rng(3)
    V, F = box()
    Vs, Fs = soup(V, F)
    Vs = Vs + rng.normal(0, 2e-7, Vs.shape)                    # noise far under the weld tolerance
    a = meshops.weld(Vs, Fs, 5)
    b = ref_weld(Vs, Fs, 5)
    check("weld == the np.unique reference (vertices, faces, inverse)",
          np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1]) and np.array_equal(a[2], b[2]),
          f"{len(Vs)} -> {len(a[0])} vertices")
    m = meshutil.weld(Vs, Fs)
    check("meshutil.weld delegates and returns the same", np.array_equal(m[0], b[0]) and np.array_equal(m[1], b[1]))
    rep = meshutil.topology_report(Vs, Fs)
    check("meshutil.topology_report on a closed soup: watertight, 1 body",
          rep == {"open_edges": 0, "non_manifold_edges": 0, "body_count": 1, "is_watertight": True,
                  "welded_vertices": len(V)}, str(rep))
    # a defective mesh: one face removed, one face added on an existing edge, plus a second body
    Fd = np.r_[F[1:], [[F[5, 0], F[5, 1], F[40, 2]]], F[:0]]
    V2 = np.r_[V, V + 30.0]
    Fd2 = np.r_[Fd, F + len(V)]
    t = meshops.topology(Fd2, len(V2))
    r = ref_topology(V2, Fd2)
    check("topology (open, non-manifold, bodies) == reference on a defective two-body mesh",
          (t["open_edges"], t["non_manifold_edges"], t["bodies"]) == r, f"{t} vs {r}")
    rep = meshutil.topology_report(V2, Fd2)
    check("meshutil.topology_report gives the same numbers",
          (rep["open_edges"], rep["non_manifold_edges"], rep["body_count"]) == r and not rep["is_watertight"])
    check("meshutil.body_count ignores unused vertices", meshutil.body_count(len(V2) + 5, np.r_[F, F + len(V)]) == 2
          and meshutil.body_count(4, np.zeros((0, 3), np.int64)) == 0)
    check("meshutil.face_adjacency == reference (non-manifold edges included)",
          np.array_equal(meshutil.face_adjacency(Fd2), ref_pairs(Fd2)), f"{len(ref_pairs(Fd2))} pairs")
    n, ar = meshops.face_normals_areas(V, F)
    check("meshutil.face_normals / face_areas == meshops", np.allclose(meshutil.face_normals(V, F), n)
          and np.allclose(meshutil.face_areas(V, F), ar) and abs(ar.sum() - 600.0) < 1e-9)
    import print_gate
    pa, pb = print_gate.face_adjacency(F, len(V))
    ma, mb, _ = meshops.face_adjacency(F, len(V))
    check("print_gate.face_adjacency delegates", np.array_equal(pa, ma) and np.array_equal(pb, mb) and len(pa) == len(F) * 3 // 2)
    import glb_check
    from pipeline import intake as IN
    C = rng.random((len(Vs), 3))
    g = glb_check.weld(Vs, Fs, C)
    i = IN.weld(Vs, Fs, C)
    check("glb_check.weld and pipeline.intake.weld give one result",
          all(np.array_equal(x, y) for x, y in zip(g[:3], i[:3])) and g[3] == i[3] == 0 and len(g[0]) == len(V))


def test_repair():
    print("repair + orient (meshops.close_pinholes / orient_outward, scripts/mesh_fix.py)")
    rng = np.random.default_rng(5)
    V, F = box(8)
    holes = np.r_[F[3:60], F[62:200], F[203:]]                 # three separate holes
    F2, rep = meshops.close_pinholes(V, holes)
    check("close_pinholes closes three holes", rep["before"]["open_edges"] > 0 and rep["after"] ==
          {"open_edges": 0, "non_manifold_edges": 0, "bodies": 1}, f"{rep['before']} -> {rep['after']}, +{rep['fill_faces']}")
    nm = np.r_[F, [[F[10, 0], F[10, 1], F[300, 2]]]]           # a fin on an existing edge
    F3, rep = meshops.close_pinholes(V, nm)
    check("close_pinholes removes a non-manifold fin and re-closes", rep["before"]["non_manifold_edges"] > 0
          and rep["after"]["open_edges"] == 0 and rep["after"]["non_manifold_edges"] == 0, str(rep["after"]))
    flipped = F.copy()
    k = rng.choice(len(F), 60, replace=False)
    flipped[k] = flipped[k][:, ::-1]
    Fo, rep = meshops.orient_outward(V, flipped)

    def vol(V_, F_):
        P = V_[F_]
        return float(np.einsum("ij,ij->i", P[:, 0], np.cross(P[:, 1], P[:, 2])).sum() / 6)

    def consistent(F_):
        he = np.concatenate([F_[:, [0, 1]], F_[:, [1, 2]], F_[:, [2, 0]]])
        key = he[:, 0] * (he.max() + 1) + he[:, 1]
        return len(np.unique(key)) == len(key)                 # every directed edge once
    check("orient_outward: 60 flipped faces repaired, volume 1000 mm3", consistent(Fo) and abs(vol(V, Fo) - 1000) < 1e-6
          and rep["flipped"] == 60 and rep["non_orientable"] == 0, f"flipped {rep['flipped']}, volume {vol(V, Fo):.1f}")
    V2 = np.r_[V, V * 0.5 + 40.0]
    two = np.r_[F, (F + len(V))[:, ::-1]]                       # the second body is inside out
    Fo, rep = meshops.orient_outward(V2, two)
    check("orient_outward turns an inside-out second body", consistent(Fo) and abs(vol(V2, Fo) - 1125) < 1e-6
          and rep["bodies"] == 2, f"volume {vol(V2, Fo):.1f}")
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        Vs, Fs = soup(V, flipped[3:])
        np.savez(td / "in.npz", v=Vs, f=Fs, c=np.repeat(rng.random((len(Fs), 1, 3)), 3, 1).reshape(-1, 3))
        rc, out = run(HERE / "mesh_fix.py", td / "in.npz", td / "out.npz")
        z = load(td / "out.npz") if rc == 0 else None
        check("mesh_fix.py: a holed, flipped triangle soup -> closed, outward, colours kept",
              rc == 0 and meshops.topology(z["f"], len(z["v"]))["open_edges"] == 0 and len(z["c"]) == len(z["v"])
              and abs(vol(z["v"], z["f"]) - 1000) < 1e-6,
              (f"volume {vol(z['v'], z['f']):.3f}, " if rc == 0 else "") + out.strip().splitlines()[-1][:60])
        np.savez(td / "open.npz", v=V[:, :], f=F[:100])
        rc, out = run(HERE / "mesh_fix.py", td / "open.npz", td / "o2.npz", "--no-close")
        check("mesh_fix.py exits 1 when the mesh is still open", rc == 1 and "FAIL" in out)


def test_paint():
    print("paint_color decoding (paintcodes is the one implementation)")
    import mesh3mf
    import orca_paint_decode as OPD
    rng = np.random.default_rng(11)
    codes = [random_code(rng) for _ in range(400)] + ["", "4", "8", "0C", "1C", "2C", "88880C8", "5C"]
    bad = [c for c in codes if not np.allclose(OPD.weights(c), ref_orca_decode(c))]
    check("orca_paint_decode.weights == the decoder it used to carry, on 408 codes (trees included)",
          not bad, f"{sum(len(c) > 2 for c in codes)} subdivided; first mismatch {bad[:1]}")
    slot, share = paintcodes.face_slots(list(mesh3mf.PAINT_CODES[:8]))
    check("mesh3mf.PAINT_CODES decode to slots 1..8, whole face", list(slot) == list(range(1, 9)) and np.allclose(share, 1))
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        V, F = box(4)
        paint = [mesh3mf.PAINT_CODES[i % 4] for i in range(len(F))]
        paint[0] = "88880C8"                                    # a brush-split triangle, by hand: 4 children
        mesh3mf.write_bambu_project(td / "p.3mf", [(V + 5.0, F, paint)], ["#111111", "#EEEEEE", "#BB1D11", "#2244AA"])
        rc, out = run(HERE / "orca_paint_decode.py", td / "p.3mf", td / "w.npz")
        z = load(td / "w.npz") if rc == 0 else None
        check("orca_paint_decode.py CLI: weights, split flag and faces from a written project",
              rc == 0 and z["w"].shape == (len(F), 8) and bool(z["split"][0]) and int(z["split"].sum()) == 1
              and np.allclose(z["w"].sum(1), 1) and list(z["w"][1:9].argmax(1)) == [2, 3, 4, 1, 2, 3, 4, 1],
              out.strip().splitlines()[0][:80])
        # attributes in another order (Orca: paint_supports before / after v1..v3): every face must still decode
        import re as _re
        import zipfile as _zf
        zin = _zf.ZipFile(td / "p.3mf")
        with _zf.ZipFile(td / "q.3mf", "w") as zout:
            for n in zin.namelist():
                b = zin.read(n)
                if n.startswith("3D/Objects/"):
                    txt = b.decode()
                    k = [0]

                    def _swap(m):
                        k[0] += 1
                        a = dict(_re.findall(r'(\w+)="([^"]*)"', m.group(1)))
                        if k[0] % 2:
                            return (f'<triangle paint_supports="4" v1="{a["v1"]}" v2="{a["v2"]}" v3="{a["v3"]}"'
                                    + (f' paint_color="{a["paint_color"]}"' if "paint_color" in a else "") + "/>")
                        return (f'<triangle paint_color="{a.get("paint_color", "")}" v3="{a["v3"]}" v1="{a["v1"]}"'
                                f' v2="{a["v2"]}" paint_supports="8"/>')
                    b = _re.sub(r'<triangle\s([^>]*?)/>', _swap, txt).encode()
                zout.writestr(n, b)
        zin.close()
        v2_, f2_, w2_, sp2_, _ = OPD.decode_3mf(td / "q.3mf")
        check("orca_paint_decode reads triangles whatever the attribute order (paint_supports first or last)",
              z is not None and len(f2_) == len(F) and np.array_equal(f2_, z["f"]) and np.allclose(w2_, z["w"]),
              f"{len(f2_)} of {len(F)} faces")


def test_decal():
    print("decal_refine (scripts/decal_refine.py is the one copy)")
    V, F = box(4)
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        ppm, X0, Z1 = 40.0, -5.0, 5.0
        n = int(10 * ppm)
        col, row = np.meshgrid(np.arange(n), np.arange(n))
        x, z = X0 + (col + 0.5) / ppm, Z1 - (row + 0.5) / ppm
        front = np.flatnonzero(np.abs(V[F][:, :, 1].max(1) + 5.0) < 1e-9)       # faces on y = -5 (seen along +y)
        ids = -np.ones((n, n), np.int64)
        for fi in front:
            P = V[F[fi]][:, [0, 2]]
            d = (P[1, 0] - P[0, 0]) * (P[2, 1] - P[0, 1]) - (P[2, 0] - P[0, 0]) * (P[1, 1] - P[0, 1])
            w0 = ((P[1, 0] - x) * (P[2, 1] - z) - (P[2, 0] - x) * (P[1, 1] - z)) / d
            w1 = ((P[2, 0] - x) * (P[0, 1] - z) - (P[0, 0] - x) * (P[2, 1] - z)) / d
            ids[(w0 >= 0) & (w1 >= 0) & (w0 + w1 <= 1)] = fi
        cls = np.where((x - 0.3) ** 2 + (z + 0.2) ** 2 < 2.0 ** 2, 1, -1)
        np.save(td / "cls.npy", cls)
        np.save(td / "ids.npy", ids)
        np.savez(td / "m.npz", v=V, f=F, l=np.zeros(len(F), np.uint8))
        rc, out = run(HERE / "decal_refine.py", td / "m.npz", td / "cls.npy", td / "ids.npy", td / "o.npz",
                      "--cam", X0, Z1, ppm, "--win", -4, 4, -4, 4, "--levels", 5)
        ok = rc == 0
        if ok:
            o = load(td / "o.npz")
            ar = meshops.face_areas(o["v"], o["f"])
            a1 = float(ar[o["l"] == 1].sum())
            cen = o["v"][o["f"]].mean(1)[o["l"] == 1]
            ok = (meshops.open_edge_count(o["f"], len(o["v"])) == 0 and abs(ar.sum() - 600) < 1e-6
                  and abs(a1 - np.pi * 4) / (np.pi * 4) < 0.05 and np.allclose(cen[:, 1], -5.0)
                  and np.array_equal(np.unique(o["parent"]), np.arange(len(F))))
            detail = f"disc {a1:.2f} mm2 vs {np.pi * 4:.2f}, {len(F)} -> {len(o['f'])} faces"
        else:
            detail = out.strip().splitlines()[-1][:100]
        check("a 2 mm disc painted at sub-triangle resolution: closed, area kept, within 5 %, front only", ok, detail)


def test_legacy():
    print("legacy stubs (scripts/legacy/, moved with git mv)")
    missing = [m for m in LEGACY if not (HERE / "legacy" / f"{m}.py").exists() or not (HERE / f"{m}.py").exists()]
    check("14 retired tools are in scripts/legacy/ and each has a stub at its old path", not missing, str(missing))
    big = [m for m in LEGACY if len((HERE / f"{m}.py").read_text().splitlines()) > 12]
    check("stubs are stubs (no logic left at the old path)", not big, str(big))
    names = {"quantize": None, "smooth_labels": "face_adjacency", "repair_3mf": "orient", "paint_exact": "main",
             "split_painted_3mf": "main", "recolor_slots": "main"}
    bad = []
    for m, attr in names.items():
        try:
            mod = importlib.import_module(m)
            if attr and not hasattr(mod, attr):
                bad.append(f"{m}.{attr}")
            if "legacy" in (mod.__doc__ or "")[:40]:
                bad.append(f"{m}: docstring is the stub's")
        except Exception as e:  # noqa: BLE001
            bad.append(f"{m}: {type(e).__name__} {e}")
    check("old imports still work through the stubs", not bad, str(bad))
    bad = []
    for m in LEGACY:
        if m == "quantize":
            continue                                           # a library, no command line
        rc, out = run(HERE / f"{m}.py", "--help")
        if rc != 0 or "usage" not in out.lower():
            bad.append(f"{m} rc={rc} {out.strip().splitlines()[-1][:60] if out.strip() else ''}")
    check("old commands still run through the stubs (--help on 13)", not bad, str(bad))
    left = [p.name for p in HERE.glob("*.py") if p.stem not in LEGACY and
            any(f"legacy/{p.stem}.py" == str(q.relative_to(HERE)).replace("\\", "/") for q in (HERE / "legacy").glob("*.py"))]
    check("no tool exists both live and in legacy", not left, str(left))


def main():
    test_mesh()
    test_repair()
    test_paint()
    test_decal()
    test_legacy()
    print(f"\n{sum(RESULTS)}/{len(RESULTS)} passed")
    return 0 if all(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
