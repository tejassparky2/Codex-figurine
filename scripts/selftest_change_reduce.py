"""selftest for change_reduce.py (no network, no slicer). Paint decoding, layer spans, the repaint plan, the byte-level
paint rewrite and, when a GL context exists, the whole run on a synthetic project:
  a base box (head 2) with a small box (head 3) sunk 0.05 mm into its top; the small box's bottom (a grid, inside the
  base) is painted head 4, the only head-4 paint anywhere -> head 4 prints on those layers for nothing. The tool must
  repaint exactly that grid to a head already printing there, add no head to any layer, and leave geometry and
  support paint untouched. A second run with one VISIBLE side face also painted head 4 must leave the grid alone
  (head 4 prints on that layer anyway)."""
import json
import sys
import tempfile
import zipfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import change_reduce as C  # noqa: E402
import mesh3mf  # noqa: E402

ok = 0


def check(c, msg):
    global ok
    if not c:
        raise SystemExit(f"FAIL {msg}")
    ok += 1
    print("ok", msg)


# 1 paint codes
check(C.decode_paint("") == (0,) and C.decode_paint("4") == (1,) and C.decode_paint("8") == (2,), "leaf codes 1, 2")
check(C.decode_paint("0C") == (3,) and C.decode_paint("1C") == (4,) and C.decode_paint("2C") == (5,), "leaf codes 3-5")
# a split triangle: 3 children (split=2 -> bits '01' after.. ) built by hand: root split 1 (2 children), side 0,
# child A state 2, child B state 3 -> bit stream (LSB first per field): split=1 [1,0], side=0 [0,0],
# A: split 0 [0,0] state 2 [0,1]; B: split 0 [0,0] state 3 [1,1] ext 0 [0,0,0,0]
bits = [1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 1, 0, 0, 0, 0]
nib = [sum(bits[4 * i + j] << j for j in range(4)) for i in range(4)]
code = "".join("%X" % n for n in reversed(nib))
check(C.decode_paint(code) == (2, 3), f"split triangle {code} -> states (2, 3)")


# 2 synthetic project
def box(x0, y0, z0, x1, y1, z1, n=1):
    """closed box, each side an n x n grid; returns V, F (outward)."""
    V, F = [], []

    def quad(o, u, v, flip):
        base = len(V)
        for i in range(n + 1):
            for j in range(n + 1):
                V.append(o + u * i / n + v * j / n)
        for i in range(n):
            for j in range(n):
                a, b, c, d = base + i * (n + 1) + j, base + (i + 1) * (n + 1) + j, base + (i + 1) * (n + 1) + j + 1, base + i * (n + 1) + j + 1
                F.extend([(a, b, c), (a, c, d)] if not flip else [(a, c, b), (a, d, c)])
    p0 = np.array([x0, y0, z0], float); dx, dy, dz = np.array([x1 - x0, 0, 0]), np.array([0, y1 - y0, 0]), np.array([0, 0, z1 - z0])
    quad(p0, dx, dy, True)            # bottom (-z)
    quad(p0 + dz, dx, dy, False)      # top
    quad(p0, dx, dz, False)           # -y
    quad(p0 + dy, dx, dz, True)       # +y
    quad(p0, dy, dz, True)            # -x
    quad(p0 + dx, dy, dz, False)      # +x
    return np.array(V), np.array(F)


Vb, Fb = box(0, 0, 0, 20, 20, 10, n=4)
Vs, Fs = box(8, 8, 9.95, 12, 12, 14, n=8)
V = np.vstack([Vb, Vs]); F = np.vstack([Fb, Fs + len(Vb)])
nb_, ns_ = len(Fb), len(Fs)
paint = ["8"] * nb_ + ["0C"] * ns_
grid = np.arange(nb_, nb_ + 128)                  # the small box's bottom = first side, 8 x 8 x 2 triangles
for i in grid:
    paint[i] = "1C"
# the bottom grid faces down: check orientation is as built
N, _ = C.face_normals(V, F)
check(np.allclose(N[grid, 2], -1), "small box bottom faces down")

