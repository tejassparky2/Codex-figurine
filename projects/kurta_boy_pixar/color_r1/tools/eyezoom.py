"""Eye zoom (worker check): grey clay + lit paint of each eye, 120 px/mm, face-on, side and from above / below.
usage: eyezoom.py IN.npz OUT.jpg"""
import sys, math, json
import numpy as np
sys.path.insert(0, r'C:\Users\tejas\Documents\figurines\projects\couple_green_saree\color_r1')
import rv
HEX = ['#DEA485', '#141416', '#F4F4F4', '#4C2C21', '#FF00FF', '#00FFFF', '#B9B9B9']
z = np.load(sys.argv[1]); V = z['v'].astype(np.float32); F = z['f'].astype(np.int64); L = z['l'].astype(np.int16)
lk = rv.Look(V, F, L, HEX)
hd = json.load(open(r'C:\Users\tejas\Documents\figurines\projects\kurta_boy_pixar\intake\measure.json'))['heads']['person1']
n = np.asarray(hd['normal']); Y0 = math.degrees(math.atan2(-n[0], -n[1]))
t = []
for c in ((-8.9, -20.0, 108.3), (7.9, -20.0, 111.0)):
    sd = -1 if c[0] < 0 else 1
    for yw, el in ((0, 0), (40*sd, 0), (0, 35), (40*sd, 35), (0, -35)):
        im, _ = lk.shot(np.array(c), 5.0, Y0 + yw, el, 800, mode='lit'); t.append(rv.label(im, f'lit y{yw} e{el} 80 px/mm'))
rv.grid(t, 5).convert('RGB').save(sys.argv[2], quality=90)
