"""Black stand for the clock, the look of the approved picture (two rods with ball tips, clock leaning back 14 deg).  2 mirrored halves, printed flat on their outer side (strong, no supports), joined at 3 cross bars with square pins.
python stand.py -> one/stand.npz (plate), clock_on_stand.npz (picture) + checks"""
import numpy as np, manifold3d as m3, os
M, CS = m3.Manifold, m3.CrossSection; H = os.path.dirname(os.path.abspath(__file__)); U = 100 / 1.4975
TH = np.radians(14); A, B = 8.0, 9.0; HW = 33.4; TOP = 113.0; BACK = -15.34; ZF, ZR = 54.0 - (37.73 + BACK) * np.cos(np.radians(14)), -74.0      # BACK = back of the clock behind the dial plane (onepiece.Z0); the front hooks move with it
YB_ = 0; YB = 26.7; RB = 6.2; BAR = 8.0; PIN = 4.2
pt = lambda z, y: (z, y); zt = -(TOP - A / 2) * np.tan(TH)
def stroke(P, r=A / 2): return CS.batch_boolean([CS.batch_hull([CS.circle(r, 48).translate(p), CS.circle(r, 48).translate(q)]) for p, q in zip(P, P[1:])], m3.OpType.Add)
S = stroke([(ZF, YB - 3)] + [(ZF - 9 + 9 * np.cos(t), A / 2 + 9 - 9 * np.sin(t)) for t in np.linspace(0, np.pi / 2, 9)] + [(ZR, A / 2)]) + stroke([(0, A / 2), (zt, TOP)]) + stroke([(zt, TOP), (ZR, A / 2)])
S = S.offset(3, m3.JoinType.Round, 2, 48).offset(-3, m3.JoinType.Round, 2, 48)          # soft inner corners
S = S ^ CS.square((400, 400)).translate((-200, 0))                                        # flat underneath: stands firmly
def rod(S):      # rounded edges, 45 deg at the plate
    e = [(0, 1.2), (.3, .85), (.6, .55), (.9, .27), (1.3, 0)]; L = [M.extrude(S.offset(-o, m3.JoinType.Round, 2, 32), B - 2 * z).translate((0, 0, z)) for z, o in e]; return M.batch_boolean(L, m3.OpType.Add)
half = rod(S) + (M.sphere(RB, 96).translate((ZF, YB, B / 2)) - M.cube((60, 60, 20)).translate((ZF - 30, YB - 30, -20)))
nodes = [(-1.2, BAR / 2), (zt - .3, TOP - 3.5), (ZR + 4, BAR / 2)]; inner = HW - B / 2      # length of half a bar: from the frame to the middle
bar = lambda n: M.cube((BAR, BAR, inner + 1)).translate((n[0] - BAR / 2, n[1] - BAR / 2, B - 1))
half = M.batch_boolean([half] + [bar(n) for n in nodes], m3.OpType.Add); topz = B + inner
pin = lambda n, w, z0, z1: M.cube((w, w, z1 - z0)).translate((n[0] - w / 2, n[1] - w / 2, z0))
left = M.batch_boolean([half] + [pin(n, PIN, topz - 1, topz + 7) for n in nodes], m3.OpType.Add)
right = half - M.batch_boolean([pin(n, PIN + .3, topz - 7.6, topz + 1) for n in nodes], m3.OpType.Add)
# world pose: x = left/right, y = back(+)..front(-) for the picture, z = up.  Frame plane (z_, y_) -> (y=-z_, z=y_)
def world(h, side):      # plate pose (z_, y_, t) with t = 0 at the outer face
    q = h.to_mesh(); v = np.array(q.vert_properties[:, :3], float); f = np.array(q.tri_verts, np.int32); x = side * (HW + B / 2 - v[:, 2]); w = np.c_[x, -v[:, 0], v[:, 1]]; return w, (f[:, ::-1] if side > 0 else f)
