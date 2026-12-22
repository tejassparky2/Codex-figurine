"""Folding stand for the thin clock (owner 2026-12-23 "Can we make stand foldable with heinge but strong so it will be easy to ship folding").
Book hinge: two flat side panels turn on one upright pin at the back.  Folded = face to face; open = the bevelled tails meet, so it stops by itself and the clock's weight keeps it open.  All loads lie in the panels, printed flat, no supports.
Panel coordinates: u = from the hinge to the front, y = up, x = 0 inner face .. T outer face.   python fold.py -> one/fold.npz (plate), pictures, checks"""
import numpy as np, manifold3d as m3, os, sys
M, CS = m3.Manifold, m3.CrossSection; H = os.path.dirname(os.path.abspath(__file__)); U = 100 / 1.4975; NZ = m3.FillRule.NonZero
TH = np.radians(14); PHI = np.radians(29); T = 9.0; TOPY = 112.0; D0 = 80.0; LEDGE = 13.0; FR = 11.0; RP, RH, RK, CLR = 2.5, 2.8, 6.2, .35; TAIL = 14.0
BACK = -15.34; THICK = 26.8
uf = lambda y: (D0 - y * np.tan(TH)) / np.cos(PHI)                       # front edge = plane of the clock's back, in the slanted panel
UH = float(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1][0].isdigit() else 116.0; RB = 6.0; YB = LEDGE + 13
def poly(P): P = np.array(P, float); a = np.sum(P[:, 0] * np.roll(P[:, 1], -1) - P[:, 1] * np.roll(P[:, 0], -1)); return CS([P if a > 0 else P[::-1]], NZ)
outer = poly([(-TAIL, 0), (UH + 4.5, 0), (UH + 4.5, YB), (UH - 4.5, YB), (UH - 4.5, LEDGE), (uf(LEDGE), LEDGE), (uf(TOPY), TOPY), (-TAIL, TOPY)])
outer = outer.offset(-3, m3.JoinType.Round, 2, 48).offset(3, m3.JoinType.Round, 2, 48).offset(2.5, m3.JoinType.Round, 2, 48).offset(-2.5, m3.JoinType.Round, 2, 48)
win = poly([(RK + 6, FR), (uf(FR) - FR * 1.1, FR), (uf(TOPY - FR) - FR * 1.1, TOPY - FR), (RK + 6, TOPY - FR)]).offset(-4, m3.JoinType.Round, 2, 48).offset(4, m3.JoinType.Round, 2, 48)
diag = CS.batch_hull([CS.circle(4.2, 48).translate(p) for p in ((RK + 6, TOPY - FR - 6), (uf(FR) - FR * 1.1, FR + 4))])     # brace corner to corner
S = outer - (win - diag)
def rod(S):          # chamfered edges; x = 0 inner face, T outer face
    e = [(0, .5), (.5, 0)]; L = [M.extrude(S.offset(-o, m3.JoinType.Round, 2, 32), T - z * 2).translate((0, 0, z)) for z, o in e] + [M.extrude(S.offset(-o, m3.JoinType.Round, 2, 32), T - z - .5).translate((0, 0, .5)) for z, o in ((0, 1.0), (.5, .5), (1.0, 0))]; return M.batch_boolean(L, m3.OpType.Add)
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
    print("folds without touching:", {int(np.degrees(p)): round((lambda q: (q[0] ^ q[1]).volume())(both(p)), 2) for p in np.radians([0, 5, 12, 20, 26, 28.9])}, " past the stop (half a degree):", round((lambda q: (q[0] ^ q[1]).volume())(both(np.radians(29.5))), 1), "mm3 = blocked")
    q0 = both(0); bb = np.array((q0[0] + q0[1]).bounding_box()).reshape(2, 3); print("folded size mm", np.ptp(bb, axis=0).round(1)); a, b = both(PHI); st = a + b; bo = np.array(st.bounding_box()).reshape(2, 3); print("open size mm", np.ptp(bo, axis=0).round(1), " pieces", len(A.decompose()), len(B.decompose()), " cm3", round((A.volume() + B.volume() + pin.volume()) / 1000, 1))
    hit = lambda dy, dz: (solid(pose(ev, dy, dz), ef) ^ st).volume(); lim = .5
    dy = -D0 - 45 + 0; dz = 140.0; dy = -(D0 - 104 * np.tan(TH)) + BACK * np.cos(TH) - 2.5
    for s in (4, 1, .25, .05):
        while hit(dy, dz - s) < lim and dz > 80: dz -= s
    for s in (1, .25, .05):
        while hit(dy + s, dz) < lim and dy < 0: dy += s
    for s in (.25, .05):
        while hit(dy, dz - s) < lim and dz > 80: dz -= s
    low = pose(ev, dy, dz); fwd = next((d for d in np.arange(0, 15, .25) if hit(dy - d, dz) > lim), None); com = pose(np.array([[0, 0, BACK / 2 + 3]]), dy, dz)[0]
    print(f"clock: overlap {hit(dy, dz):.2f} mm3, bottom {low[:, 2].min():.1f} mm over the table, play to the balls {fwd} mm, middle of the weight {-com[1]:.0f} mm in front of the hinge, {com[2]:.0f} mm high")
    fx, fy = (UH + 4) * np.sin(PHI) + T * np.cos(PHI) * .5, (UH + 4) * np.cos(PHI); side = (-com[1]) * np.sin(np.arctan2(fx, fy)); print(f"feet at x +-{fx:.0f}, {fy:.0f} mm in front of the hinge: tips sideways/back past {np.degrees(np.arctan(side / com[2])):.0f} deg, forward past {np.degrees(np.arctan((fy + com[1]) / com[2])):.0f} deg")
    W = .204 * 9.81; out = W / 2 * np.tan(np.arcsin(min(1, 45 / 100))); print(f"push on the hinge stop: {out * 95:.0f} N mm on faces {TOPY:.0f} mm tall")
    np.savez(H + "/fold_pose.npz", dy=dy, dz=dz)
    # plate: outer faces down
    def flat(p, side, off): v, f = arr(p); v = np.c_[(1 if side == 0 else -1) * v[:, 0], v[:, 1], T - v[:, 2]]; v[:, :2] -= (v[:, :2].min(0) + v[:, :2].max(0)) / 2; return v + [*off, 0], (f[:, ::-1] if side == 0 else f)      # panel B is the mirror hand of A
    PA, PB = flat(A, 0, (0, 58.5)), flat(B, 1, (0, -58.5)); vp, fp = arr(pin); vp = np.c_[vp[:, 1], vp[:, 0], vp[:, 2]]; vp[:, :2] -= (vp[:, :2].min(0) + vp[:, :2].max(0)) / 2; vp += [80, 0, 0]; fp = fp[:, ::-1]
    for n, (v, f), side, p in (("A", PA, 0, A), ("B", PB, 1, B)):      # the PRINTED part must turn into its place by a pure rotation; a mirrored part would never assemble (2026-12-23: B was mirrored in the first plate, seen in the print picture)
        pv, _ = arr(p); u, y, x = pv.T; s_ = 1 if side == 0 else -1; w = np.c_[s_ * (x * np.cos(PHI) + u * np.sin(PHI)), -(u * np.cos(PHI) - x * np.sin(PHI)), y]; a0, b0 = v - v.mean(0), w - w.mean(0); R = np.linalg.lstsq(a0, b0, rcond=None)[0]; print(f"panel {n}: printed part -> its place: {'rotation OK' if np.linalg.det(R) > .99 else 'MIRRORED, WRONG'}, rest error {np.abs(a0 @ R - b0).max():.4f} mm")
    V, F, o = [], [], 0
    for v, f in (PA, PB, (vp, fp)): V.append(v); F.append(f + o); o += len(v)
    V, F = np.vstack(V), np.vstack(F); V[:, 2] -= V[:, 2].min(); np.savez(H + "/one/fold.npz", v=V, f=F, l=np.zeros(len(F), np.int8)); print("plate", np.ptp(V, axis=0).round(1), "volume ok", solid(V, F).volume() > 0, " heights", [round(np.ptp(x[0][:, 2]), 1) for x in (PA, PB, (vp, fp))])
    from shade import sharp
    z = np.load(H + "/clock_assembled.npz"); cv = np.c_[z["v"][:, 0], z["v"][:, 2] - 100, -z["v"][:, 1]]; pw = M.cylinder(pinL, RP, RP, 64).translate((0, 0, 2.6))
    def out_(name, parts, clock):
        VV, FF, LL, o = [], [], [], 0
        if clock: VV.append(pose(cv, dy, dz)); FF.append(z["f"]); LL.append(z["l"]); o = len(cv)
        for p in parts: v, f = sharp(*arr(p)); VV.append(v); FF.append(f + o); LL.append(np.full(len(f), 1, np.int8)); o += len(v)
        np.savez(f"{H}/{name}.npz", v=np.vstack(VV), f=np.vstack(FF), l=np.concatenate(LL))
    out_("fold_clock", [a, b, pw], True); out_("fold_open", [a, b, pw], False); out_("fold_closed", [*q0, pw], False)
