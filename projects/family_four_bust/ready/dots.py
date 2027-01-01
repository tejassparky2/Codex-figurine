"""dots.py GCODE PART.npz x,z,r ... : is the white dot of an eye laid in the print paths?  Prints per layer the white (filament place 1) length inside the dot, in mm, front 2 mm of the face, every line type"""
import re, sys, numpy as np
G, N = sys.argv[1], sys.argv[2]; D = [tuple(map(float, a.split(','))) for a in sys.argv[3:]]; W = int(0); x = y = z = 0; t = None; typ = ''; xs, ys, S = [], [], []
for l in open(G, encoding='utf-8', errors='ignore'):
    if l[0] == ';':
        if l.startswith(';Z:'): z = float(l[3:])
        elif l.startswith(';TYPE:'): typ = l[6:].strip()
    elif re.match(r'T\d\s*$', l): t = int(l[1])
    elif l.startswith(('G1', 'G0')):
        m = dict(re.findall(r'([XYE])(-?[\d.]+)', l)); nx, ny = float(m.get('X', x)), float(m.get('Y', y))
        if 'E' in m and float(m['E']) > 0 and ('X' in m or 'Y' in m) and not re.search('upport|ower|rim', typ):
            if z > 1: xs.append(nx); ys.append(ny)
            if any(abs(z - d[1]) < d[2] + .3 for d in D): S.append((z, t, x, y, nx, ny, typ))
        x, y = nx, ny
V = np.load(N)['v']; dx = (min(xs) + max(xs) - V[:, 0].min() - V[:, 0].max()) / 2; dy = (min(ys) + max(ys) - V[:, 1].min() - V[:, 1].max()) / 2
for cx, cz, r in D:
    f = V[(np.abs(V[:, 0] - cx) < .3) & (np.abs(V[:, 2] - cz) < .3)][:, 1].min(); print(f'dot at x {cx:.2f} z {cz:.2f} r {r}  face y {f:.2f}'); hit = 0; want = 0
    for zz in sorted({s[0] for s in S}):
        h = abs(zz - .08 - cz)
        if h > r + .12: continue
        c = 2 * np.sqrt(max(r * r - h * h, 0)); L = {}
        for s in S:
            if s[0] != zz: continue
            a, b = np.array(s[2:4]) - (dx, dy), np.array(s[4:6]) - (dx, dy); n = max(2, int(np.hypot(*(b - a)) / .02)); p = a + (b - a) * np.linspace(0, 1, n)[:, None]; k = (np.abs(p[:, 0] - cx) < r + .1) & (p[:, 1] < f + .75)
            if k.any(): L.setdefault((s[1], s[6]), 0); L[s[1], s[6]] += k.sum() * np.hypot(*(b - a)) / n
        w = sum(v for (q, _), v in L.items() if q == W); hit += w > .2; want += c > .3; print('  z %.2f chord %.2f' % (zz, c), '  white %.2f' % w, {f'{q} {k_}': round(v, 2) for (q, k_), v in L.items()})
    print('   layers with white', hit, 'of', want)
