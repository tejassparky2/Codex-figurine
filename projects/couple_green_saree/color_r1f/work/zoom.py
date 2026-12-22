"""face-frame zoom crops: grey | flat for one or more npz.  usage: zoom.py out.png a b half yaw,elev ... -- f1.npz [f2.npz]"""
import sys, numpy as np
sys.path.insert(0, 'color_r1e'); import r1e, rv, ffcam
args = sys.argv[1:]; k = args.index('--'); spec, files = args[:k], args[k + 1:]
out, a, b, half = spec[0], float(spec[1]), float(spec[2]), float(spec[3]); views = [tuple(int(x) for x in v.split(',')) for v in spec[4:]]
o, eu, ev, en, _ = r1e.frame('bride')
looks = []
for f in files:
    z = r1e.load(f, 'bride'); looks.append(rv.Look(z['V'], z['f'], z['l']))
tiles = []
for (y, e) in views:
    c = ffcam.cam(o, eu, ev, en, (a, b), half, 500, yaw=y, elev=e, fov_deg=4.0)
    tiles.append(rv.label(ffcam.shot(looks[-1], c, mode='grey'), f'grey y{y} e{e}'))
    for i, lk in enumerate(looks):
        tiles.append(rv.label(ffcam.shot(lk, c, mode='flat'), f'{files[i].split("/")[-1]} y{y} e{e}'))
rv.grid(tiles, 1 + len(looks)).save(out)
