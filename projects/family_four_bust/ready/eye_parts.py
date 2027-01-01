"""eye_parts.py IN.3mf OUT.3mf PART.npz part(small|mother|father) [key=value ...] : the iris and its light dot as two small bodies of their own inside the figure.
Painted spots narrower than about 0.75 mm are dropped by the slicer, a body is not: the paint of iris and dot is taken off, the figure's own spool is set to BLACK (every other triangle has its colour painted), so the iris and every thin gap beside it print black; the dot (white) is a solid cut out of the eye's own surface, so nothing moves."""
import json, re, sys, zipfile, numpy as np; from pathlib import Path; from scipy.spatial import cKDTree
A, B, N, K = sys.argv[1:5]; EX = dict(a.split('=') for a in sys.argv[5:]); R_ = Path(__file__).resolve().parents[1]; z = np.load(N); V, F, L = z['v'].astype(float), z['f'].astype(np.int64), z['l'].astype(int); EYES = dict(small=('b2R', 'b2L'), mother=('mR', 'mL'), father=('b1R', 'b1L', 'dR', 'dL'))[K]; SC = float(EX.pop('scale', 1)); W = {a: [q * SC for q in b] for a, b in json.loads((R_ / 'color_r1/dot/iris.json').read_text()).items()}; D1, D2 = float(EX.pop('iris', 1.2)), float(EX.pop('dot', .6)); BLACK, WHITE = 4, 1      # scale=1.1538: the model is bigger than the 130 mm the eyes were measured on
C = V[F].mean(1); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
def prism(f, d):                                           # a patch of the surface made solid, d mm into the head
    u, g = np.unique(f, return_inverse=True); g = g.reshape(-1, 3); v = V[u]; m = len(u); e = np.r_[g[:, [0, 1]], g[:, [1, 2]], g[:, [2, 0]]]; key = {(a, b) for a, b in e.tolist()}; rim = [(a, b) for a, b in e.tolist() if (b, a) not in key]; s = [(b, a, a + m) for a, b in rim] + [(b, a + m, b + m) for a, b in rim]
    return np.r_[v, v + [0, d, 0]], np.r_[g, g[:, ::-1] + m, np.array(s)]
def comp(f):                                               # connected pieces of a set of triangles
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; u, g = np.unique(f, return_inverse=True); g = g.reshape(-1, 3); i = np.r_[g[:, 0], g[:, 1]]; j = np.r_[g[:, 1], g[:, 2]]; return connected_components(coo_matrix((np.ones(len(i)), (i, j)), shape=(len(u),) * 2), directed=False)[1][g[:, 0]]
P, patch = [], np.zeros(len(F), bool)
for k in EYES:
    x, y, r = W[k]; d = np.hypot(C[:, 0] - x, C[:, 2] - y); f0 = C[(d < .5)][:, 1].min(); near = (d < r + .03) & (C[:, 1] < f0 + 1.0) & (n[:, 1] < 0); iris = near & np.isin(L, (1, 2)); dot = near & (L == 2) & (d < r - .12); i = np.flatnonzero(iris & ((L == 1) | dot)); c = comp(F[i]); i = i[c == np.bincount(c).argmax()]; j = np.flatnonzero(dot); c = comp(F[j]); j = j[c == np.bincount(c).argmax()]; i = np.union1d(i, j); patch[i] = True; P += [(k + ' dot', WHITE, *prism(F[j], D2))]; q = V[F[j]].reshape(-1, 3); print(k, 'iris faces', len(i), 'dot faces', len(j), 'dot %.2f x %.2f mm' % tuple(np.ptp(q, axis=0)[[0, 2]]))
Z = zipfile.ZipFile(A); names = Z.namelist(); mod = [q for q in names if q.startswith('3D/Objects/')][0]; t = Z.read(mod).decode(); vs = np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', t), float); T = vs.min(0) - V.min(0); print('moved by', T.round(3), 'size check', np.abs(np.ptp(vs, 0) - np.ptp(V, 0)).max().round(4))
tri = list(re.finditer(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"([^/]*)/>', t)); fv = np.array([[int(m[1]), int(m[2]), int(m[3])] for m in tri]); ce = vs[fv].mean(1) - T; dd, ii = cKDTree(C[patch]).query(ce, distance_upper_bound=.002); hit = np.isfinite(dd); print('paint taken off', hit.sum(), 'of', patch.sum(), 'triangles'); out, last = [], 0
bare = np.array(['paint_color' not in m[4] for m in tri]); print('triangles of place 1 that now get its colour painted:', (bare & ~hit).sum())
for h in np.flatnonzero(hit | bare): m = tri[h]; out += [t[last:m.start()], re.sub(r' paint_color="[^"]*"', '', m[0]) if hit[h] else m[0].replace('/>', ' paint_color="4"/>')]; last = m.end()      # support paint stays
t = ''.join(out) + t[last:]; oid = 10; objs, comps, parts = [], [], []
for k, ex, v, f in P:
    v = v + T; objs.append(f'<object id="{oid}" type="model" name="{k}"><mesh><vertices>' + ''.join('<vertex x="%.5f" y="%.5f" z="%.5f"/>' % tuple(q) for q in v) + '</vertices><triangles>' + ''.join('<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(q) for q in f) + '</triangles></mesh></object>')
    comps.append(f'    <component p:path="/{mod}" objectid="{oid}" p:UUID="{oid:08x}-b206-40ff-9872-83e8017abed1" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n'); parts.append(f'    <part id="{oid}" subtype="normal_part">\n      <metadata key="name" value="{k}"/>\n      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n      <metadata key="extruder" value="{ex}"/>\n' + ''.join(f'      <metadata key="{a}" value="{b}"/>\n' for a, b in EX.items() if not a.startswith('obj:')) + '      <mesh_stat edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n    </part>\n'); oid += 1
t = t.replace('</object></resources>', '</object>' + ''.join(objs) + '</resources>', 1)
with zipfile.ZipFile(B, 'w', zipfile.ZIP_DEFLATED, compresslevel=4) as w:
    for q in names:
        b = Z.read(q)
        if q == mod: b = t.encode()
        elif q == '3D/3dmodel.model': b = b.decode().replace('   </components>', ''.join(comps) + '   </components>', 1).encode()
        elif q.endswith('model_settings.config'): s = b.decode().replace('  </object>\n  <plate>', ''.join(parts) + '  </object>\n  <plate>', 1); s = s.replace('<metadata key="extruder" value="1"/>', f'<metadata key="extruder" value="{BLACK}"/>' + ''.join(f'\n    <metadata key="{a[4:]}" value="{v}"/>' for a, v in EX.items() if a.startswith('obj:')), 1); b = s.encode()
        w.writestr(q, b)
print('wrote', B)
