"""Customer request 2026-11-21: write "all about coffee" on the apron. White (T1) on the dark-brown bib, between the
chest strap and the belt, two lines ("all about" / "coffee"), Arial Black so every stroke is >= ~0.5 mm (printable
with a 0.4 mm nozzle). Exact level-set cut (text SDF from a 40 px/mm raster, projected front-on along y) through the
triangles -- surface unchanged. in tools/r3.npz -> out tools/r4.npz.  env FONT, X0/X1/Z0/Z1 (text box, mm)."""
import os, numpy as np, trimesh
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt, map_coordinates, binary_erosion
WHITE, BROWN = 0, 1
z = np.load('tools/r3.npz'); V, F, L = z['v'].astype(float), z['f'].astype(np.int64), z['l'].astype(int)
X0, X1, Z0, Z1 = [float(os.environ.get(k, d)) for k, d in [('X0', '-9.4'), ('X1', '5.8'), ('Z0', '76.8'), ('Z1', '88.4')]]
FONT = os.environ.get('FONT', 'C:/Windows/Fonts/ariblk.ttf'); PPM = 40
W, H = int((X1 - X0) * PPM), int((Z1 - Z0) * PPM)
lines = [('all about', 0.42), ('coffee', 0.58)]                         # share of box height per line
img = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(img); y = 0
for text, share in lines:
    hmax = share * H * 0.86; size = 10
    while True:                                                      # biggest size that fits the box width and line height
        f = ImageFont.truetype(FONT, size + 2); bb = dr.textbbox((0, 0), text, font=f)
        if bb[2] - bb[0] > W * 0.98 or bb[3] - bb[1] > hmax: break
        size += 2
    f = ImageFont.truetype(FONT, size); bb = dr.textbbox((0, 0), text, font=f)
    lh = share * H; dr.text(((W - (bb[2] - bb[0])) / 2 - bb[0], y + (lh - (bb[3] - bb[1])) / 2 - bb[1]), text, font=f, fill=255)
    print('%-10s font %d px = cap-ish height %.2f mm, width %.1f mm' % (text, size, (bb[3] - bb[1]) / PPM, (bb[2] - bb[0]) / PPM)); y += lh
mask = np.asarray(img) > 127
thin = mask & ~binary_erosion(mask, iterations=int(0.25 * PPM)) ; lost = mask.sum() - binary_erosion(mask, iterations=int(0.25 * PPM)).sum()
print('text ink %.1f mm2; strokes thinner than 0.5 mm would vanish under a 0.25 mm erosion: %.0f%% of ink' % (mask.sum() / PPM**2, 100 * (1 - binary_erosion(mask, iterations=int(0.25 * PPM)).sum() / mask.sum())))
Image.fromarray((mask * 255).astype('u1')).save('tools/apron_text_mask.png')
sdf = (distance_transform_edt(~mask) - distance_transform_edt(mask)) / PPM       # mm, < 0 inside the letters
m = trimesh.Trimesh(V, F, process=False); c = m.triangles_center; nr = m.face_normals
# eligible = brown faces on the front-most surface (z-buffer by rays along +y), so seams and creases inside a letter
# are painted too, whatever their normal
gx, gz = np.meshgrid(np.arange(X0 - 0.5, X1 + 0.5, 0.08), np.arange(Z0 - 0.5, Z1 + 0.5, 0.08))
org = np.c_[gx.ravel(), np.full(gx.size, -80.), gz.ravel()]
loc, ri, ti = m.ray.intersects_location(org, np.tile([0, 1., 0], (len(org), 1)), multiple_hits=False)
depth = np.full(gx.size, 1e9); depth[ri] = loc[:, 1]; depth = depth.reshape(gx.shape)
from scipy.ndimage import map_coordinates as mc
dfront = mc(depth, [(c[:, 2] - (Z0 - 0.5)) / 0.08, (c[:, 0] - (X0 - 0.5)) / 0.08], order=0, mode='nearest')
elig = (L == BROWN) & (c[:, 1] - dfront < float(os.environ.get("DEPTH", "1.5"))) & (c[:, 0] > X0 - 1) & (c[:, 0] < X1 + 1) & (c[:, 2] > Z0 - 1) & (c[:, 2] < Z1 + 1)
ev = np.unique(F[elig]); s = np.ones(len(V))
col = (V[ev, 0] - X0) * PPM; row = (Z1 - V[ev, 2]) * PPM
s[ev] = map_coordinates(sdf, [row, col], order=1, mode='constant', cval=1.0)
org=np.array([[x,-80,zz] for x in np.arange(-8.7,-8.2,0.05) for zz in np.arange(86.2,86.6,0.05)])
loc,ri,ti=m.ray.intersects_location(org,np.tile([0,1.,0],(len(org),1)),multiple_hits=False)
bad=ti[L[ti]==1]; print('brown hit faces', len(bad), 'elig', elig[bad].sum())
print('vertex s of first 5:', [s[F[b]].round(3).tolist() for b in bad[:5]])
print('mask at their centroids:', [float(map_coordinates(mask.astype(float), [[(Z1-c[b,2])*PPM],[(c[b,0]-X0)*PPM]], order=0)[0]) for b in bad[:5]])
print('dfront-c', (c[bad,1]-dfront[bad])[:5].round(2))
