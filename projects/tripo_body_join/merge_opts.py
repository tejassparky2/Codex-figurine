"""Which single merge gets this down to 4 simultaneous colours, and what does it cost?"""
from pathlib import Path
import sys, itertools, numpy as np
sys.path.insert(0, 'scripts')
import mesh3mf, meshutil
t = mesh3mf.read_3mf('projects/tripo_body_join/output/couple_tripo_heads_joined_150mm.3mf')
v, f, ci = t.mesh.vertices, t.mesh.triangles, t.mesh.face_color_index
pal = [c[:7] for c in t.colorgroup]
names = ['red','blue','gold','white','skin','dark']
area = meshutil.face_areas(v, f)
tri = v[f]; lo, hi = tri[:,:,2].min(1), tri[:,:,2].max(1)
LAYER = 0.2; nz = int(np.ceil(150/LAYER))
occ = np.zeros((nz, 6), bool)
for k in range(6):
    m = ci == k
    a = np.floor(lo[m]/LAYER).astype(int); b = np.ceil(hi[m]/LAYER).astype(int)
    for s, e in zip(a, b): occ[max(0,s):min(nz,e+1), k] = True
print('as built: max %d simultaneous, %d layers at 5' % (occ.sum(1).max(), int((occ.sum(1)==5).sum())))
print()
print('single merges, by how much area changes colour:')
res = []
for i, j in itertools.combinations(range(6), 2):
    o = occ.copy(); o[:, i] |= o[:, j]; o[:, j] = False
    mx = o.sum(1).max()
    moved = min(area[ci==i].sum(), area[ci==j].sum())/area.sum()*100
    res.append((mx, moved, i, j))
for mx, moved, i, j in sorted(res):
    flag = 'OK  ' if mx <= 4 else 'still %d' % mx
    print('   %-6s + %-6s -> %s   %5.2f%% of surface changes colour' % (names[i], names[j], flag, moved))
