"""one_stop.py : her blue bag handle ended 2.2 mm ABOVE the start of her black phone (5 colours at one height = no plan for 4 heads).  Handle top 1.6 mm lower, lowest corner of the phone 0.9 mm higher -> blue ends at 64.9, black starts at 65.2 = ONE stop.  w_body.npz -> w_body_u2.npz"""
import numpy as np
from scipy.spatial import cKDTree
D='projects/couple_remote_bag/heads/w/'; z=dict(np.load(D+'w_body.npz')); v,f,l=z['v'].astype(float),z['f'],z['l']; lo=v[:,2].min(); h=v[:,2]-lo; o=v.copy()
def squeeze(col,base,edge,new,up):                                     # heights between base and edge go to base .. new, smoothly; neighbours follow within 1.5 mm
    a=np.zeros(len(v),bool); a[f[l==col].ravel()]=True; s=a&((h>base) if up else (h<base)); d,i=cKDTree(o[s]).query(o,distance_upper_bound=1.5); w=np.clip(1-d/1.5,0,1); w[~np.isfinite(d)]=0; w[s]=1; t=np.clip((h-base)/(edge-base),0,1); m=(new-edge)*t*t*(3-2*t) if False else (new-edge)*t; v[:,2]+=w*m; print('colour',col,'moved',int((w>0).sum()),'points, most',round(np.abs(w*m).max(),2),'mm')
b=lambda c:h[np.unique(f[l==c])]; squeeze(3,61.5,b(3).max(),64.9,True); squeeze(1,68.5,b(1).min(),65.2,False)
n0=np.cross(o[f[:,1]]-o[f[:,0]],o[f[:,2]]-o[f[:,0]]); n1=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); A=np.linalg.norm(n0,axis=1); c=(n0*n1).sum(1)/np.maximum(A*np.linalg.norm(n1,axis=1),1e-12); print('turned triangles',int(((c<0)&(A>1e-4)).sum()))
z['v']=v; np.savez(D+'w_body_u2.npz',**z); g=v[:,2]-lo; print('blue top',g[np.unique(f[l==3])].max().round(2),'black from',g[np.unique(f[l==1])].min().round(2))
