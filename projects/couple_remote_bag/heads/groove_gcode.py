"""groove_gcode.py GCODE : measures the spring groove as it will be printed (walls in the G-code minus half a line) for every holder: mouth, foot, pin, and the thinnest wall outside it."""
import sys, re, json, numpy as np
t = open(sys.argv[1], errors='ignore').read().splitlines(); W = json.load(open('projects/couple_remote_bag/heads/a1/w/where.json')); x = y = z = 0.; w = .42; ty = ''; S = {}
for l in t:
    if l.startswith('; Z_HEIGHT:'): z = float(l.split(':')[1])
    elif l.startswith('; FEATURE:'): ty = l.split(':')[1].strip()
    elif l.startswith('; LINE_WIDTH:'): w = float(l.split(':')[1])
    elif re.match(r'G[0123] ', l):
        q = dict((a[0], float(a[1:])) for a in l.split(';')[0].split()[1:] if re.match(r'^[XYEIJ]-?[\d.]+$', a)); nx, ny = q.get('X', x), q.get('Y', y)
        if q.get('E', 0) > 0 and 'wall' in ty.lower():
            P = [(x, y), (nx, ny)]
            if l[1] in '23' and 'I' in q:
                c = np.array([x + q['I'], y + q['J']]); r = np.hypot(x - c[0], y - c[1]); a, b = np.arctan2(y - c[1], x - c[0]), np.arctan2(ny - c[1], nx - c[0]); b += 2 * np.pi * ((l[1] == '3' and b <= a) - (l[1] == '2' and b >= a)); P = [(c[0] + r * np.cos(s), c[1] + r * np.sin(s)) for s in np.linspace(a, b, 24)]
            else: P = [(x + (nx - x) * s, y + (ny - y) * s) for s in np.linspace(0, 1, 8)]
            S.setdefault(round(z, 2), []).extend((p[0] - 128, p[1] - 128, w) for p in P)
        x, y = nx, ny
def rings(cx, cy, h):
    k = min(S, key=lambda q: abs(q - h)); A = np.array(S[k]); r = np.hypot(A[:, 0] - cx, A[:, 1] - cy); m = r < 7.2; r, ww = r[m], A[m, 2]; pin = r[r < 4.35]; out = r[(r > 4.35)]; wi, wo = ww[r < 4.35], ww[r > 4.35]; i, o = pin.argmax(), out.argmin(); return 2 * (pin[i] + wi[i] / 2), 2 * (out[o] - wo[o] / 2), 2 * (out.max() + wo[out.argmax()] / 2)
for n, (cx, cy, h) in W.items():
    a, b = rings(cx, cy, h - 1.4), rings(cx, cy, h - 3.0); print(f'{n}: mouth {a[0]:.2f} - {a[1]:.2f} mm (wanted 7.60 - 10.00) | foot {b[0]:.2f} - {b[1]:.2f} (6.80 - 10.80) | outside {a[2]:.2f}')
