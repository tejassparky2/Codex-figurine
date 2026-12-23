"""Folding stand with the LOOK OF THE APPROVED PICTURE (owner 2026-12-23 "Na keep the stand same as render just make it open and close with heinge"): two rod frames with ball tips, 7 cm apart, clock leaning 14 deg.
Both frames meet at one upright hinge post at the back and close like a book: 18 mm flat.  (hinge.py = the same look with the hinge across the top: closes only to 55 mm.)  Bevelled post ends meet when open = it stops by itself.
Panel coordinates: u = from the hinge to the front, y = up, x = 0 inner face .. T outer face.   python fold2.py -> one/fold2.npz, pictures, checks"""
import numpy as np, manifold3d as m3, os, sys
M, CS = m3.Manifold, m3.CrossSection; H = os.path.dirname(os.path.abspath(__file__)); U = 100 / 1.4975; NZ = m3.FillRule.NonZero
TH = np.radians(14); PHI = np.radians(15.3); T = 9.0; TOPY = 80.0; TU = 113.0; D0 = 82.0; LEDGE = 8.0; FR = 11.0; RP, RH, RK, CLR = 2.5, 2.8, 6.2, .35; TAIL = 15.0
BACK = -15.34; THICK = 26.8
uf = lambda y: (D0 - y * np.tan(TH)) / np.cos(PHI)                       # front edge = plane of the clock's back, in the slanted panel
UH = float(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1][0].isdigit() else 114.5; RB = 6.2; YB = 26.7
def poly(P): P = np.array(P, float); a = np.sum(P[:, 0] * np.roll(P[:, 1], -1) - P[:, 1] * np.roll(P[:, 0], -1)); return CS([P if a > 0 else P[::-1]], NZ)
def stroke(P, r=4.0): return CS.batch_boolean([CS.batch_hull([CS.circle(r, 48).translate(tuple(p)), CS.circle(r, 48).translate(tuple(q))]) for p, q in zip(P, P[1:])], m3.OpType.Add)
back = 4.0 / np.cos(np.arctan(np.tan(TH) / np.cos(PHI)))                 # half a rod behind the front edge
S = stroke([(UH, YB - 3)] + [(UH - 9 + 9 * np.cos(t), 13 - 9 * np.sin(t)) for t in np.linspace(0, np.pi / 2, 9)] + [(4, 4)]) + stroke([(uf(4) - back, 4), (uf(TU) - back, TU)]) + stroke([(uf(TU) - back, TU), (4.5, TOPY - 4)]) + poly([(-TAIL, 0), (10, 0), (10, TOPY), (-TAIL, TOPY)]) + poly([(9, 7), (30, 7), (9, 28)]) + poly([(9, TOPY - 34), (9, TOPY - 4), (4.5 + .5 * (uf(TU) - back - 4.5), TOPY - 4 + .5 * (TU - TOPY + 4))])      # taller hinge post, gussets into the rail and the back rod
S = S.offset(3, m3.JoinType.Round, 2, 48).offset(-3, m3.JoinType.Round, 2, 48).offset(-2, m3.JoinType.Round, 2, 48).offset(2, m3.JoinType.Round, 2, 48)
def rod(S):          # inner face: chamfer 1.2 mm as before.  Outer face lies on the plate: only 0.25 mm, else the edge hangs in the air for five layers, curls up and the nozzle tears the part off (failed 3 times on the A1, 2026-12-24)
    J = m3.JoinType.Round; e = [(0, 1.2), (.3, .85), (.6, .55), (.9, .27), (1.3, 0)]; L = [M.extrude(S.offset(-o, J, 2, 32), T - z).translate((0, 0, z)) for z, o in e]; f = [(.2, 0), (0, .25)]; Q = [M.extrude(S.offset(-o, J, 2, 32), T - z) for z, o in f]
    return M.batch_boolean(L, m3.OpType.Add) ^ M.batch_boolean(Q, m3.OpType.Add)
def cyl(r, y0, y1, seg=96): return M.cylinder(y1 - y0, r, r, seg).rotate((-90, 0, 0)).translate((0, y0, 0))      # along y, axis at u = 0, x = 0 (z here = x of the panel)
K = 5; hk = TOPY / K; own = lambda k, side: (k % 2 == 0) == (side == 0)
def panel(side):
    p = rod(S); wedge = poly([(0, 0), (-60, 60 * np.tan(PHI)), (-60, -5), (0, -5)])      # (u, x): cut away x < |u| tan(PHI): these faces meet when open
    p = p - M.extrude(wedge, TOPY + 20).rotate((90, 0, 0)).translate((0, TOPY + 10, 0))
    ball = M.sphere(RB, 96).translate((UH, YB, T / 2)) ^ M.cube((60, 60, T - .1)).translate((UH - 30, YB - 30, .1)); p = p + ball
    for k in range(K):
        a, b = k * hk + (.2 if k else 0), (k + 1) * hk - (.2 if k < K - 1 else 0)
        if own(k, side): p = p + cyl(RK, a, b)
    for k in range(K):
        a, b = k * hk - (.2 if k else 1), (k + 1) * hk + (.2 if k < K - 1 else 1)
        if not own(k, side): p = p - cyl(RK + CLR, a, b)
    p = p - cyl(RH, 2.5 if side == 0 else -5, TOPY + 5)      # closed at the bottom: the pin drops in from the top and stands on 2.5 mm; one drop of glue on the top knuckle keeps it
    return p
