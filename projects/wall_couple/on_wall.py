"""on_wall.py : both wall figures, true size and true place, through the camera of the owner's own photo (w/done_local.jpg, w/s/cam5.json): head on the Y, couple on the swing with its cords up to the beam.  -> renders/On-the-wall.jpg + crops (local, his room)."""
import os, sys, json, numpy as np, cv2, trimesh; sys.path.insert(0, 'scripts'); import quick_render as Q; from PIL import Image, ImageOps
J, S = 'projects/wall_couple/', 'projects/studio_wall/w/s/'; CAM = os.environ.get('WALLCAM', 'cam5'); q = np.array(json.load(open(S + CAM + '.json'))['q']); way = json.load(open(J + 'way.json')); hx, hy, lean = q[7], q[8], np.radians(q[-1])
XC, SEAT, TAPE, HOOK = float(os.environ.get('WALLX', 1262)), 455., 1., 25.          # middle of the couple and top of the seat (mm from the left film edge / under the beam), foam tape, hook this far from the wall under the beam
PAL = ['#E6BAA8', '#141414', '#FFFFFF', '#01387B', '#1E6FD8', '#4C2C21', '#EFC304', '#C8102E']; V, F, L, n = [], [], [], 0
def add(v, f, l):
    global n; V.append(np.asarray(v, float)); F.append(np.asarray(f) + n); L.append(np.broadcast_to(l, len(f)).astype(int)); n += len(v)
# head + Y in the Y's frame (x right, z up, wall at y 0), turned with the Y
o = np.load('projects/wall_head/color_r1/work/on_y.npz'); h = np.load('projects/wall_head/ready/r2/n.npz'); ny = len(o['v']) - len(np.load('projects/wall_head/color_r1/work/final2.npz')['v']); fy = o['f'][(o['f'] < ny).all(1)]; Y = o['v'][:ny]; top = Y[:, 2].max()
def turn(p, dy=0.): c, s = np.cos(lean), np.sin(lean); return np.c_[hx + p[:, 0] * c + p[:, 2] * s, p[:, 1] - dy, -hy + p[:, 2] * c - p[:, 0] * s]
add(turn(Y), fy, 30); add(turn(h['v'] + [-99., -13.12, top - 5.17], TAPE), h['f'], np.array([0, 1, 2, 7])[h['l']])
d = np.load(J + 'color_r1/work/wall.npz'); mv = np.array([XC, -way['back'] - TAPE, -SEAT - 66.]); add(d['v'] + mv, d['f'], d['l'])
def rope(P, r=1.5, pitch=9.):
    P = np.array(P, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.arange(0, s[-1], .6); C = np.c_[[np.interp(t, s, P[:, k]) for k in range(3)]].T
    for i in range(3):
        a = 2 * np.pi * (t / pitch + i / 3); c = C + np.c_[.88 * np.cos(a), .88 * np.sin(a), 0 * a]; m = 10; g = np.linspace(0, 2 * np.pi, m, endpoint=False); X = (c[:, None] + .95 * np.c_[np.cos(g), np.sin(g), 0 * g][None]).reshape(-1, 3); k = np.arange(len(t) - 1)[:, None] * m; j = np.arange(m)[None]; A, B = (k + j).ravel(), (k + (j + 1) % m).ravel(); add(X, np.r_[np.c_[A, B, B + m], np.c_[A, B + m, A + m]], 6)
for w in way['way'].values():
    a, b = np.array(w['arm_top']) + mv, np.array(w['arm_low']) + mv; s = np.array([*w['seat'], 0.]) + mv; hook = np.array([a[0], -HOOK, 0.]); rope([[s[0], s[1], -SEAT - 24], [s[0], s[1], -SEAT], b, a, hook]); k = trimesh.creation.icosphere(2, 3.4); add(k.vertices + [s[0], s[1], -SEAT - 21.5], k.faces, 6)
    k = trimesh.creation.cylinder(5, 6); add(k.vertices + hook - [0, 0, 3], k.faces, 2); w['lean'] = float(np.degrees(np.arctan2(-a[1] - HOOK, -a[2]))); w['free'] = float(np.linalg.norm(hook - a))
print({k: {j: np.round(w[j], 1) for j in ('lean', 'free', 'wall')} for k, w in way['way'].items()})
V, F, L = np.vstack(V), np.vstack(F), np.concatenate(L); np.savez(J + 'color_r1/work/scene.npz', v=V, f=F, l=L)
if __name__ == '__main__':
    im = np.array(ImageOps.exif_transpose(Image.open('projects/studio_wall/w/' + dict(cam5='done_local.jpg', cam7='photo7_local.jpg')[CAM])).convert('RGB').resize((3318, 4424) if CAM == 'cam7' else (1659, 2212), 3)); H, W = im.shape[:2]; St = Q.Studio(V, F, L, PAL + ['#000000'] * 22 + ['#FF00FF'], 6, sm=12288); R = cv2.Rodrigues(q[:3])[0]
    def cam(c):          # p = scene point - c ; photo camera: R (X-650, Y-600, -o) + t with X = x, Y = -z, o = -y
        A = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.]]); K = R @ A; t = R @ (A @ np.asarray(c, float) - [650, 600, 0]) + q[3:6]; E = np.c_[K, t]; f = q[6]; ne, fa = 200., 6000.
        M = np.array([f / 750 * E[0], -f / 1000 * E[1], (fa + ne) / (fa - ne) * E[2], E[2]]); M[2, 3] -= 2 * fa * ne / (fa - ne); return M, -K.T @ t
    a, k = St.shot(0, None, W, H, ss=2, cam=cam); m = cv2.erode(((k > .5) & (k < 30)).astype(np.float32), np.ones((3, 3))); m = cv2.resize(m, (W, H), interpolation=cv2.INTER_AREA); a = np.asarray(a).astype(np.float32) / 255
    lin = lambda x: np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4); enc = lambda o: np.where(o <= .0031308, o * 12.92, 1.055 * np.clip(o, 1e-6, None) ** (1 / 2.4) - .055); B = lin(im / 255.); fg = lin(a); e = cv2.erode((m > .999).astype(np.uint8), np.ones((3, 3))) > 0; z_ = W / 1659
    mm = cv2.GaussianBlur(m, (0, 0), .6 * z_)[..., None]; pre = cv2.GaussianBlur((np.where(m[..., None] > .5, fg, 0) * m[..., None]).astype(np.float32), (0, 0), .6 * z_); sh = cv2.GaussianBlur(cv2.warpAffine(m, np.float32([[1, 0, 9 * z_], [0, 1, 12 * z_]]), (W, H)), (0, 0), 7 * z_)[..., None]; o = B * (1 - .6 * sh * (1 - mm)) * (1 - mm) + pre * dict(cam5=.82, cam7=.86)[CAM]
    P = Image.fromarray((enc(o).clip(0, 1) * 255 + .5).astype(np.uint8)); n = '' if CAM == 'cam5' else '-front'; P.save(J + f'renders/On-the-wall{n}.jpg', quality=92); P.crop((430, 0, W, 900) if CAM == 'cam5' else (420, 660, 2960, 2240)).save(J + f'renders/On-the-wall{n}-close.jpg', quality=93)
