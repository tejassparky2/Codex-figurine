"""Side cross-section of both heads through the kiss plane, with a 2 mm grid.

A rendered three-quarter view cannot tell 'touching' from '5 mm apart' -- the
v3 face render looked like contact and the measured gap was 5.8 mm. A slab
through the centre plane, drawn to scale, can.
"""
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw
J = Path(__file__).resolve().parent
OUT = sys.argv[1] if len(sys.argv) > 1 else str(J/'profile.png')
SUF = sys.argv[2] if len(sys.argv) > 2 else '_r'
X0, HALF = 0.3, 1.2            # slab centre and half-width in x
Y0, Y1, Z0, Z1 = -34.0, 10.0, 104.0, 151.0
S = 22                          # px per mm
W, H = int((Y1-Y0)*S), int((Z1-Z0)*S)
img = Image.new('RGB', (W, H), (245,245,245)); dr = ImageDraw.Draw(img)
for y in np.arange(np.ceil(Y0/2)*2, Y1, 2):
    x = int((y-Y0)*S); dr.line([(x,0),(x,H)], fill=(225,225,225) if y % 10 else (190,190,190))
for z in np.arange(np.ceil(Z0/2)*2, Z1, 2):
    yy = int((Z1-z)*S); dr.line([(0,yy),(W,yy)], fill=(225,225,225) if z % 10 else (190,190,190))
    if z % 10 == 0: dr.text((4, yy+2), 'z %d' % z, fill=(90,90,90))
for who in ('bride', 'groom'):
    d = np.load(J/('%s%s.npz' % (who, SUF))); v, c = d['v'], d['c']
    m = (np.abs(v[:,0]-X0) < HALF) & (v[:,1] > Y0) & (v[:,1] < Y1) & (v[:,2] > Z0) & (v[:,2] < Z1)
    px = ((v[m,1]-Y0)*S).astype(int); py = ((Z1-v[m,2])*S).astype(int)
    col = np.clip(c[m],0,255).astype(np.uint8)
    a = np.array(img)
    for dx in (0,1):
        for dy in (0,1):
            a[np.clip(py+dy,0,H-1), np.clip(px+dx,0,W-1)] = col
    img = Image.fromarray(a); dr = ImageDraw.Draw(img)
dr.text((6, H-18), 'slab |x-%.1f| < %.1f mm   y ->   (bride left, groom right)   grid 2 mm' % (X0, HALF), fill=(60,60,60))
img.save(OUT); print('wrote', OUT, img.size)
