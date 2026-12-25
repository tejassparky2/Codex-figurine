"""tag.py "Arjun" [OUT.3mf] : the name tag for the box, printed on the A1 (owner 2026-12-25 "Show me how option 2 comes"): black plate 90 x 34 x 1.6 mm, everything gold stands 0.6 mm on it = ONE colour change by height.
Logo from the website, name in Lora italic, "Made just for" in Plus Jakarta Sans.  Slots as on the wall sign: 1 Black, 3 gold.  Needs shapely, svgpathtools, uharfbuzz: PYTHONPATH=<dir with them>."""
import io, re, subprocess, sys, json, numpy as np, trimesh, uharfbuzz as hb; from pathlib import Path
from fontTools.ttLib import TTFont; from fontTools.varLib.instancer import instantiateVariableFont; from fontTools.pens.recordingPen import DecomposingRecordingPen
from shapely.geometry import Polygon, box; from shapely.ops import unary_union; from shapely import affinity as A, set_precision
D = Path(__file__).resolve().parent; SVG = Path("C:/Users/tejas/website/yourideas3d/public/brand/header-logo-gold.svg").read_text(encoding="utf8"); W, H, T, G, N = 90., 34., 1.6, .6, 12
_F = {}
def font(n, w):
    if (n, w) not in _F: f = instantiateVariableFont(TTFont(D / "fonts" / n), {"wght": w}); b = io.BytesIO(); f.save(b); _F[n, w] = (f, hb.Font(hb.Face(b.getvalue())))
    return _F[n, w]
def text(t, n, w, em):
    """outline of a line of text, base line at 0,0, kerned, mm"""
    f, h = font(n, w); gs = f.getGlyphSet(); order = f.getGlyphOrder(); u = f["head"].unitsPerEm; b = hb.Buffer(); b.add_str(t); b.guess_segment_properties(); hb.shape(h, b, {"kern": True}); x = 0; out = []
    for i, p in zip(b.glyph_infos, b.glyph_positions):
        pen = DecomposingRecordingPen(gs); gs[order[i.codepoint]].draw(pen); R = []; c = []
        for op, a in pen.value:
            if op == "moveTo": c = [a[0]]
            elif op == "lineTo": c.append(a[0])
            elif op == "qCurveTo":
                q = list(a); pts = []; s = c[-1]
                for k in range(len(q) - 1): e = q[k + 1] if k == len(q) - 2 else ((q[k][0] + q[k + 1][0]) / 2, (q[k][1] + q[k + 1][1]) / 2); pts.append((q[k], e))
                for m, e in pts: c += [tuple((1 - v) ** 2 * np.array(s) + 2 * v * (1 - v) * np.array(m) + v * v * np.array(e)) for v in np.linspace(0, 1, N + 1)[1:]]; s = e
            elif op in ("closePath", "endPath") and len(c) > 2: R.append(np.array(c, float))
        g = Polygon()
        for r in sorted(R, key=lambda r: -abs(np.sum(r[:, 0] * np.roll(r[:, 1], -1) - r[:, 1] * np.roll(r[:, 0], -1)))):      # nonzero winding: outer rings clockwise, holes the other way
            s = np.sum(r[:, 0] * np.roll(r[:, 1], -1) - r[:, 1] * np.roll(r[:, 0], -1)); q = Polygon(r).buffer(0); g = g.union(q) if s < 0 else g.difference(q)
        out.append(A.translate(g, x + p.x_offset, p.y_offset)); x += p.x_advance
    return A.scale(unary_union(out), em / u, em / u, origin=(0, 0))
