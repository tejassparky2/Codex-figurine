"""kurta_boy_pixar LIT review renders (filament colours with light and shade, plain light background; memory
previews-normal-not-shadow), built on the shared helper projects/couple_green_saree/color_r1/rv.py.
usage: r_lit.py final.npz OUTDIR TAG [--check]   (labels 0 skin 1 black 2 white 3 brown)
Writes TAG_hero_front.png, TAG_turnaround.jpg (0/90/180/270 one locked lens), TAG_face.jpg (yaw 0/+-35/+-60, 42 px/mm),
TAG_face_vs_art.jpg; --check adds grey-clay + lit eye/brow close-ups (90 px/mm) and elevation views for the worker."""
import sys, math, json
from pathlib import Path
import numpy as np
from PIL import Image
ROOT = Path(r'C:\Users\tejas\Documents\figurines')
sys.path.insert(0, str(ROOT / 'projects/couple_green_saree/color_r1'))
import rv
HEX = ['#DEA485', '#141416', '#F4F4F4', '#4C2C21', '#FF00FF', '#00FFFF', '#B9B9B9']   # preview skin = printed Apricot
z = np.load(sys.argv[1]); OUT = Path(sys.argv[2]); TAG = sys.argv[3]; CHECK = '--check' in sys.argv
OUT.mkdir(parents=True, exist_ok=True)
V = z['v'].astype(np.float32); F = z['f'].astype(np.int64); L = z['l'].astype(np.int16)
lk = rv.Look(V, F, L, HEX)
lo, hi = V.min(0), V.max(0); cen = (lo + hi) / 2; half = float((hi[2] - lo[2]) / 2 * 1.03)
im, _ = lk.shot(cen, half, 0, 0, 1100, mode='lit', Hh=1500); im.convert('RGB').save(OUT / f'{TAG}_hero_front.png')
rv.turnaround(lk, yaws=(0, 90, 180, 270), W=620, Hh=1000, mode='lit', centre=cen, half=half,
              title='lit ').convert('RGB').save(OUT / f'{TAG}_turnaround.jpg', quality=92)
hd = json.load(open(ROOT / 'projects/kurta_boy_pixar/intake/measure.json'))['heads']['person1']
o = np.asarray(hd['origin']); n = np.asarray(hd['normal']); up = np.asarray(hd['up'])
Y0 = math.degrees(math.atan2(-n[0], -n[1]))          # yaw that looks straight at the face
fc = o + np.array([0, 0, 1.0]); FH = 17.0               # 34 mm window, 1430 px -> 42 px/mm
tiles = []
for yw in (0, -35, 35, -60, 60):
    im, _ = lk.shot(fc, FH, Y0 + yw, 0, 1430, mode='lit'); tiles.append(rv.label(im, f'lit yaw {yw:+d} (42 px/mm)'))
rv.grid(tiles, 3).convert('RGB').save(OUT / f'{TAG}_face.jpg', quality=92)
art = Image.open(ROOT / 'projects/kurta_boy_pixar/approved/kurta_boy_4k.png').convert('RGB')
a = art.crop((560, 560, 1500, 1500)).resize((1000, 1000))
im, _ = lk.shot(fc, FH, Y0, 0, 1000, mode='lit'); g, _ = lk.shot(fc, FH, Y0, 0, 1000, mode='grey')
rv.grid([rv.label(a, 'approved art'), rv.label(im.convert('RGB'), 'r1 lit (face-on)'), rv.label(g.convert('RGB'), 'grey clay')], 3
        ).save(OUT / f'{TAG}_face_vs_art.jpg', quality=92)
if CHECK:
    t = []
    for yw in (0, -35, 35):
        for md in ('grey', 'lit'):
            im, _ = lk.shot(fc + np.array([0, 0, 0.0]), 9.0, Y0 + yw, 0, 1600, mode=md); t.append(rv.label(im, f'{md} y{yw:+d} 89 px/mm'))
    rv.grid(t, 2).convert('RGB').save(OUT / f'{TAG}_chk_eyes.jpg', quality=90)
    t = []
    for el in (35, -35):
        for yw in (0, -60, 60):
            im, _ = lk.shot(fc, FH, Y0 + yw, el, 900, mode='lit'); t.append(rv.label(im, f'lit y{yw:+d} e{el:+d}'))
    for yw in (90, -90, 180):
        im, _ = lk.shot(fc + np.array([0, 0, 6]), 22, Y0 + yw, 0, 900, mode='lit'); t.append(rv.label(im, f'head lit y{yw:+d}'))
    rv.grid(t, 3).convert('RGB').save(OUT / f'{TAG}_chk_head.jpg', quality=90)
    t = []
    for yw in (0, 90, 180, 270):
        for c_, hh, nm in (((0, -2, 48), 14, 'hands'), ((0, 0, 6), 14, 'feet'), ((0, -3, 76), 10, 'collar')):
            im, _ = lk.shot(np.array(c_, float), hh, yw, 15 if nm == 'feet' else 0, 600, mode='lit'); t.append(rv.label(im, f'{nm} y{yw}'))
    rv.grid(t, 6).convert('RGB').save(OUT / f'{TAG}_chk_body.jpg', quality=90)
print('ok', OUT)
