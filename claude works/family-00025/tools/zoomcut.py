"""zoomclay with a clip box: only faces whose centroid is inside CLIP "x0,x1,y0,y1,z0,z1" are drawn (see under chins,
behind heads). Same args as zoomrgb.py."""
import os, sys, numpy as np
x0, x1, y0, y1, z0, z1 = map(float, os.environ['CLIP'].split(','))
z = np.load(os.environ['MESH']); V, F = z['v'], z['f']; c = V[F].mean(1)
k = (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 1] > y0) & (c[:, 1] < y1) & (c[:, 2] > z0) & (c[:, 2] < z1)
lab = np.load(sys.argv[1])[k]; np.savez('renders/_clip.npz', v=V, f=F[k]); np.save('renders/_clip_lab.npy', lab)
os.environ['MESH'] = 'renders/_clip.npz'; sys.argv[1] = 'renders/_clip_lab.npy'
exec(open(os.path.join(os.path.dirname(__file__), 'zoomclay.py')).read())
