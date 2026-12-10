"""A17f: under-0.8 ray faces of the moon and tails, excluding the allowed horn tips (last 2 mm) and notch prongs."""
import json, numpy as np, trimesh, sys
from trimesh.ray.ray_pyembree import RayMeshIntersector
F_ = json.load(open('a17d_frame.json')); O, UP, EL, NC = (np.array(F_[k]) for k in ('O', 'up_c', 'e_lat', 'n_c'))
G = json.load(open('a2c_frame.json')); m, d = np.array(G['m']), np.array(G['d']); O = O + d * json.load(open('a17p_prof.json'))['moon_up']   # A17p
TE = np.array(json.load(open('a17p_tails.json'))['ends'])
z = np.load(sys.argv[1] if len(sys.argv) > 1 else 'staff_a17p.npz'); V = z['v'].astype(float); F = z['f'].astype(np.int64); K = z['kind']
me = trimesh.Trimesh(V, F, process=False); c = V[F].mean(1); n = me.face_normals; ri = RayMeshIntersector(me)
OC = np.array(json.load(open('a17p_orb.json'))['OC']); O2 = OC
tips = [O + EL * x + UP * y for x, y in ((-11.04, 5.11), (6.89, 10.8))]
for nm, sel in (('moon', K == 16), ('tails', K == 10), ('rod+cap', (K == 0) & ((c - m) @ d < 26)), ('gold neck', K == 18)):
    idx = np.where(sel & (me.area_faces > 1e-5))[0]; o = c[idx] - n[idx] * 1e-4
    loc, ir, it = ri.intersects_location(o, -n[idx], multiple_hits=False); th = np.full(len(idx), 99.); th[ir] = np.linalg.norm(loc - o[ir], axis=1)
    bad = idx[th < 0.8]; tb = th[th < 0.8]; t = (c[bad] - m) @ d
    dt = np.min([np.linalg.norm((c[bad] - p) - np.outer((c[bad] - p) @ NC, NC), axis=1) for p in tips], 0); do = np.linalg.norm(c[bad] - O2, axis=1)   # dt in the moon plane (lens 3.6 thick)
    ex = (dt > 2.0) if nm == "moon" else (np.min([np.linalg.norm(c[bad] - e_, axis=1) for e_ in TE], 0) > 2.5) if nm == "tails" else np.ones(len(bad), bool)
    print(nm, 'under 0.8:', len(bad), '| outside the allowed zones:', int(ex.sum()))
    for j in np.argsort(tb[ex])[:6]:
        print('   th %.3f t %.2f xyz %s dist-to-orb-centre %.2f area %.2e' % (tb[ex][j], t[ex][j], c[bad][ex][j].round(2), do[ex][j], me.area_faces[bad][ex][j]))
