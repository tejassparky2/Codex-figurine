"""Sideburn / temple zoom (worker check): grey + lit at the side of the head.  usage: sidezoom.py IN.npz OUT.jpg"""
import sys
import numpy as np
sys.path.insert(0, r'C:\Users\tejas\Documents\figurines\projects\couple_green_saree\color_r1')
import rv
HEX = ['#DEA485', '#141416', '#F4F4F4', '#4C2C21', '#FF00FF', '#00FFFF', '#B9B9B9']
z = np.load(sys.argv[1]); lk = rv.Look(z['v'].astype(np.float32), z['f'].astype(np.int64), z['l'].astype(np.int16), HEX)
t = []
for c, yw in (((-21.0, -6.0, 112.0), 75), ((22.0, -6.0, 114.0), -75), ((0.0, -20.0, 124.0), 0)):
    for md in ('grey', 'lit'):
        im, _ = lk.shot(np.array(c), 9.0, yw, 10 if c[0] == 0 else 0, 760, mode=md); t.append(rv.label(im, f'{md} y{yw} 42 px/mm'))
rv.grid(t, 6).convert('RGB').save(sys.argv[2], quality=90)
