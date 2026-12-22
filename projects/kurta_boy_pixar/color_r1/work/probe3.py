import numpy as np
from scipy import ndimage as ndi
from PIL import Image
X0, Z1, PPM = -26, 126, 80
cls = np.load('r2/face_cls.npy')
out = []
for nm, (x0, x1, z0, z1) in {'R': (-15.5, -2.5, 103.0, 113.0), 'L': (1.5, 16.5, 105.0, 116.0)}.items():
    res = np.load('r2/eye_res_%s.npy' % nm); y, x, zz = np.load('r2/eye_depth_%s.npy' % nm)
    c0, c1 = int((x0 - X0)*PPM), int((x1 - X0)*PPM); r0, r1 = int((Z1 - z1)*PPM), int((Z1 - z0)*PPM)
    cl = cls[r0:r1, c0:c1]
    O = np.isin(cl, [1, 2]); lb, _ = ndi.label(O); sz = np.bincount(lb.ravel()); sz[0] = 0; O = ndi.binary_fill_holes(lb == sz.argmax())
    r = ndi.gaussian_filter(np.nan_to_num(res, nan=5), 0.05*PPM)
    gz, gx = np.gradient(r); G = np.hypot(gx, gz)*PPM
    sh = np.clip(0.5 + 3*(np.gradient(ndi.gaussian_filter(np.nan_to_num(y, nan=0), 1.5))[1]), 0, 1)
    rgb = np.stack([sh]*3, -1)
    for thr, colr in ((1.0, [1, 0, 0]), (1.5, [0, 0, 1]), (2.0, [1, 0.5, 0])):
        Od = ndi.binary_dilation(O, iterations=int(0.05*PPM))
        cand = (G < thr) & Od
        lb2, _ = ndi.label(cand); cy, cx = np.argwhere(O).mean(0).astype(int)
        # seed = biggest component overlapping the core of O
        core = ndi.binary_erosion(O, iterations=int(0.6*PPM))
        ids_ = np.bincount(lb2[core]); ids_[0] = 0; op = ndi.binary_fill_holes(lb2 == ids_.argmax())
        dk = np.hypot(*np.mgrid[-16:17, -16:17]) <= 16; op = ndi.binary_opening(np.pad(op, 20), structure=dk)[20:-20, 20:-20]
        lb3, _ = ndi.label(op); sz3 = np.bincount(lb3.ravel()); sz3[0] = 0; op = lb3 == sz3.argmax()
        edge = op ^ ndi.binary_erosion(op, iterations=2)
        rgb[edge] = colr
        print(nm, thr, 'opening mm2 %.2f (texture O %.2f)' % (op.sum()/PPM**2, O.sum()/PPM**2))
        np.save('r2/eye_open_%s_%g.npy' % (nm, thr), op)
    edge = O ^ ndi.binary_erosion(O, iterations=2); rgb[edge] = [0, 0.7, 0]
    out.append(Image.fromarray((rgb*255).astype('u1')))
w = sum(i.width for i in out); h = max(i.height for i in out); c = Image.new('RGB', (w, h), 'white'); xo = 0
for i in out: c.paste(i, (xo, 0)); xo += i.width
c.resize((w*2//3, h*2//3)).save('chk/eye_open.png')
