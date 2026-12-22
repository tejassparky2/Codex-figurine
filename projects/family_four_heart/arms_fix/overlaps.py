"""overlap (mm3) and nearest gap between mom's new arm, the boy's arm piece and the neighbours, in the box round dad's back"""
import numpy as np, arm_pieces as A
from scipy import ndimage as ni
g = A.Grid((-40, 20, 0, 34, 52, 98)); L = lambda p: (lambda z: g.inside(z['v'].astype(float), z['f'].astype(np.int64)))(np.load(p))
o = {'mom': L(A.O / 'mom4.npz'), 'boyarm': L(A.O / 'boy_arm.npz'), 'dad': g.inside(*A.PARTS['dad'][:2]), 'boy': g.inside(*A.PARTS['boy'][:2]), 'girl': g.inside(*A.PARTS['girl'][:2])}
for a, b in (('mom', 'dad'), ('mom', 'boyarm'), ('mom', 'boy'), ('mom', 'girl'), ('boyarm', 'dad'), ('boyarm', 'boy')):
    v = (o[a] & o[b]).sum() * A.G ** 3; d = ni.distance_transform_edt(~o[b][::2, ::2, ::2])[o[a][::2, ::2, ::2]].min() * A.G * 2 if o[a].any() and o[b].any() else -1; print('%-7s %-7s overlap %.3f mm3, nearest %.2f mm' % (a, b, v, d))
