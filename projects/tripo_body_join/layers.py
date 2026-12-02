"""How many of the six filaments are in use at each print height?
Answers whether the U1's 4 toolheads + 1 swap can do this, and where."""
from pathlib import Path
import sys, numpy as np
sys.path.insert(0, 'scripts')
import mesh3mf
t = mesh3mf.read_3mf('projects/tripo_body_join/output/couple_tripo_heads_joined_150mm.3mf')
v, f, ci = t.mesh.vertices, t.mesh.triangles, t.mesh.face_color_index
pal = [c[:7] for c in t.colorgroup]
names = ['red','blue','gold','white','skin','dark']
tri = v[f]
lo, hi = tri[:,:,2].min(1), tri[:,:,2].max(1)
LAYER = 0.2
nz = int(np.ceil(150/LAYER))
present = np.zeros((nz, len(pal)), bool)
for k in range(len(pal)):
    m = ci == k
    if not m.any(): continue
    a = np.floor(lo[m]/LAYER).astype(int); b = np.ceil(hi[m]/LAYER).astype(int)
    for s, e in zip(a, b):
        present[max(0,s):min(nz,e+1), k] = True
count = present.sum(1)
print('layers with N simultaneous filaments (0.2 mm layers, %d total):' % nz)
for n in range(1, 7):
    c = int((count == n).sum())
    if c: print('   %d colours: %5d layers (%.1f%%)' % (n, c, 100*c/nz))
over = np.flatnonzero(count > 5)
if len(over):
    print('\nlayers needing a 6th colour: %d  -> z %.1f .. %.1f mm'
          % (len(over), over.min()*LAYER, over.max()*LAYER))
    # which filament is rarest in that band
    band = present[over]
    for k in range(len(pal)):
        if band[:,k].all(): continue
        print('     %-6s %s present on %d of %d conflict layers'
              % (names[k], pal[k], int(band[:,k].sum()), len(over)))
print('\nper-filament height range:')
for k in range(len(pal)):
    rows = np.flatnonzero(present[:,k])
    print('   %-6s %s  z %6.1f .. %6.1f mm' % (names[k], pal[k], rows.min()*LAYER, rows.max()*LAYER))
