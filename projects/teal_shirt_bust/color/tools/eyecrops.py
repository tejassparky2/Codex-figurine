"""Clay (normal-shaded) + texture crops of the face camera with a 0.5 mm grid, for tracing eyes / mouth.
usage: eyecrops.py X0 X1 Z0 Z1 name   (face cam: -24..24 x 60..112 at 80 px/mm)"""
import sys, numpy as np
from PIL import Image, ImageDraw
X0f, Z1f, PPM = -24, 112, 80
x0, x1, z0, z1 = map(float, sys.argv[1:5]); name = sys.argv[5]
ids = np.load('r2/face_id.npy'); tex = np.asarray(Image.open('r2/face-tex.png').convert('RGB'))
z = np.load('printable.npz'); V, F = z['v'], z['f']
c0, c1 = int((x0 - X0f)*PPM), int((x1 - X0f)*PPM); r0, r1 = int((Z1f - z1)*PPM), int((Z1f - z0)*PPM)
idc = ids[r0:r1, c0:c1]; T = V[F[np.clip(idc, 0, None)]]
N = np.cross(T[..., 1, :] - T[..., 0, :], T[..., 2, :] - T[..., 0, :]); N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-12
sh = np.clip(0.25 + 0.75*np.clip(N @ np.array([0.35, -0.8, 0.5])/np.linalg.norm([0.35, -0.8, 0.5]), 0, 1), 0, 1)
clay = np.where(idc[..., None] >= 0, (sh[..., None]*np.array([235, 225, 210])), 255).astype('u1')
out = []
for im in (clay, tex[r0:r1, c0:c1]):
    S = 3; I = Image.fromarray(im).resize((im.shape[1]*S//2, im.shape[0]*S//2), Image.NEAREST); d = ImageDraw.Draw(I); pp = PPM*S/2
    for gx in np.arange(np.ceil(x0*2)/2, x1, 0.5):
        px = (gx - x0)*pp; d.line([(px, 0), (px, I.height)], fill=(0, 160, 255) if gx % 1 else (255, 0, 0), width=1)
        if gx % 1 == 0: d.text((px + 2, 2), '%g' % gx, fill=(255, 0, 0))
    for gz in np.arange(np.ceil(z0*2)/2, z1, 0.5):
        py = (z1 - gz)*pp; d.line([(0, py), (I.width, py)], fill=(0, 160, 255) if gz % 1 else (255, 0, 0), width=1)
        if gz % 1 == 0: d.text((2, py + 2), '%g' % gz, fill=(255, 0, 0))
    out.append(np.asarray(I))
Image.fromarray(np.concatenate(out, 0)).save('renders/%s.png' % name); print('ok')
