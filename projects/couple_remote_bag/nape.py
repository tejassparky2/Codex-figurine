"""nape.py : owner 29 Dec 18:13 (circle under his ear): "Should his 1 side hair be visible from front?"  His back hair hangs down like a hood and shows on one side of the jaw.
The lower back hair is drawn up smoothly (no cut, no hole): heights below TOP are pressed together at the back, the neck below follows.  intake/mesh.npz -> work/n1.npz"""
import numpy as np, sys
J='projects/couple_remote_bag/'; z0=np.load(J+'intake/mesh.npz'); v=z0['v'].astype(float).copy(); f=z0['f']; rgb=z0['rgb']; per=np.load(J+'intake/person.npy'); man=per==1
# measured: neck x 21.7-31.3, y -0.3-9.2, seen from z 90 to 94; back hair ends at z 93.5 (neck) to 101 (y 20); ear z 97.4-104, y -4.4 to 0.4, x > 38
c=np.array([26.5,4.5]); s=lambda t:np.clip(t,0,1)**2*(3-2*np.clip(t,0,1)); from scipy.interpolate import PchipInterpolator
x,y,z=v.T.copy(); s=lambda t:np.clip(t,0,1)**2*(3-2*np.clip(t,0,1)); reg=man*s((z-89.0)/1.6)*s((x-np.interp(z,[88,92,94,98,100,105,118],[18.6,18.2,17.2,13.8,12.6,9.1,4.5]))/2.4);      # never the raised arm and its sleeve
reg=reg*(z<111)      # the crown stays
ear=s((np.abs(x-26.5)-9.6)/1.6)*s((z-96.2)/.9)*(1-s((y-.8)/2.2))
g=PchipInterpolator([80,88,90,92,93.5,96,100,105,111,118],[80,88,90.9,94.9,98.6,100.2,102.8,106.3,111,118])      # heights at the back: the hair ends about 5 mm higher
wv=s((y+.6)/4.4)*reg*(1-ear); nz=z+wv*(g(np.clip(z,80,118))-z)
wr=s((y+3.4)/2.4)*(1-s((y-1.5)/4.5))*s((100.5-z)/3.5)*s((z-91.5)/2.0)*reg*(1-ear); r=np.c_[x,y]-c; d=np.linalg.norm(r,axis=1); keep=5.0; nd=np.where(d>keep,keep+(d-keep)*(1-.72*wr),d); f_=np.where(d>keep,nd/np.maximum(d,1e-6),1.)
v[:,0]=c[0]+r[:,0]*f_; v[:,1]=c[1]+r[:,1]*f_; v[:,2]=nz
a=v[f[:,0]]; n=np.cross(v[f[:,1]]-a,v[f[:,2]]-a); o=z0['v'].astype(float); n0=np.cross(o[f[:,1]]-o[f[:,0]],o[f[:,2]]-o[f[:,0]]); n1=n; print('turned over faces',int(((n*n0).sum(1)<0).sum()),'moved up to',np.linalg.norm(v-o,axis=1).max().round(1),'mm')
np.savez(J+'work/n1.npz',v=v.astype(np.float32),f=f,rgb=rgb)
