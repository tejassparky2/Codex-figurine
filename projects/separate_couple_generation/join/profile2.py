"""Cross-section through the groom's own facing plane, one panel per offset.

Bride drawn in her texture colours; groom drawn in solid black, so the two
surfaces cannot be confused. Horizontal axis is distance along the groom's
facing direction (toward the bride), vertical is z.
"""
from pathlib import Path
import sys, json
import numpy as np
from PIL import Image, ImageDraw
J = Path(__file__).resolve().parent
SUF = sys.argv[1] if len(sys.argv) > 1 else '_r'
OUT = sys.argv[2] if len(sys.argv) > 2 else str(J/'profile2.png')
lm = json.loads((J/'landmarks.json').read_text())
fg = np.array(lm['groom_facing']); n = np.array([fg[1], -fg[0], 0.0])   # horizontal normal
G = np.load(J/('groom%s.npz' % SUF)); B = np.load(J/('bride%s.npz' % SUF))
gc0 = np.array(lm['groom_head_centroid'])
U0, U1, Z0, Z1 = float(sys.argv[3]) if len(sys.argv)>3 else -26.0, float(sys.argv[4]) if len(sys.argv)>4 else 12.0, float(sys.argv[5]) if len(sys.argv)>5 else 108.0, float(sys.argv[6]) if len(sys.argv)>6 else 150.0
S = int(sys.argv[7]) if len(sys.argv)>7 else 16; HALF = 0.9
panels = []
OFFS = [float(x) for x in sys.argv[8].split(',')] if len(sys.argv)>8 else [-4.0,-2.0,0.0,2.0,4.0]
for off in OFFS:
    W, H = int((U1-U0)*S), int((Z1-Z0)*S)
    img = Image.new('RGB', (W, H), (247,247,247)); dr = ImageDraw.Draw(img)
    for u in np.arange(np.ceil(U0/2)*2, U1, 2):
        x = int((u-U0)*S); dr.line([(x,0),(x,H)], fill=(228,228,228) if u % 10 else (196,196,196))
    for z in np.arange(np.ceil(Z0/2)*2, Z1, 2):
        y = int((Z1-z)*S); dr.line([(0,y),(W,y)], fill=(228,228,228) if z % 10 else (196,196,196))
        if z % 10 == 0: dr.text((3, y+2), '%d' % z, fill=(110,110,110))
    a = np.array(img)
    c0 = gc0 @ n + off
    for who, D in (('bride', B), ('groom', G)):
        v = D['v']; s = v @ n
        m = (np.abs(s - c0) < HALF) & (v[:,2] > Z0) & (v[:,2] < Z1)
        u = (v[m] - gc0) @ fg; uu = -u          # positive toward... the bride is at +fg; flip so groom on right
        u = -(v[m] @ fg) + gc0 @ fg + 0.0
        px = ((u - U0)*S).astype(int); py = ((Z1 - v[m,2])*S).astype(int)
        ok = (px >= 0) & (px < W-1) & (py >= 0) & (py < H-1)
        col = (np.clip(D['c'][m]*0.55,0,255)).astype(np.uint8) if who == 'groom' else np.clip(D['c'][m],0,255).astype(np.uint8)
        for dx in (0,1):
            for dy in (0,1):
                a[py[ok]+dy, px[ok]+dx] = col[ok]
    img = Image.fromarray(a); dr = ImageDraw.Draw(img)
    dr.rectangle([0,0,W,16], fill=(255,255,255))
    dr.text((4,2), 'offset %+.1f mm   groom DARKENED   bride bright   grid 2 mm' % off, fill=(0,0,0))
    panels.append(img)
W = sum(p.width for p in panels); H = panels[0].height
out = Image.new('RGB', (W, H), (255,255,255)); x = 0
for p in panels: out.paste(p, (x, 0)); x += p.width
out.save(OUT); print('wrote', OUT, out.size)
