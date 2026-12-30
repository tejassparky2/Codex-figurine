"""air_lines.py G.gcode [--max 20] : walls printed over nothing (Bambu / Orca "Overhang wall"), added up per place (12 mm cells) and layer.  For small parts WITHOUT supports.
Why: kit v7 of order 61 passed new_islands.py (every patch touched something) and first_layer.py (looks at layers 2-5 only), yet each pin had 50-127 mm of wall in the air over a 0.9 mm pocket on layer 6 (found 30 Dec 2026).
WARN (exit 1) when one place has more than --max mm on one layer.  Files with tree supports: read the list, a wall over a support also counts."""
import re, sys, collections, math
p = sys.argv[1]; mx = float(sys.argv[sys.argv.index('--max') + 1]) if '--max' in sys.argv else 20.; num = re.compile(r'([XYZEIJ])(-?\d*\.?\d+)'); x = y = z = 0.; typ = ''; C = collections.Counter()
for l in open(p, errors='ignore'):
    if l[0] == ';':
        if l.startswith('; FEATURE:'): typ = l[10:].strip()
        elif l.startswith(';TYPE:'): typ = l[6:].strip()
        elif l.startswith('; Z_HEIGHT:'): z = float(l[11:])
        elif l.startswith(';Z:'): z = float(l[3:])
    elif l[:3] in ('G0 ', 'G1 ', 'G2 ', 'G3 '):
        q = dict(num.findall(l.split(';')[0])); X, Y = float(q.get('X', x)), float(q.get('Y', y))
        if typ == 'Overhang wall' and float(q.get('E', 0)) > 0: C[(round((x + X) / 24), round((y + Y) / 24), round(z, 2))] += math.hypot(X - x, Y - y)
        x, y = X, Y
B = [(v, k) for k, v in C.items() if v > mx]; print(f'walls over nothing: {sum(C.values()):.0f} mm in all, {len(B)} places over {mx:.0f} mm'); [print(f'  {v:.0f} mm at x {12 * k[0]} y {12 * k[1]} height {k[2]}') for v, k in sorted(B, reverse=True)[:12]]
print('WARN: give the pocket a steep roof or turn the part' if B else 'ok'); sys.exit(bool(B))
