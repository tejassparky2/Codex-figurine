"""scar.py : smooths the rough clay left by take_fingers2.py (three wrists, his thigh); only positions move, paint and triangles stay; colour borders and glue faces are held"""
import numpy as np; from scipy.sparse import coo_matrix,diags
S='projects/couple_on_wall_63/color_r1/work/'
for p in ('him','her'):
    z=dict(np.load(S+p+'_f1.npz')); v,f,l=z['v'].astype(float),z['f'].astype(np.int64),z['l'].astype(int); n=len(v); c=v
    lo=np.full(n,99);hi=np.full(n,-1); np.minimum.at(lo,f.ravel(),np.repeat(l,3)); np.maximum.at(hi,f.ravel(),np.repeat(l,3)); one=lo==hi
    skin=one&(lo==0)&(c[:,2]>57.9)&(c[:,2]<69.5)&(c[:,1]>1.5); w=np.zeros(n)
    if p=='him':
        skin&=c[:,0]<-38; t=one&(lo==4)&(c[:,0]>-12); d=np.hypot(c[:,1]-6,c[:,2]-63); w=np.where(t,np.clip((5.5-d)/2,0,1),0)
    ramp=np.clip((c[:,2]-57.9)/.6,0,1)*np.clip((69.5-c[:,2])/2,0,1)*np.clip((c[:,1]-1.5)/2,0,1); w=np.maximum(w,np.where(skin,ramp,0)); w[~one]=0
    e=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]); A=coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(n,n)).tocsr(); A=((A+A.T)>0).astype(float); A=diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
    i=np.flatnonzero(w>0); Ai=A[i]; x=v.copy(); wi=w[i][:,None]
    for k in range(90):
        x[i]+=.6*wi*(Ai@x-x[i]); x[i]-=.615*wi*(Ai@x-x[i])
    m=np.linalg.norm(x-v,axis=1); print(p,len(i),'vertices, moved mean %.3f max %.3f mm'%(m[i].mean(),m.max())); z['v']=x; np.savez(S+p+'_f2.npz',**z)
