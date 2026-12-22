import sys, os, numpy as np
sys.path.insert(0,'color_r1e'); import r1e, rv, ffcam
z=r1e.load('color_r1d/work/final/groom.npz','groom'); V=z['V'];F=z['f'].astype(np.int64);L=z['l'].astype(np.int64)
fr=np.load('color_r1e/work/frame0.npy')
g2=r1e.load('color_r1d/work/groom_g2.npz','groom'); fr2=np.load('color_r1d/work/groom_g2_frame.npy')
print('g2 faces',len(g2['f']),'frame2',fr2.sum(), 'final faces',len(F))
L2=L.copy(); L2[fr]=7
o,eu,ev,en,_=r1e.frame('groom')
lk=rv.Look(V,F,L2); lk2=rv.Look(g2['V'],g2['f'],np.where(fr2,7,g2['l']))
t=[]
for y in (0,45,-45):
    c=ffcam.cam(o,eu,ev,en,(0,0.5),9,520,yaw=y,fov_deg=4)
    t+= [rv.label(ffcam.shot(lk,c),'final+frame0 %d'%y), rv.label(ffcam.shot(lk2,c),'g2 frame %d'%y)]
rv.grid(t,2).save('color_r1e/work/p4.png')