A, B = panel(0), panel(1)
pinL = TOPY - 2.5 - 1.0; pin = M.cylinder(pinL, RP, RP, 64).rotate((0, 90, 0)).translate((0, 0, RP - .45)) ^ M.cube((400, 50, 50)).translate((-1, -25, 0))
def arr(x): q = x.to_mesh(); return np.array(q.vert_properties[:, :3], float), np.array(q.tri_verts, np.int32)
def solid(v, f): x = M(m3.Mesh(v.astype(np.float32), f.astype(np.uint32))); return x if x.volume() > 0 else M(m3.Mesh(v.astype(np.float32), f[:, ::-1].astype(np.uint32)))
def world(p, side, phi):        # -> x right, y back(+)..front(-), z up; hinge at (0, 0)
    v, f = arr(p); u, y, x = v.T; s = 1 if side == 0 else -1; w = np.c_[s * (x * np.cos(phi) + u * np.sin(phi)), -(u * np.cos(phi) - x * np.sin(phi)), y]; return solid(w, f)
both = lambda phi: (world(A, 0, phi), world(B, 1, phi))
prof = [(0, BACK / U), (1.459, BACK / U), (1.487, BACK / U + .028), (1.4935, -.10), (1.4935, -.05), (1.4975, -.05), (1.4975, .020), (1.483, .044), (1.45, .076), (1.40, .112), (1.346, .142), (1.30, .160), (1.258, .166), (1.205, .172), (0, .172)]
env = M.revolve(CS([[(r * U, z * U) for r, z in prof]], NZ), 360); ev, ef = arr(env)
pose = lambda v, dy, dz: np.c_[v[:, 0], -(v[:, 2] * np.cos(TH) - v[:, 1] * np.sin(TH)) + dy, v[:, 1] * np.cos(TH) + v[:, 2] * np.sin(TH) + dz]
if __name__ == "__main__":
    print("folds without touching:", {int(np.degrees(p)): round((lambda q: (q[0] ^ q[1]).volume())(both(p)), 2) for p in np.radians([0, 3, 7, 11, 15.2])}, " past the stop (half a degree):", round((lambda q: (q[0] ^ q[1]).volume())(both(np.radians(15.8))), 1), "mm3 = blocked")
    q0 = both(0); bb = np.array((q0[0] + q0[1]).bounding_box()).reshape(2, 3); print("folded size mm", np.ptp(bb, axis=0).round(1)); a, b = both(PHI); st = a + b; bo = np.array(st.bounding_box()).reshape(2, 3); print("open size mm", np.ptp(bo, axis=0).round(1), " pieces", len(A.decompose()), len(B.decompose()), " cm3", round((A.volume() + B.volume() + pin.volume()) / 1000, 1))
    hit = lambda dy, dz: (solid(pose(ev, dy, dz), ef) ^ st).volume(); lim = .5
    dy = -D0 - 45 + 0; dz = 140.0; dy = -(D0 - 104 * np.tan(TH)) + BACK * np.cos(TH) - 1.5
    for turn in range(3):      # let it down, slide it back, ease off 0.1 mm, again
        for s in (4, 1, .25, .05):
            while hit(dy, dz - s) < lim and dz > 80: dz -= s
        if turn == 2: break
        for s in (1, .25, .05):
            while hit(dy + s, dz) < lim and dy < 0: dy += s
        dy -= .1
    low = pose(ev, dy, dz); fwd = next((d for d in np.arange(0, 15, .25) if hit(dy - d, dz) > lim), None); com = pose(np.array([[0, 0, BACK / 2 + 3]]), dy, dz)[0]
    print(f"clock: overlap {hit(dy, dz):.2f} mm3, bottom {low[:, 2].min():.1f} mm over the table, play to the balls {fwd} mm, middle of the weight {-com[1]:.0f} mm in front of the hinge, {com[2]:.0f} mm high")
    fx, fy = (UH + 4) * np.sin(PHI) + (T - 1) * np.cos(PHI), (UH + 4) * np.cos(PHI); rx, ry = (T - 1) * np.cos(PHI) - TAIL * np.sin(PHI) * .9, -TAIL * np.cos(PHI); sl = np.arctan2(fx - rx, fy - ry); side = (rx + (-com[1] - ry) * np.tan(sl)) * np.cos(sl); print('tips straight back past', round(np.degrees(np.arctan((-com[1] - ry) / com[2]))), 'deg'); print(f"feet at x +-{fx:.0f}, {fy:.0f} mm in front of the hinge: tips sideways/back past {np.degrees(np.arctan(side / com[2])):.0f} deg, forward past {np.degrees(np.arctan((fy + com[1]) / com[2])):.0f} deg")
    W = .204 * 9.81; out = W / 2 * np.tan(np.arcsin(min(1, 45 / 100))); Fp, lev = 20.0, 105.0; Mz = Fp * lev; I = lambda b, h: b * h * h / 6; kn = sum((b_ - a_) for k in range(K) for a_, b_ in [(k * hk + .2, (k + 1) * hk - .2)] if not own(k, 0)); pull = Mz / 10.5 + Fp
    print(f"someone pulls a front ball outward with {Fp:.0f} N (2 kg): rod by the post {Mz / I(8, 9):.0f} MPa, bevelled tails {Mz / 10.5 * 4.5 / I(TOPY, 9 - 6.5 * np.tan(PHI)):.1f} MPa, hinge rings {pull / (2 * (RK - RH) * kn):.1f} MPa (weak side, across the layers), pin {pull / ((K - 1) * np.pi * RP ** 2):.1f} MPa.  PLA breaks at about 50 along, 15-25 across the layers"); print(f"push on the hinge stop: {out * 95:.0f} N mm on faces {TOPY:.0f} mm tall")
    np.savez(H + "/fold4_pose.npz", dy=dy, dz=dz)
    # plate: outer faces down
    def flat(p, side, off): v, f = arr(p); v = np.c_[(1 if side == 0 else -1) * v[:, 0], v[:, 1], T - v[:, 2]]; v[:, :2] -= (v[:, :2].min(0) + v[:, :2].max(0)) / 2; return v + [*off, 0], (f[:, ::-1] if side == 0 else f)      # panel B is the mirror hand of A
    PA, PB = flat(A, 0, (0, 61)), flat(B, 1, (0, -61)); vp, fp = arr(pin); vp = np.c_[vp[:, 1], vp[:, 0], vp[:, 2]]; vp[:, :2] -= (vp[:, :2].min(0) + vp[:, :2].max(0)) / 2; vp += [84, 0, 0]; fp = fp[:, ::-1]
    for n, (v, f), side, p in (("A", PA, 0, A), ("B", PB, 1, B)):      # the PRINTED part must turn into its place by a pure rotation; a mirrored part would never assemble (2026-12-23: B was mirrored in the first plate, seen in the print picture)
        pv, _ = arr(p); u, y, x = pv.T; s_ = 1 if side == 0 else -1; w = np.c_[s_ * (x * np.cos(PHI) + u * np.sin(PHI)), -(u * np.cos(PHI) - x * np.sin(PHI)), y]; a0, b0 = v - v.mean(0), w - w.mean(0); R = np.linalg.lstsq(a0, b0, rcond=None)[0]; print(f"panel {n}: printed part -> its place: {'rotation OK' if np.linalg.det(R) > .99 else 'MIRRORED, WRONG'}, rest error {np.abs(a0 @ R - b0).max():.4f} mm")
    V, F, o = [], [], 0
    for v, f in (PA, PB, (vp, fp)): V.append(v); F.append(f + o); o += len(v)
    V, F = np.vstack(V), np.vstack(F); V[:, 2] -= V[:, 2].min(); np.savez(H + "/one/fold4.npz", v=V, f=F, l=np.zeros(len(F), np.int8)); print("plate", np.ptp(V, axis=0).round(1), "volume ok", solid(V, F).volume() > 0, " heights", [round(np.ptp(x[0][:, 2]), 1) for x in (PA, PB, (vp, fp))])
    from shade import sharp
    z = np.load(H + "/clock_assembled.npz"); cv = np.c_[z["v"][:, 0], z["v"][:, 2] - 100, -z["v"][:, 1]]; pw = M.cylinder(pinL, RP, RP, 64).translate((0, 0, 2.6))
    def out_(name, parts, clock):
        VV, FF, LL, o = [], [], [], 0
        if clock: VV.append(pose(cv, dy, dz)); FF.append(z["f"]); LL.append(z["l"]); o = len(cv)
        for p in parts: v, f = sharp(*arr(p)); VV.append(v); FF.append(f + o); LL.append(np.full(len(f), 1, np.int8)); o += len(v)
        np.savez(f"{H}/{name}.npz", v=np.vstack(VV), f=np.vstack(FF), l=np.concatenate(LL))
    out_("fold4_clock", [a, b, pw], True); out_("fold4_open", [a, b, pw], False); out_("fold4_closed", [*q0, pw], False)