def solid(v, f): x = M(m3.Mesh(v.astype(np.float32), f.astype(np.uint32))); return x if x.volume() > 0 else M(m3.Mesh(v.astype(np.float32), f[:, ::-1].astype(np.uint32)))
prof = [(0, BACK / U), (1.459, BACK / U), (1.487, BACK / U + .028), (1.4935, -.10), (1.4935, -.05), (1.4975, -.05), (1.4975, .020), (1.483, .044), (1.45, .076), (1.40, .112), (1.346, .142), (1.30, .160), (1.258, .166), (1.205, .172), (0, .172)]
env = M.revolve(CS([[(r * U, z * U) for r, z in prof]], m3.FillRule.NonZero), 360)       # outer shape of the clock, front = +z
def pose(dy, dz): return lambda v: np.c_[v[:, 0], -(v[:, 2] * np.cos(TH) - v[:, 1] * np.sin(TH)) + dy, v[:, 1] * np.cos(TH) + v[:, 2] * np.sin(TH) + dz]
lw, lf = world(left, -1); rw, rf = world(right, 1); st = solid(lw, lf) + solid(rw, rf)
q = env.to_mesh(); ev = np.array(q.vert_properties[:, :3], float); ef = np.array(q.tri_verts, np.int32)
def hit(dy, dz): return (solid(pose(dy, dz)(ev), ef) ^ st).volume()
# let the clock down on the rails, then back against the uprights
dz = 130.0; dy = -17.5 + (37.73 + BACK) * np.cos(TH)
for step in (4, 1, .25, .05):
    while hit(dy, dz - step) < .5: dz -= step
for step in (1, .25, .05):
    while hit(dy + step, dz) < .5: dy += step
for step in (.25, .05):
    while hit(dy, dz - step) < .5: dz -= step
if __name__ == "__main__":
    low = pose(dy, dz)(ev); print(f"clock sits: lowest point {low[:, 2].min():.2f} mm over the table; stand {np.ptp(np.r_[lw, rw], axis=0).round(1)} mm; overlap {hit(dy, dz):.2f} mm3; halves overlap {(solid(lw, lf) ^ solid(rw, rf)).volume():.3f}")
    fwd = next((d for d in np.arange(0, 12, .25) if hit(dy - d, dz) > .5), None); print("play forward until the balls hold it:", fwd, "mm")
    com = pose(dy, dz)(np.array([[0, 0, BACK / 2 + 3]]))[0]; foot = (-ZF - A / 2, -ZR + A / 2); print(f"weight stands at y {com[1]:.1f} mm, feet from {foot[0]:.0f} (front) to {foot[1]:.0f} (back): tips back only past {np.degrees(np.arctan((foot[1] - com[1]) / com[2])):.0f} deg, forward {np.degrees(np.arctan((com[1] - foot[0]) / com[2])):.0f} deg; uprights hold up to {TOP:.0f} mm, middle of the weight {com[2]:.0f} mm")
    print("volume cm3", round((left.volume() + right.volume()) / 1000, 1), "pieces", len(left.decompose()), len(right.decompose()))
    P = []; 
    for h, m_, off in ((left, 1, 3), (right, -1, 3)):
        g = h.to_mesh(); v = np.array(g.vert_properties[:, :3], float); f = np.array(g.tri_verts, np.int32); v = v * [m_, 1, 1]; f = f if m_ > 0 else f[:, ::-1]; v[:, 0] -= (v[:, 0].min() + v[:, 0].max()) / 2; P.append((v, f))
    P[0][0][:, 1] += 3; v1 = P[1][0]; v1[:, :2] *= -1; f1 = P[1][1]; v1[:, 1] -= 3; V = np.r_[P[0][0], v1]; F = np.r_[P[0][1], f1 + len(P[0][0])]; V[:, 2] -= V[:, 2].min(); np.savez(H + "/one/stand.npz", v=V, f=F, l=np.zeros(len(F), np.int8)); print("plate", np.ptp(V, axis=0).round(1), "gap between the halves", round(solid(P[0][0], P[0][1]).min_gap(solid(v1, f1), 30), 1))
    from shade import sharp
    z = np.load(H + "/clock_assembled.npz"); cv = np.c_[z["v"][:, 0], z["v"][:, 2] - 100, -z["v"][:, 1]]; cw = pose(dy, dz)(cv); sv, sf = [], []; o = 0
    for w, f in ((lw, lf), (rw, rf)): a, b = sharp(w, f); sv.append(a); sf.append(b + o); o += len(a)
    np.savez(H + "/clock_on_stand.npz", v=np.r_[cw, np.vstack(sv)], f=np.r_[z["f"], np.vstack(sf) + len(cw)], l=np.r_[z["l"], np.full(sum(map(len, sf)), 1, np.int8)])