def gold(name):
    """everything that is gold, plate centre 0,0"""
    P = [(c, Polygon([tuple(map(float, q.split(","))) for q in p.split()])) for c, p in re.findall(r'<polygon fill="([^"]+)" points="([^"]+)"', SVG)]; k = 18.6 / 119
    q = [A.scale(A.translate(p, -64.9, -63.5), k, -k, origin=(0, 0)) for c, p in P]; m = unary_union([g.buffer(-.21 if c != "#C9A96E" else -.11, join_style=2) for (c, _), g in zip(P, q)])      # every face of the Y stands alone, 0.3-0.45 mm black between: one gold still reads as the 3D logo
    x0 = -W / 2 + 8; m = A.translate(m, x0 + 121.8 * k / 2, 0)
    xt = x0 + 121.8 * k + 6.4; room = W / 2 - 6.5 - xt; s = text("Made just for", "PlusJakartaSans_wght.ttf", 800, 5.4); s = A.translate(s, xt - s.bounds[0], 6.1)
    t = text(name, "Lora-Italic_wght.ttf", 700, 10.); em = min(16.5, 10 * room / (t.bounds[2] - t.bounds[0])); t = A.scale(t, em / 10, em / 10, origin=(0, 0)); t = A.translate(t, xt - t.bounds[0], -8.4 + (16.5 - em) * .18)
    fr = box(-W / 2, -H / 2, W / 2, H / 2).buffer(-4.4).buffer(3.0); ring = fr.difference(fr.buffer(-.85)); return dict(mark=m, small=s, name=t, ring=ring), em
def slab(g, z0, z1):
    ms = []
    for q in getattr(g, "geoms", [g]):
        if q.area > .02: q = set_precision(q.simplify(.01), .001); ms += [m for r in getattr(q, "geoms", [q]) if r.area > .02 for m in [trimesh.creation.extrude_polygon(r, z1 - z0)]]
    m = trimesh.util.concatenate(ms); m.apply_translation((0, 0, z0)); return m
def main():
    name = sys.argv[1]; n = re.sub(r"[^A-Za-z0-9]+", "-", name).strip("-"); out = Path(sys.argv[2]) if len(sys.argv) > 2 else D / "orders" / f"NameTag-{n}-A1.3mf"; w = D / "w" / f"tag_{n}"; w.mkdir(parents=True, exist_ok=True); g, em = gold(name)
    for k, p in g.items(): thin = p.difference(p.buffer(-.2).buffer(.22)).area; print(f"{k}: {p.area:.1f} mm2, thinner than a 0.4 mm line {thin:.2f} mm2, box {[round(v, 1) for v in p.bounds]}")
    a = unary_union(list(g.values())); print("name letters em", round(em, 1), "mm; parts touch each other:", sum(x.area for x in g.values()) - a.area > .01); plate = box(-W / 2 + 3, -H / 2 + 3, W / 2 - 3, H / 2 - 3).buffer(3)
    for k, m in (("black", slab(plate, 0, T)), ("gold", slab(a, T, T + G))): np.savez(w / f"{k}.npz", v=m.vertices, f=m.faces); print(k, "closed" if m.is_watertight else "OPEN", round(m.volume, 1), "mm3")
    r = subprocess.run([sys.executable, "scripts/a1_volumes_project.py", "projects/coder_six_arms_order55/models/print_ready/Coder-Console-Screen-Bag-A1-v6.3mf", str(out), str(w / "s"), f"{(w / 'black.npz').relative_to(Path.cwd()).as_posix()}:1:1", f"{(w / 'gold.npz').relative_to(Path.cwd()).as_posix()}:3:1", "colour1=#0E0E10", "colour2=#4C2C21", "colour3=#EFC304", "colour4=#D7CAAB", "layer_height=0.2",
        "wall_loops=2", "sparse_infill_density=20%", "top_shell_layers=4", "bottom_shell_layers=3", "enable_support=0", "enable_prime_tower=0", "brim_type=no_brim", "top_surface_pattern=monotonicline", "wall_generator=arachne", "flush=" + ",".join("0" if i == j else "900" for i in range(4) for j in range(4))], capture_output=True, text=True, encoding="utf8", errors="replace", timeout=110); print((r.stdout + r.stderr)[-1400:])
if __name__ == "__main__": main()
