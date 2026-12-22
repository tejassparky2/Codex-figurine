"""measure the art (approved/couple_green_saree_v2.png) round her eyes: brow centreline + thickness per column, eye
corners, iris; at 8x bicubic."""
import numpy as np, json
from PIL import Image
from scipy import ndimage as ndi
S = 8; X0, Y0, X1, Y1 = 360, 98, 434, 130
im = Image.open('approved/couple_green_saree_v2.png').convert('RGB').crop((X0, Y0, X1, Y1))
im = im.resize((im.width * S, im.height * S), Image.BICUBIC)
a = np.asarray(im).astype(float); lum = a @ [0.299, 0.587, 0.114]
def px2art(x, y): return X0 + (x + 0.5) / S - 0.5, Y0 + (y + 0.5) / S - 0.5
out = {}
# brows: per column, darkness profile in y art 103..114.5
for nm, (xa, xb) in (('brow_L', (364, 390)), ('brow_R', (398, 430))):
    cols = []
    for x in range(int((xa - X0) * S), int((xb - X0) * S)):
        ys = np.arange(int((103 - Y0) * S), int((114.5 - Y0) * S))
        p = lum[ys, x]; base = np.percentile(lum[int((99 - Y0) * S):int((116 - Y0) * S), x], 85)
        dk = np.clip(base - p, 0, None)
        if dk.max() < 35: continue
        thr = dk > 0.5 * dk.max()
        lb, n = ndi.label(thr); k = lb[np.argmax(dk)]; m = lb == k
        yc = (ys[m] * dk[m]).sum() / dk[m].sum()
        ax, ay = px2art(x, yc)
        cols.append([round(ax, 2), round(ay, 2), round(m.sum() / S, 2), round(float(dk.max()), 1)])
    out[nm] = cols
json.dump(out, open('color_r1f/work/art_meas.json', 'w'))
for k, v in out.items():
    print(k, len(v))
    for r in v[::4]: print('  ', r)
