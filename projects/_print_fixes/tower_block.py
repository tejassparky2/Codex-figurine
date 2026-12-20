"""tower_block.py OUT.stl : replacement prime tower for a print whose tower fell (kick girl 2026-12-20).
Top 31.1 x 29.4 mm (the tower's footprint at layer 714: X 224.3-255.4, Y 42.1-71.5), height 114.2 mm (tower top 114.44, next
layer 114.6), widened over the bottom 40 mm to 45 x 43 mm so it cannot tip. Print flat on the A1, glue to the U1 plate at that spot."""
import sys, numpy as np, struct
H, ZM = 114.2, 40.0; tw, td = 31.1, 29.4; bw, bd = 45.0, 43.0
def rect(w, d, z): return [(-w/2, -d/2, z), (w/2, -d/2, z), (w/2, d/2, z), (-w/2, d/2, z)]
V = np.array(rect(bw, bd, 0) + rect(tw, td, ZM) + rect(tw, td, H))
F = [(0, 2, 1), (0, 3, 2), (8, 9, 10), (8, 10, 11)]
for r in (0, 4):
    for i in range(4):
        a, b = r + i, r + (i + 1) % 4; F += [(a, b, b + 4), (a, b + 4, a + 4)]
with open(sys.argv[1], 'wb') as f:
    f.write(b'tower block'.ljust(80, b' ')); f.write(struct.pack('<I', len(F)))
    for t in F:
        p = V[list(t)]; n = np.cross(p[1] - p[0], p[2] - p[0]); n /= np.linalg.norm(n)
        f.write(struct.pack('<12fH', *n, *p.ravel(), 0))
print('wrote', sys.argv[1], 'height', H)
