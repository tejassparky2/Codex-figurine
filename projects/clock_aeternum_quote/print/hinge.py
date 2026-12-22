"""The approved stand (two rods with ball tips, 14 deg) with a hinged back leg (owner 2026-12-23 "Na keep the stand same as render just make it open and close with heinge").
Front = 2 mirrored halves (hook, rail, upright) joined by the base bar; back leg = one flat frame that turns on a 5 mm pin across the top.  Open: the bevelled ends above the pin meet = it stops by itself.  Closed: the leg lies flat behind the uprights.
Side plane = (z front, y up), x = left/right.   python hinge.py -> one/hinge.npz (plate), pictures, checks"""
import numpy as np, manifold3d as m3, os
M, CS = m3.Manifold, m3.CrossSection; H = os.path.dirname(os.path.abspath(__file__)); U = 100 / 1.4975; NZ = m3.FillRule.NonZero; J = m3.JoinType.Round
TH = np.radians(14); BACK = -15.34; A, B, HW = 8.0, 9.0, 33.4; YB, RB = 26.7, 6.2; ZF = 54.0 - (37.73 + BACK) * np.cos(TH); BAR, PIN = 7.4, 4.0
YA = 104.0; ZREAR = -74.0; RK, RP, HF, HR, CLR, TAIL, TR = 6.2, 2.5, 2.65, 2.85, .35, 14.0, 8.0
up = np.array([-np.sin(TH), np.cos(TH)]); n = np.array([-np.cos(TH), -np.sin(TH)]); AX = np.array([-(YA - A / 2) * np.tan(TH), YA]) + n * A / 2          # hinge axis on the back face of the uprights
def poly(P): P = np.array(P, float); a = np.sum(P[:, 0] * np.roll(P[:, 1], -1) - P[:, 1] * np.roll(P[:, 0], -1)); return CS([P if a > 0 else P[::-1]], NZ)
def stroke(P, r=A / 2): return CS.batch_boolean([CS.batch_hull([CS.circle(r, 48).translate(tuple(p)), CS.circle(r, 48).translate(tuple(q))]) for p, q in zip(P, P[1:])], m3.OpType.Add)
AL = np.arctan2(AX[0] - ZREAR - 4, YA) + TH                    # opening angle: the back foot lands where the approved stand has it
bev = lambda s: poly([AX, AX + up * 60, AX + up * 60 + s * n * 60 * np.tan(AL / 2), AX + s * n * .0])      # half of the opening angle, taken from each side
S = stroke([(ZF, YB - 3)] + [(ZF - 9 + 9 * np.cos(t), A / 2 + 9 - 9 * np.sin(t)) for t in np.linspace(0, np.pi / 2, 9)] + [(0, A / 2)]) + stroke([(0, A / 2), AX - n * A / 2 + up * TAIL])
S = (S.offset(3, J, 2, 48).offset(-3, J, 2, 48) ^ CS.square((400, 400)).translate((-200, 0))) - poly([AX + n * .001, AX + up * 60 + n * 60, AX + up * 60 - n * 60 * np.tan(AL / 2)]) + CS.circle(RK, 96).translate(tuple(AX))
def rod(S, h, e=((0, 1.2), (.3, .85), (.6, .55), (.9, .27), (1.3, 0))): return M.batch_boolean([M.extrude(S.offset(-o, J, 2, 32), h - 2 * z).translate((0, 0, z)) for z, o in e], m3.OpType.Add)
half = rod(S, B) + (M.sphere(RB, 96).translate((ZF, YB, B / 2)) - M.cube((60, 60, 20)).translate((ZF - 30, YB - 30, -20))); inner = HW - B / 2; topz = B + inner; nd = (-.45, BAR / 2 + .2)
box = lambda w, z0, z1: M.cube((w, w, z1 - z0)).translate((nd[0] - w / 2, nd[1] - w / 2, z0)); hole = M.cylinder(60, HF, HF, 64).translate((*AX, -5))
half = half + box(BAR, B - 1, topz); left = half + box(PIN, topz - 1, topz + 7) - hole; right = half - box(PIN + .3, topz - 7.6, topz + 1) - hole
# back leg, flat: x across, v down from the axis, w = 0 front face .. TR back face
W = HW + B / 2; LEG = 130.0; xb = inner - .4
F2 = CS.square((2 * W, LEG + TAIL)).translate((-W, -TAIL)); win = CS.square((2 * (W - B), 200)).translate((-(W - B), 20.0))
def leg_shape(L): return (F2 ^ CS.square((400, L + TAIL)).translate((-200, -TAIL))) - (win ^ CS.square((400, L - 9 - 20)).translate((-200, 20)))
def leg(L):
    s = leg_shape(L); s = s.offset(-2, J, 2, 48).offset(2, J, 2, 48).offset(2, J, 2, 48).offset(-2, J, 2, 48); p = rod(s, TR, ((0, 1.0), (.5, .5), (1.0, 0)))
    ax = lambda r, x0, x1: M.cylinder(x1 - x0, r, r, 96).rotate((0, 90, 0)).translate((x0, 0, 0))
    p = p - M.extrude(poly([(0, 0), (-60, 60 * np.tan(AL / 2)), (-60, -9), (0, -9)]), 200).rotate((90, 0, 90)).translate((-100, 0, 0)) + ax(RK, -xb, xb)
    p = p - ax(RK + CLR, -60, -xb - .001) - ax(RK + CLR, xb + .001, 60) - ax(HR, -60, 60); return p
