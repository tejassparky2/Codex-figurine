import numpy as np, trimesh, subprocess, sys, os
from PIL import Image, ImageDraw
z = np.load('fixed2b.npz'); V, F = z['v'], z['f'].astype(np.int64)
I = np.load('islands_v7.npz'); comp, ca, lab, vote, cen = I['comp'], I['ca'], I['lab'], I['vote'], I['cen']
NAMES = ['skin', 'black', 'white', 'green', 'yellow']
m = trimesh.Trimesh(V, F, process=False); n = m.face_normals; A = m.area_faces
pairs = {(0, 4), (0, 2), (0, 3), (1, 3), (1, 0), (2, 0)}   # (island label, neighbour) worth a look
sel = [ci for ci in np.flatnonzero((ca > 0.09) & (ca < 2.0)) if (lab[ci], vote[ci].argmax()) in pairs]
ims = []
for ci in sel:
    f = comp == ci; nn = (n[f] * A[f, None]).sum(0); nn /= np.linalg.norm(nn)
    yaw = np.degrees(np.arctan2(-nn[0], -nn[1])); x, y, zz = cen[ci]
    subprocess.run([sys.executable, 'zoomrgb.py', 'rgb_v7a.npy', '_i.png', str(x), str(y), str(zz), '2.5', str(yaw), '80'], env={**os.environ, 'MESH': 'fixed2b.npz'}, check=True)
    im = Image.open('_i.png').resize((300, 300)); d = ImageDraw.Draw(im)
    d.text((4, 4), '%s on %s %.2f (%.1f %.1f %.1f)' % (NAMES[lab[ci]], NAMES[vote[ci].argmax()], ca[ci], x, y, zz), fill=(220, 0, 160))
    d.ellipse((140, 140, 160, 160), outline=(255, 0, 255)); ims.append(im)
cols = 5; rows = (len(ims) + cols - 1) // cols
sheet = Image.new('RGB', (300 * cols, 300 * rows), 'white')
for i, im in enumerate(ims): sheet.paste(im, ((i % cols) * 300, (i // cols) * 300))
sheet.save('island_sheet.png'); print(len(ims), [int(c) for c in sel])
