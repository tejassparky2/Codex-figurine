# run inside arms_fix: finger thickness over dad's back and thinnest finger width, per hand
import sys, numpy as np; sys.path.insert(0,'.')
import arm_pieces as A; nd=A.nd; G=A.G
for n,b in (('mom_arm',(-22,-6,12,26,74,87)),('boy_arm',(-20,-6,12,26,60,72))):
    z=np.load(n+'.npz'); g=A.Grid(b); o=g.inside(z['v'].astype(float),z['f'].astype(int)); m=o.any(1); t=o.sum(1)*G; d=nd.distance_transform_edt(np.pad(m,1))[1:-1,1:-1]*G*2
    print(n,'thickness of the hand 5 %% / median: %.2f / %.2f mm'%tuple(np.percentile(t[m&(d>.8)],[5,50])))
    for x0,x1 in (((-19.5,-18.5),(-18.5,-17),(-17,-15)) if n=='mom_arm' else ((-8,-7),(-9,-8),(-10,-9))):
        i=(g.ax[0]>=x0)&(g.ax[0]<x1); r=t[i]; r=r[r>0]; print('   x',x0,x1,'thickness',np.percentile(r,[10,50]).round(2) if len(r) else '-')
