import sys,numpy as np
sys.path[:0]=["projects/couple_bust_glasses_saree/color_r1/tools"]; import rv
from PIL import Image
pre,k,tag=sys.argv[1:4]
z=np.load(f'projects/saint_serpent_throne/color_v3/work/tseg2/f_{k}.npz'); m=np.load(pre+'.npz'); v,f=z['v'],z['f']; v=v.astype(float)
# 0 skin 1 orange 2 red 3 white 4 black 6 brown -> palette index; touched: down 9 side 10 up 11
mp=np.array([3,5,7,2,1,1,8,6,8]); L=mp[z['l'].astype(int)]; L[m['dn']]=9; L[m['sd']]=10; L[m['up']]=11
R=rv.Look(v,f,L); ce=(v.min(0)+v.max(0))/2
H=64 if k=='saint' else 80
a=[R.shot(ce,H,y,e,900,'lit')[0] for y,e in((0,0),(0,-40),(35,-20),(-35,-20))]
W=Image.new('RGB',(1800,1800)); [W.paste(q,((i%2)*900,(i//2)*900)) for i,q in enumerate(a)]; W.save(f'{pre}_{tag}.jpg',quality=88)
if k=='saint':
    a=[R.shot((0,-14,110),16,y,e,700,'lit')[0] for y,e in((0,0),(0,-40),(0,20))]+[R.shot((0,-14,62),38,0,e,700,'lit')[0] for e in(0,-40)]
    W=Image.new('RGB',(2100,1400)); [W.paste(q,((i%3)*700,(i//3)*700)) for i,q in enumerate(a)]; W.save(f'{pre}_{tag}_zoom.jpg',quality=88)
else:
    a=[R.shot((sx*36,4,112),18,y,e,700,'lit')[0] for sx in(-1,1) for y,e in((0,0),(0,-35),(0,15))]
    W=Image.new('RGB',(2100,1400)); [W.paste(q,((i%3)*700,(i//3)*700)) for i,q in enumerate(a)]; W.save(f'{pre}_{tag}_zoom.jpg',quality=88)
