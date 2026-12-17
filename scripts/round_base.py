"""Round display base (disc) with raised letters curved round the front edge and a locating pocket for the feet.
Owner 2026-12-17 (kick girl): "the need round base as in reference image".  Smallest disc that holds hand + feet.
usage: round_base.py FIGURE.npz OUT_DIR --text "..." [--height 15] [--ink 7.5] [--rim 3.5] [--name NAME]
writes NAME-U1.3mf (black + white paint), NAME.json, assembled.npz (figure offset fig_off); then scripts/a1_base_project.py for the A1."""
import argparse, json, sys
from pathlib import Path
import numpy as np, manifold3d as m3, cv2
R = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / "scripts")]
from pipeline import basekit as BK
import meshops
a = argparse.ArgumentParser(); a.add_argument("figure"); a.add_argument("out"); a.add_argument("--text", required=True); a.add_argument("--height", type=float, default=15)
a.add_argument("--ink", type=float, default=7.5); a.add_argument("--rim", type=float, default=3.5); a.add_argument("--name", default="round-base"); a = a.parse_args()
H, RAISE, POCKET, CLEAR, BEV = a.height, .85, 1.0, .8, 1.0; out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
g = np.load(a.figure); V, F = g["v"].astype(float), g["f"].astype(np.int64); fit = BK.measure_fit(V, F, low_mm=10)
pts = np.vstack([np.array(q) for q in fit["feet4"]]).astype(np.float32); (cx, cy), r = cv2.minEnclosingCircle(pts); Rd = np.ceil((r + CLEAR + a.rim) * 2) / 2
n = 360; disc = m3.Manifold.batch_hull([m3.Manifold.cylinder(H - 2 * BEV, Rd, Rd, n).translate([0, 0, BEV]), m3.Manifold.cylinder(H, Rd - BEV, Rd - BEV, n)])
feet = m3.CrossSection([np.array(q, float) for q in fit["feet1p5"]], m3.FillRule.NonZero).offset(CLEAR, m3.JoinType.Round).translate([-cx, -cy])
disc = disc - feet.extrude(POCKET + 1).translate([0, 0, H - POCKET])
P, _ = BK.line_polygons(a.text); q = np.vstack(P); k = a.ink / np.ptp(q[:, 1]); cs = m3.CrossSection([np.ascontiguousarray(p) for p in P], m3.FillRule.EvenOdd).translate([-(q[:, 0].min() + q[:, 0].max()) / 2, -(q[:, 1].min() + q[:, 1].max()) / 2]).scale([k, k])
stroke = BK.min_stroke_mm(cs); w = np.ptp(q[:, 0]) * k; DEEP = 1.0
t = cs.extrude(DEEP + RAISE).refine_to_length(1.0)
def wrap(p):                                                    # flat text (x along, y up, z out) -> round the front (-y) of the disc
    p = np.asarray(p); th = p[:, 0] / Rd; rr = Rd - DEEP + p[:, 2]; return np.c_[rr * np.sin(th), -rr * np.cos(th), p[:, 1] + H / 2]
t = t.warp_batch(wrap); assert t.volume() > 0
a0, a1 = disc.as_original(), t.as_original(); u = a0 + a1      # letters reach 1 mm into the disc: no touching faces (t - disc gave 77 doubled edges)
Vb, Fb, Lb = BK._mesh(u, ids={a0.original_id(): 0, a1.original_id(): 1}); chk = {"faces": len(Fb), "open_edges": int(meshops.open_edge_count(Fb, len(Vb))), "bodies": int(meshops.body_count(Fb, len(Vb))), "size_mm": np.ptp(Vb, 0).round(2).tolist()}
off = [-cx, -cy, H - POCKET - V[:, 2].min()]; T = V[F]; v6 = np.einsum("ij,ij->i", T[:, 0], np.cross(T[:, 1], T[:, 2])); com = ((T.sum(1) / 4) * v6[:, None]).sum(0) / v6.sum() + off
tip = float(np.degrees(np.arctan((Rd - np.hypot(*com[:2])) / com[2])))
info = {"text": a.text, "diameter_mm": float(2 * Rd), "height_mm": H, "text_mm": [round(float(w), 1), a.ink], "text_arc_deg": round(float(np.degrees(w / Rd)), 1), "min_stroke_mm": stroke, "raise_mm": RAISE, "pocket_mm": POCKET, "figure_offset_mm": np.round(off, 2).tolist(), "centre_of_mass": com.round(1).tolist(), "tips_at_deg_worst": round(tip, 1), "check": chk, "colours": ["#0E0E10", "#FFFFFF"]}
info["readback"] = BK.write_3mf(out / f"{a.name}-U1.3mf", {"base": (Vb, Fb, Lb), "plaque": None, "info": info, "offsets": [(135., 135.)]}, name=a.name)
info["ok"] = chk["open_edges"] == 0 and chk["bodies"] == 1 and info["readback"]["ok"] and stroke >= BK.MIN_STROKE_MM
(out / f"{a.name}.json").write_text(json.dumps(info, indent=1)); np.savez(out / "assembled.npz", bv=Vb, bf=Fb, bl=Lb, fig_off=np.array(off)); print(json.dumps(info))
sys.exit(0 if info["ok"] else 1)
