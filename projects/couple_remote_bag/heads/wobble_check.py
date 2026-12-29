"""wobble_check.py : will the heads wobble like the test head the owner liked ("It's wobbles good", 29 Dec 2026), how far do they lean before they touch, and what force pulls on the spring in a parcel.
Spring 9.5 mm wide, 18.3 mm free above the lock discs, 3.8 free coils; bending AND sideways give (Timoshenko beam of the coil), gravity pulls on both.  Two motions: slow sway and fast nod."""
import sys; sys.path[:0] = ['projects/couple_remote_bag/heads']
import numpy as np, trimesh, math, manifold3d as mf, seat
from scipy.linalg import eigh
W, FILL, RHO = 1.15, float(sys.argv[1]) if len(sys.argv) > 1 else .10, 1.24e-6                                         # wall mm, infill, kg/mm3
E, G, L, D0 = 206e9, 79e9, .0183, 9.5e-3; N = 18.3 / 4.8     # his photos beside the tape, 29 Dec 21:50: 9.5 mm wide, 21.3 long, one ring every 4.8 mm, wire 0.55 +- 0.05                                                    # SI
def spring(d):
    D = D0 - d; I = math.pi * d**4 / 64; EI = 2 * E * I * L / (math.pi * N * D * (1 + E / (2 * G))); GA = 8 * E * I * L / (math.pi * N * D**3); C = np.array([[L**3 / 3 / EI + L / GA, L * L / 2 / EI], [L * L / 2 / EI, L / EI]]); return np.linalg.inv(C)
def body(ms):
    m = trimesh.util.concatenate(ms) if len(ms) > 1 else ms[0]; a, c, n = m.area_faces, m.triangles_center, m.face_normals; ws = a.sum() * W; V = m.volume; cs = ((c - n * W / 2) * a[:, None]).sum(0) / a.sum(); inn = V - ws; ci = (m.center_mass * V - cs * ws) / inn; M = (ws + inn * FILL) * RHO; cm = (cs * ws + ci * inn * FILL) * RHO / M
    q = c - n * W / 2 - cm; Js = (q[:, :, None] * q[:, None, :] * a[:, None, None]).sum(0) * W * RHO; Jv = np.array(m.moment_inertia); Jv = (np.trace(Jv) / 2 * np.eye(3) - Jv) * RHO * FILL * inn / V; S = Js + Jv; return M, cm, np.trace(S) * np.eye(3) - S
def modes(name, ms, top):                                    # top = plug face (where the spring enters the head)
    M, cm, J = body(ms); h = (cm - top) * 1e-3; print(f'{name}: {M * 1e3:.1f} g, balance point {h[2] * 1e3:+.1f} mm above the plug, {h[0] * 1e3:+.1f} side, {h[1] * 1e3:+.1f} back')
    for d in (.50, .55, .60):
        K = spring(d * 1e-3); out = []
        for ax, nm in ((1, 'nods'), (0, 'sways')):
            Mm = np.array([[M, M * h[2]], [M * h[2], J[1 - ax, 1 - ax] * 1e-6 + M * h[2]**2]]); Kg = K.copy(); Kg[1, 1] -= M * 9.81 * h[2]; Kg[0, 1] -= 0; P = M * 9.81; Kg -= P / L * np.array([[1.2, -L / 10], [-L / 10, 2 * L * L / 15]]); w = eigh(Kg, Mm, eigvals_only=True); f = np.sqrt(np.maximum(w, 0)) / 2 / math.pi; x = np.linalg.solve(Kg, [0, P * h[ax]]); out.append(f'{nm} {f[0]:.1f}/s (2nd {f[1]:.0f}), rests {math.degrees(x[1]):+.1f} deg')
        print(f'   wire {d:.2f}: ' + ' | '.join(out))
def T(p): z = np.load(p); return trimesh.Trimesh(z['v'], z['f'], process=False)
def P(x, y, zt): u = seat.plug(x, y, zt).to_mesh(); return trimesh.Trimesh(u.vert_properties[:, :3], u.tri_verts, process=False)
Q = 'projects/couple_remote_bag/'; t = T(Q + 'wobble/w/p_head.npz'); t.apply_transform(trimesh.transformations.rotation_matrix(math.pi, [1, 0, 0])); t.apply_translation(-t.bounds[0]); c = t.bounds.mean(0); modes('TEST head (he likes it)', [t], np.array([c[0], c[1], 12.5]))
H = {n: (k, *seat.SEATS[k][:3]) for n, k in (('HER', 'w'), ('HIM', 'm'))}
for nm, (k, x, y, zt) in H.items(): modes(nm, [T(Q + f'heads/w/{k}_head.npz'), P(x, y, zt)], np.array([x, y, zt + seat.FREE]))
def man(p): z = np.load(p); return mf.Manifold(mf.Mesh(z['v'].astype(np.float32), z['f'].astype(np.uint32)))
if 'lean' in sys.argv:
    B = {k: man(Q + f'heads/w/{k}_body.npz') + man(Q + f'heads/w/{k}_neck.npz') for k in 'wm'}; HD = {k: man(Q + f'heads/w/{k}_head.npz') for k in 'wm'}; R = {k: m.simplify(.03) for k, m in {**{'b' + k: v for k, v in B.items()}, **{'h' + k: v for k, v in HD.items()}}.items()}
    for nm, (k, x, y, zt) in H.items():
        o = 'm' if k == 'w' else 'w'; rest = [('own body', R['b' + k]), ('partner body', R['b' + o]), ('partner head', R['h' + o])]; pv = (x, y, zt + seat.FREE / 2); h0 = R['h' + k].translate([-q for q in pv])
        for dn, ax in (('front', (1, 0, 0)), ('back', (-1, 0, 0)), ('image left', (0, -1, 0)), ('image right', (0, 1, 0)), ('front-left', (.7, -.7, 0)), ('front-right', (.7, .7, 0)), ('back-left', (-.7, -.7, 0)), ('back-right', (-.7, .7, 0)), ('turn left', (0, 0, 1)), ('turn right', (0, 0, -1))):
            hit = ''
            for a in range(1, 19):
                s = math.sin(math.radians(a) / 2); ro = trimesh.transformations.quaternion_matrix([math.cos(math.radians(a) / 2), *(s * np.array(ax) / np.linalg.norm(ax))]); hh = h0.transform(ro[:3, :4].astype(float)).translate(pv); hit = [n for n, r in rest if (hh ^ r).volume() > .02]
                if hit: break
            print(f'   {nm} {dn}: ' + (f'free to {a - 1} deg, then touches {hit[0]}' if hit else 'free past 18 deg'))
