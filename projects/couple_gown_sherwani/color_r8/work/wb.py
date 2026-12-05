"""r8 workbench: a crop of a part (cached), edits on it, grey | before | after close-ups of the crop alone.
    from wb import crop_of, show
    sub = crop_of('groom', (15, -10.5, 104.6), 6.0)      # dict v f l cap src protect (+ fid vid of the full part)
    show('work/x.jpg', sub, sub2, (x, y, z), half, yaws=(20, 0, -35, 35, -60, 60, -90, 90))
Run from color_r8 (PYTHONPATH=../../..;../../../scripts)."""
import os, sys, hashlib
import numpy as np, cv2
sys.path.insert(0, '.')
import r6
import speed
from look import Look, label

SRC = os.environ.get('R8_SRC', '../color_r7/out')
_PARTS = {}


def part(p):
    if p not in _PARTS:
        _PARTS[p] = r6.load(f'{SRC}/{p}.npz')
    return _PARTS[p]


def crop_of(p, c, r):
    key = hashlib.md5(f'{SRC}|{p}|{c}|{r}'.encode()).hexdigest()[:10]
    fn = f'work/crops/{p}_{key}.npz'
    if os.path.exists(fn):
        z = np.load(fn); return {k: z[k] for k in z.files}
    d = part(p)
    cen = speed.face_geometry(d['v'], d['f'])[0]
    Vs, Fs, fid, vid = speed.crop(d['v'], d['f'], c, r, cen)
    sub = {'v': Vs, 'f': Fs.astype(np.int64), 'fid': fid, 'vid': vid}
    for k in ('l', 'cap', 'src', 'protect'):
        sub[k] = d[k][fid]
    os.makedirs('work/crops', exist_ok=True)
    np.savez(fn, **sub)
    return sub


def show(out, before, after, p, half, yaws=(20, 0, -35, 35, -60, 60, -90, 90), W=260, elev=0, extra=None):
    """rows: grey (after geometry), before flat, after flat [, extra rows (name, sub) flat]"""
    lb = Look(before['v'], before['f'], before['l']); la = Look(after['v'], after['f'], after['l'])
    rows = [('grey', la, 'grey'), ('before', lb, 'flat'), ('after', la, 'flat')]
    if extra:
        for nm, s in extra:
            rows.append((nm, Look(s['v'], s['f'], s['l']), 'flat'))
    img = []
    for nm, lk, mode in rows:
        img.append(np.concatenate([label(lk.shot(p, half, y, elev, W, mode)[0], f'{nm} y{int(y)}') for y in yaws], 1))
    cv2.imwrite(out, np.concatenate(img, 0), [cv2.IMWRITE_JPEG_QUALITY, 88])
    return out


def ovl(out, sub, p, half, yaws=(20, 0), W=420, elev=0):
    lk = Look(sub['v'], sub['f'], sub['l']); r = []
    for y in yaws:
        g = lk.shot(p, half, y, elev, W, 'grey')[0].copy(); f = lk.shot(p, half, y, elev, W, 'flat')[0].astype(int)
        e = (np.abs(np.diff(f, axis=0, prepend=f[:1])).sum(2) > 40) | (np.abs(np.diff(f, axis=1, prepend=f[:, :1])).sum(2) > 40)
        g[e] = (0, 0, 255); r.append(label(g, f'y{int(y)}'))
        r.append(label(lk.shot(p, half, y, elev, W, 'flat')[0], f'flat y{int(y)}'))
    cv2.imwrite(out, np.concatenate(r, 1), [cv2.IMWRITE_JPEG_QUALITY, 90])
    return out
