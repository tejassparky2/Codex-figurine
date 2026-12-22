import sys, numpy as np
sys.path.insert(0,'color_r1e'); import r1e, rv, ffcam
z=r1e.load(sys.argv[1],'groom'); V=z['V'];F=z['f'];L=z['l']
fr=np.load(sys.argv[2]); L2=L.copy(); L2[fr&(L==1)]=7
o,eu,ev,en,_=r1e.frame('groom')
lk=rv.Look(V,F,L); lk2=rv.Look(V,F,L2)
t=[]
for (ab,y) in [((-7.0,-0.5),0),((-1.8,-1.0),0),((2.0,-1.0),0),((7.2,-0.5),0),((-2,-1),-35),((2,-1),35)]:
    c=ffcam.cam(o,eu,ev,en,ab,2.5,500,yaw=y,fov_deg=4)
    t+=[rv.label(ffcam.shot(lk,c,mode='grey'),f'{ab} y{y}'),rv.label(ffcam.shot(lk,c),'flat'),rv.label(ffcam.shot(lk2,c),'frame=blue')]
rv.grid(t,6).save(sys.argv[3])
