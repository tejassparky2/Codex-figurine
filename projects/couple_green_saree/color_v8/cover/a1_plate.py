"""Both covers on ONE A1 plate (owner 2026-12-19: "give both in one a1 plate"): gold cuff = slot 1, white sleeve = slot 2,
printed one object after the other (print_sequence by object) so the A1 changes colour once, not every layer."""
import sys, numpy as np
sys.path.insert(0, "../../../../scripts"); import mesh3mf
objs = []
for n, code in (("SareeCouple-GoldCuffCover", ""), ("SareeCouple-WhiteSleeveCover", mesh3mf.PAINT_CODES[1])):
    t = mesh3mf.read_3mf(f"A1/{n}-in.3mf"); m = t.meshes[0]
    v = np.asarray(m.vertices, float); f = np.asarray(m.triangles)
    v = v - [v[:, 0].min(), v[:, 1].min(), v[:, 2].min()]; objs.append((v, f, [code] * len(f)))
off = [(0.0, 0.0), (objs[0][0][:, 0].max() + 25.0, 0.0)]
mesh3mf.write_bambu_project("A1/SareeCouple-Covers-in.3mf", objs, ["#D9A520", "#F4F4F2"], offsets=off, name="SareeCouple-Covers")
print("ok", [np.ptp(o[0], 0).round(1) for o in objs])