with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    src = td / "t.3mf"
    mesh3mf.write_bambu_project(src, [(V, F, paint)], ["#EFC13A", "#E6BAA8", "#FFCC33", "#00B51B"], name="t", layer=0.16)
    # add a support blocker on one face to prove other attributes survive
    with zipfile.ZipFile(src) as z:
        names = z.namelist(); data = {n: z.read(n) for n in names}
    obj = next(n for n in names if n.startswith("3D/Objects/"))
    body = data[obj]
    first = body.find(b"<triangle ")
    end = body.find(b"/>", first)
    data[obj] = body[:end] + b' paint_supports="8"' + body[end:]
    cfg = json.loads(data["Metadata/project_settings.config"])
    cfg.setdefault("initial_layer_print_height", "0.16"); cfg.setdefault("top_shell_layers", "6")
    cfg.setdefault("bottom_shell_layers", "4"); cfg.setdefault("top_shell_thickness", "1")
    data["Metadata/project_settings.config"] = json.dumps(cfg).encode()
    with zipfile.ZipFile(src, "w", zipfile.ZIP_DEFLATED) as z:
        for n in names:
            z.writestr(n, data[n])
    D = C.load(src)
    check(len(D["F"]) == len(F) and (D["lab"][grid] == 4).all() and (D["lab"][:nb_] == 2).all(), "load: labels per head")
    tops, lh = C.layer_tops(D["cfg"], D["V"][:, 2].max())
    check(abs(lh - 0.16) < 1e-9 and abs(tops[0] - 0.16) < 1e-9, "layer tops from the settings")
    lo, hi, elo, ehi = C.spans(D["V"], D["F"], N, tops, 7, 4)
    k_grid = int(lo[grid[0]])
    check((ehi[grid] == np.minimum(hi[grid] + 4, len(tops) - 1)).all(), "down-facing faces extend up by the bottom shell")

    try:
        import moderngl
        moderngl.create_standalone_context().release()
        gl = True
    except Exception as e:  # noqa: BLE001
        gl = False
        print("skip GPU cases:", e)
    if gl:
        out = td / "o.3mf"; rj = td / "r.json"
        rc = C.main([str(src), "-o", str(out), "--json", str(rj), "--res", "1024", "--views", "40", "--ring", "12",
                     "--verify-views", "20"])
        R = json.loads(rj.read_text())
        check(rc == 0, "run exit 0")
        check(R["slots"]["hidden_only"] >= 1, f"head 4 found on hidden-only layers ({R['slots']['hidden_only']} slots)")
        check(R["repainted_faces"] == len(grid), f"exactly the hidden grid repainted ({R['repainted_faces']} faces)")
        E = C.load(out)
        check((E["lab"][grid] == 3).all(), "grid repainted to the head already printing there (small box, head 3)")
        check(np.array_equal(np.delete(E["lab"], grid), np.delete(D["lab"], grid)), "no other face changed")
        check(R["head_layer_slots_added"] == 0 and R["est_changes_after"] < R["est_changes_before"],
              f"no head added, changes {R['est_changes_before']} -> {R['est_changes_after']}")
        check(R["readback"]["geometry_identical"] and R["readback"]["only_planned"], "read back: geometry identical")
        with zipfile.ZipFile(out) as z:
            ob = z.read(obj)
            check(ob.count(b'paint_supports="8"') == 1, "support paint kept")
            check(all(z.read(n) == data[n] for n in names if n != obj), "every other zip entry byte-identical")
        check(R["verify"]["repainted_faces_winning_a_pixel"] == 0, "cross-check views: repainted faces never seen")
        # 3 a visible head-4 face on the same layer: the grid must stay
        # the two bottom rows of the small box's -y side (visible, z 9.95-10.96, covers the grid's shell span)
        side = [nb_ + 256 + (i * 8 + j) * 2 + t for i in range(8) for j in (0, 1) for t in (0, 1)]
        p2 = list(paint)
        for i in side:
            p2[i] = "1C"
        lo_s, hi_s = int(lo[side].min()), int(hi[side].max())
        src2 = td / "t2.3mf"
        mesh3mf.write_bambu_project(src2, [(V, F, p2)], ["#EFC13A", "#E6BAA8", "#FFCC33", "#00B51B"], name="t", layer=0.16)
        with zipfile.ZipFile(src2) as z:
            d2 = {n: z.read(n) for n in z.namelist()}
        d2["Metadata/project_settings.config"] = json.dumps(cfg).encode()
        with zipfile.ZipFile(src2, "w", zipfile.ZIP_DEFLATED) as z:
            for n, b in d2.items():
                z.writestr(n, b)
        rj2 = td / "r2.json"
        C.main([str(src2), "--report-only", "--json", str(rj2), "--res", "1024", "--views", "40", "--ring", "12"])
        R2 = json.loads(rj2.read_text())
        check(lo_s <= k_grid and hi_s >= int(ehi[grid].max()), f"visible head-4 strip spans the grid's shell span ({lo_s}-{hi_s})")
        check(R2["repainted_faces"] == 0, f"visible head 4 on those layers -> grid kept ({R2['repainted_faces']} repainted)")

print(f"selftest_change_reduce: {ok} checks passed")
