"""check_pics.py DIR : what the owner looks at before the print files: 8 sides, close-ups of the four faces and hands, and a turning video, all from the glued FINAL parts"""
import sys, subprocess, numpy as np; sys.path[:0] = ['scripts', 'scripts/qa']; import quick_render as Q, review_crops as RC; from PIL import Image, ImageDraw, ImageFont
D = sys.argv[1]; R = 'projects/family_four_bust/renders/r1/'; n, h = RC.hexes(open('projects/family_four_bust/color_r1/pal.txt').read().strip()); V, F, L, c = [], [], [], 0; f = lambda s: ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf', s)
for k in ('father', 'mother', 'small'): z = np.load(f'{D}/{k}.npz'); V.append(z['v']); F.append(z['f'] + c); L.append(z['l']); c += len(z['v'])
S = Q.Studio(np.concatenate(V).astype(np.float32), np.concatenate(F).astype(np.int64), np.concatenate(L).astype(int), h, 6)
def sheet(T, w, hh, out):
    W = Image.new('RGB', (2 * w, (hh + 50) * ((len(T) + 1) // 2)), 'white'); d = ImageDraw.Draw(W)
    for i, (t, im) in enumerate(T): x, y = i % 2 * w, i // 2 * (hh + 50); W.paste(im, (x, y + 50)); d.text((x + 16, y + 4), t, font=f(34), fill=(20, 20, 20))
    W.save(out, quality=92); print(out, W.size)
if 'video' not in sys.argv:
    sheet([(t, S.shot(y, None, 1000, 760, elev=e)) for t, y, e in (('Front', 0, 0), ('Front, turned left', 35, 5), ('Front, turned right', -35, 5), ('Left side', 90, 5), ('Right side', -90, 5), ('Back', 180, 8), ('Back, turned', 145, 8), ('Back, other way', -145, 8))], 1000, 760, R + 'Family-check-all-sides.jpg')
    C = lambda y, e, x, d_, zz, q: S.shot(y, [x - q, x + q, d_ - q, d_ + q, zz - q, zz + q], 1000, 1000, margin=-.25, elev=e)
    sheet([('Older boy', C(0, 0, -59, -20, 97, 24)), ('Father', C(0, 0, -17, -10, 104, 26)), ('Mother', C(0, 0, 27, -16, 90, 26)), ('Small boy', C(0, 0, 70, -18, 61, 23)), ("Father's hand on the mother", C(0, 15, 48, -12, 70, 18)), ("Mother's hand on the small boy", C(-40, 5, 90, -6, 24, 18))], 1000, 1000, R + 'Family-check-close.jpg')
else:
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x860', '-r', '24', '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', R + 'Family-check-turning.mp4'], stdin=subprocess.PIPE)
    for i in range(216): a = S.shot(i * 360 / 216, None, 1080, 860, fast=True, elev=6); p.stdin.write(np.asarray(a.convert('RGB')).tobytes())
    p.stdin.close(); print('video', p.wait())
