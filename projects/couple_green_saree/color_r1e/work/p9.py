import sys, numpy as np
sys.path.insert(0,'color_r1e'); import r1e, rv, ffcam
p=sys.argv[1]; fr=np.load(sys.argv[2]); out=sys.argv[3]
z=r1e.load(p,'groom'); V=z['V'];F=z['f'];L=z['l']
o,eu,ev,en,_=r1e.frame('groom')
lk=rv.Look(V,F,L); lkn=rv.Look(V,F[~fr],L[~fr])
t=[]
for k in (-4.1,4.1):
  for y in (0,-35,35,-60,60):
    c=ffcam.cam(o,eu,ev,en,(k,-0.3),2.4,480,yaw=y,fov_deg=4)
    t+=[rv.label(ffcam.shot(lk,c),f'a{k} y{y}'),rv.label(ffcam.shot(lkn,c),'nofr')]
rv.grid(t,4).save(out)