def arr(x): q = x.to_mesh(); return np.array(q.vert_properties[:, :3], float), np.array(q.tri_verts, np.int32)
def solid(v, f): x = M(m3.Mesh(v.astype(np.float32), f.astype(np.uint32))); return x if x.volume() > 0 else M(m3.Mesh(v.astype(np.float32), f[:, ::-1].astype(np.uint32)))
def w_leg(v, a):      # leg vertices -> world (x, back+, up), opened by angle a
    x, d, w = v.T; dn = -up; R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]); q = d[:, None] * dn + w[:, None] * n; q = q @ R + AX; return np.c_[x, -q[:, 0], q[:, 1]]
def w_half(v, side): return np.c_[side * (HW + B / 2 - v[:, 2]), -v[:, 0], v[:, 1]]
pose = lambda v, dy, dz: np.c_[v[:, 0], -(v[:, 2] * np.cos(TH) - v[:, 1] * np.sin(TH)) + dy, v[:, 1] * np.cos(TH) + v[:, 2] * np.sin(TH) + dz]
if __name__ == "__main__":
    lg = leg(LEG); v, f = arr(lg); t = w_leg(v, AL); assert t[v[:, 1] > 100][:, 1].mean() > -AX[0], "leg opens to the front"
    # flat foot: cut the open leg at the table
    keep = solid(t, f) - M.cube((400, 400, 60)).translate((-200, -200, -60)); L = v[:, 1].max() - (0 - 0); dl = next(q for q in np.arange(130, 90, -.25) if w_leg(np.array([[0, q, 0]]), AL)[0, 2] >= -.1); lg = leg(dl + 1.5); v, f = arr(lg); open_ = solid(w_leg(v, AL), f) - M.cube((400, 400, 60)).translate((-200, -200, -60))
    kv, kf = arr(open_); R0 = w_leg(np.eye(3), AL) - w_leg(np.zeros((1, 3)), AL); lv = (kv - w_leg(np.zeros((1, 3)), AL)) @ np.linalg.inv(R0); lg = solid(lv, kf); v, f = arr(lg)      # back into the leg's own flat frame
    hv = {s: arr(h) for s, h in ((-1, left), (1, right))}; HL, HR_ = (solid(w_half(hv[s][0], s), hv[s][1]) for s in (-1, 1)); front = HL + HR_
    print("opening angle", round(np.degrees(AL), 1), " folds without touching:", {int(d): round((solid(w_leg(v, np.radians(d)), f) ^ front).volume(), 2) for d in (0, 5, 12, 20, 30, np.degrees(AL) - .1)}, " half a degree further:", round((solid(w_leg(v, AL + np.radians(.5)), f) ^ front).volume(), 1), "mm3 = blocked;  halves overlap", round((HL ^ HR_).volume(), 3))
    closed, opened = solid(w_leg(v, 0), f), solid(w_leg(v, AL), f); sz = lambda x: np.ptp(np.array(x.bounding_box()).reshape(2, 3), axis=0).round(1); print("open size", sz(front + opened), " folded size", sz((front + closed).rotate((14, 0, 0))), "(leg pieces", len(lg.decompose()), ")")
    prof = [(0, BACK / U), (1.459, BACK / U), (1.487, BACK / U + .028), (1.4935, -.10), (1.4935, -.05), (1.4975, -.05), (1.4975, .020), (1.483, .044), (1.45, .076), (1.40, .112), (1.346, .142), (1.30, .160), (1.258, .166), (1.205, .172), (0, .172)]
    ev, ef = arr(M.revolve(CS([[(r * U, z * U) for r, z in prof]], NZ), 360)); st = front + opened; hit = lambda dy, dz: (solid(pose(ev, dy, dz), ef) ^ st).volume(); dz = 130.0; dy = -17.5 + (37.73 + BACK) * np.cos(TH)
    for s in (4, 1, .25, .05):
        while hit(dy, dz - s) < .5 and dz > 80: dz -= s
    for s in (1, .25, .05):
        while hit(dy + s, dz) < .5 and dy < 60: dy += s
    for s in (.25, .05):
        while hit(dy, dz - s) < .5 and dz > 80: dz -= s
    fwd = next((d for d in np.arange(0, 12, .25) if hit(dy - d, dz) > .5), None); com = pose(np.array([[0, 0, BACK / 2 + 3]]), dy, dz)[0]; q = arr(st)[0]; q = q[q[:, 2] < 1]; print(f"clock {pose(ev, dy, dz)[:, 2].min():.1f} mm over the table, play to the balls {fwd} mm; tips back past {np.degrees(np.arctan((q[:, 1].max() - com[1]) / com[2])):.0f}, forward {np.degrees(np.arctan((com[1] - q[:, 1].min()) / com[2])):.0f}, sideways {np.degrees(np.arctan(W / com[2])):.0f} deg; feet from {q[:, 1].min():.0f} to {q[:, 1].max():.0f} mm")
    pinL = 2 * W - .6; pin = M.cylinder(pinL, RP, RP, 64); pw = pin.rotate((0, 90, 0)).translate((-pinL / 2, -AX[0], AX[1]))
    # plate
    P = [("half with pin", *hv[-1], np.c_[-hv[-1][0][:, 0], hv[-1][0][:, 1:]], w_half(hv[-1][0], -1)), ("half with socket", *hv[1], hv[1][0], w_half(hv[1][0], 1)), ("back leg", v, f, np.c_[-v[:, 0], v[:, 1], TR - v[:, 2]] * [-1, 1, 1] * [1, -1, 1], w_leg(v, 0))]
    pv, pf = arr(pin.rotate((0, 90, 0)).translate((0, 0, RP - .45)) ^ M.cube((400, 50, 50)).translate((-1, -25, 0))); OFF = [(-52, 62, 0), (-52, -62, 90 * 0), (48, 0, 0)]; V, Fa, o = [], [], 0
    for (nm, a, fa, pr, wd), (ox, oy, tn) in zip(P, OFF):
        s, r = pr - pr.mean(0), wd - wd.mean(0); R = np.linalg.lstsq(s, r, rcond=None)[0]; d = np.linalg.det(R); print(f"{nm}: {'rotation OK' if d > .99 else 'MIRRORED, WRONG'}, error {np.abs(s @ R - r).max():.4f}, on the plate {np.ptp(pr, axis=0).round(1)}")
        pr = pr.copy(); pr[:, :2] -= (pr[:, :2].min(0) + pr[:, :2].max(0)) / 2; pr[:, 2] -= pr[:, 2].min(); pr += [ox, oy, 0]; m = solid(pr, fa); vv, ff = arr(m); V.append(vv); Fa.append(ff + o); o += len(vv)
    pv[:, :2] -= (pv[:, :2].min(0) + pv[:, :2].max(0)) / 2; pv += [48, 78, 0]; V.append(pv); Fa.append(pf + o); V, Fa = np.vstack(V), np.vstack(Fa); bodies = solid(V, Fa).decompose(); print("plate", np.ptp(V, axis=0).round(1), "bodies", len(bodies), "smallest gap", round(min(bodies[i].min_gap(bodies[j], 30) for i in range(len(bodies)) for j in range(i)), 1), "cm3", round(solid(V, Fa).volume() / 1000, 1)); np.savez(H + "/one/hinge.npz", v=V, f=Fa, l=np.zeros(len(Fa), np.int8))
    from shade import sharp
    z = np.load(H + "/clock_assembled.npz"); cv = np.c_[z["v"][:, 0], z["v"][:, 2] - 100, -z["v"][:, 1]]
    def out_(name, parts, clock):
        VV, FF, LL, o = [], [], [], 0
        if clock: VV.append(pose(cv, dy, dz)); FF.append(z["f"]); LL.append(z["l"]); o = len(cv)
        for p in parts: a, b = sharp(*arr(p)); VV.append(a); FF.append(b + o); LL.append(np.full(len(b), 1, np.int8)); o += len(a)
        vv = np.vstack(VV); vv[:, 2] -= vv[:, 2].min(); np.savez(f"{H}/{name}.npz", v=vv, f=np.vstack(FF), l=np.concatenate(LL))
    out_("hinge_clock", [HL, HR_, opened, pw], True); out_("hinge_open", [HL, HR_, opened, pw], False); out_("hinge_closed", [HL, HR_, closed, pw], False)
