"""Test split into 3 fitted parts + hands (owner 2026-12-23: "will time reduce if we split to 2-3 perfect fit part?"): red body with all red rings + black lip | white bezel | dial with logo and letters.  -> one/t_*.npz"""
import io, contextlib, numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    from onepiece import *
g = .2
bez3 = (solid_bezel ^ ext(FOOT.offset(-g, m3.JoinType.Round, 2, 32), ZP - 1, 30)) + (ann(RLED + g, 1.342 * U, ZP, .052 * U) ^ ext(circ(1.4 * U), ZP - 1, 9)) - grown(0) * 0 if False else (solid_bezel ^ ext(FOOT.offset(-g, m3.JoinType.Round, 2, 32) + (circ(1.342 * U, n=900) - circ(RLED + g, n=900)), ZP - 1, 30))
body3 = union([body, r_in, r_b1 - lip1, r_b2, accent1]) - solid_bezel - lip1 - ext(circ(R0, n=900), ZP, ZD + .01)
wall3 = ann(R0, RB, ZP, ZD) - solid_bezel; body3 = body3 + wall3
well = circ(R0 - g, n=900); plate3 = ext(well, ZP, ZD) - boss
dial_b = ext(black2, ZD, ZD + HF) + ext(circ(7.9, n=128), ZD, ZD + HF) + (blade - ext(circ(200), ZD - 9, ZD)) - ext(circ(4.2, n=96), ZD - .3, 99)
dial_r = (logo1 - dial_b) + ext(posts, ZD, ZH) + boss - (dial_b - boss)
print("overlaps mm3", round((body3 ^ bez3).volume(), 2), round((body3 ^ plate3).volume(), 2), "pieces", len(body3.decompose()), len(bez3.decompose()), " cm3 body/bezel/dial", [round(x.volume() / 1000, 1) for x in (body3, bez3, plate3)])
print("bezel way in free:", all((bez3.translate((0, 0, d)) ^ body3).volume() < .05 for d in (.1, 1, 3, 6, 10, 16)), " dial way in free:", all(((plate3 + dial_r + dial_b).translate((0, 0, d)) ^ (body3 + lip1)).volume() < .05 for d in (.1, 2, 5, 9, 14)))
def sv(n, x, z0): q = x.to_mesh(); np.savez(f"{H}/one/t_{n}.npz", v=np.array(q.vert_properties[:, :3], float) - [0, 0, z0], f=np.array(q.tri_verts, np.int32))
sv("body", body3, Z0); sv("lip", lip1, Z0); sv("bezel", bez3, ZP); sv("dialw", plate3, ZP); sv("dialb", dial_b, ZP); sv("dialr", dial_r, ZP); hq = hands.rotate((0, 0, 0)); sv("hands", hq.translate((-10, -105, 0)), 0)
