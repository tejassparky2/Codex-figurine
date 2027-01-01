"""eye_print.py OUT.jpg : what the print paths really put on the front of the eyes (colour per layer and place, front-most line), beside the approved picture"""
import json, re, sys, numpy as np; from PIL import Image, ImageDraw, ImageFont
R = 'projects/family_four_bust/'; W = {a: [q * 150 / 130 for q in b] for a, b in json.load(open(R + 'color_r1/dot/iris.json')).items()}; PAL = dict(small=['#FFFFFF', '#0B5D3B', '#E6BAA8', '#0E0E10'], mother=['#FFFFFF', '#BB1D11', '#E6BAA8', '#0E0E10'], father=['#FFFFFF', '#8C979D', '#E6BAA8', '#0E0E10']); T = [('small', 'b2R', 'b2L', 'Small boy'), ('mother', 'mR', 'mL', 'Mother'), ('father', 'dR', 'dL', 'Father'), ('father', 'b1R', 'b1L', 'Older boy')]; G = {}
T = [q for q in T if len(sys.argv) < 3 or q[0] in sys.argv[2].split(",")]
def read(k):
    V = np.load(R + f'ready/s150/{k}/n.npz')['v']; x = y = z = 0; t = 0; typ = ''; S, xs, ys = [], [], []; zz = [W[e][1] for q in T if q[0] == k for e in q[1:3]]; lo, hi = min(zz) - 4, max(zz) + 4
    for l in open(R + f'ready/s150/{k}/slice/plate_1.gcode', encoding='utf-8', errors='ignore'):
        if l[0] == ';':
            if l.startswith(';Z:'): z = float(l[3:])
            elif l.startswith(';TYPE:'): typ = l[6:].strip()
        elif re.match(r'T\d\s*$', l): t = int(l[1])
        elif l.startswith(('G1', 'G0')):
            m = dict(re.findall(r'([XYE])(-?[\d.]+)', l)); nx, ny = float(m.get('X', x)), float(m.get('Y', y))
            if 'E' in m and float(m['E']) > 0 and ('X' in m or 'Y' in m) and not re.search('upport|ower|rim', typ):
                if z > 1: xs.append(nx); ys.append(ny)
                if lo < z < hi: S.append((z, t, x, y, nx, ny))
            x, y = nx, ny
    return np.array(S), (min(xs) + max(xs) - V[:, 0].min() - V[:, 0].max()) / 2, (min(ys) + max(ys) - V[:, 1].min() - V[:, 1].max()) / 2
H = 9.6; px = 110; I = Image.new('RGB', (int(2 * H * px) // 2, 0)); rows = []
for k, a, b, name in T:
    if k not in G: G[k] = read(k)
    S, dx, dy = G[k]; cx, cz = (np.array(W[a][:2]) + W[b][:2]) / 2; q = int(2 * H / .02); im = np.full((int(7.2 / .16), q, 3), 245, np.uint8); pal = [tuple(bytes.fromhex(h[1:])) for h in PAL[k]]
    for zt in np.unique(S[:, 0]):
        r = int(np.floor((zt - .08 - (cz - 3.6)) / .16))
        if not 0 <= r < len(im): continue
        s = S[S[:, 0] == zt]; yy = np.full(q, 9e9); tt = np.full(q, -1)
        for _, t, x0, y0, x1, y1 in s:
            n = max(2, int(np.hypot(x1 - x0, y1 - y0) / .02)); X = np.linspace(x0, x1, n) - dx - cx + H; Y = np.linspace(y0, y1, n) - dy; i = (X / .02).astype(int)
            for o in range(-10, 11):
                j = i + o; g = (j >= 0) & (j < q); yo = Y - np.sqrt(max(.21 ** 2 - (o * .02) ** 2, 0)); jj, yv = j[g], yo[g]; ord_ = np.argsort(-yv); jj, yv = jj[ord_], yv[ord_]; best = yv < yy[jj]; yy[jj[best]] = yv[best]; tt[jj[best]] = t
        im[len(im) - 1 - r] = [pal[int(v)] if v >= 0 else (245, 245, 245) for v in tt]
    rows.append((name, Image.fromarray(im).resize((1100, int(1100 * 7.2 / (2 * H))), 0)))
O = Image.new('RGB', (1100, sum(r.size[1] + 50 for _, r in rows)), 'white'); d = ImageDraw.Draw(O); y = 0
for n, r in rows: d.text((14, y + 4), n + ': as the printer lays it, layer by layer', font=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf', 30), fill=(20, 20, 20)); O.paste(r, (0, y + 50)); y += r.size[1] + 50
O.save(sys.argv[1], quality=94); print(O.size)
