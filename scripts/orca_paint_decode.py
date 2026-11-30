"""Decode Orca / Bambu `paint_color` per-triangle paint, INCLUDING brush-subdivided triangles.

When a user brush-paints in Snapmaker Orca / Bambu Studio and saves, triangles that the brush cut
are stored as TriangleSelector trees (long hex strings such as "88880C81A80C..."), not as the simple
"4", "8", "0C" codes our writer emits. mesh3mf.read_3mf / verify_3mf only understand the simple ones,
so a re-saved project looks unpainted or wrong to them. This decodes every face to a weight per slot.

Format (PrusaSlicer/Orca TriangleSelector serialisation, verified 2026-11-18 on the garland couple):
read the hex string from the END, one nibble per char. Each node starts with a nibble c:
  c & 3 == 0  -> leaf; state = c >> 2, and if that is 3 the NEXT nibble + 3 is the state
  c & 3 == n  -> split into n+1 children (read depth-first); c >> 2 is the special side
State 0 = unpainted (object's default filament); states 1..N = filament slots 1..N.
Children get equal weight here (exact sub-triangle areas are not needed for region checks).

python scripts/orca_paint_decode.py project.3mf out.npz
  -> out.npz: v (object-local vertices), f, w (faces x 8 slot weights), split (bool per face)
Dominant slot per face: w.argmax(1).  Beware the build transform (tilt/placement) in 3D/3dmodel.model.
"""
import zipfile, re, sys, numpy as np
P = sys.argv[1]; OUT = sys.argv[2]
z = zipfile.ZipFile(P)
name = [n for n in z.namelist() if n.startswith('3D/Objects/')][0]
s = z.read(name).decode()
vs = np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', s), dtype=float)
tri = re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"([^/]*)/>', s)
f = np.array([[int(a), int(b), int(c)] for a, b, c, _ in tri], dtype=np.int64)
codes = [(re.search(r'paint_color="([0-9A-Fa-f]*)"', r) or [None, ''])[1] for *_, r in tri]
NS = 8
cache = {}
def decode(code):
    if code in cache: return cache[code]
    nib = [int(ch, 16) for ch in reversed(code)]
    pos = [0]
    w = np.zeros(NS)
    def node(weight):
        c = nib[pos[0]]; pos[0] += 1
        split = c & 3
        if split == 0:
            st = c >> 2
            if st == 3: st = nib[pos[0]] + 3; pos[0] += 1
            w[min(st, NS - 1)] += weight
        else:
            n = split + 1
            for _ in range(n): node(weight / n)
    if code: node(1.0)
    else: w[0] = 1.0
    cache[code] = w; return w
W = np.array([decode(c) for c in codes])
np.savez_compressed(OUT, v=vs, f=f, w=W, split=np.array([len(c) > 2 for c in codes]))
print(len(vs), len(f), 'distinct codes', len(cache), 'subdivided faces', sum(len(c) > 2 for c in codes))
print('state totals', (W.sum(0) / len(f) * 100).round(2))
