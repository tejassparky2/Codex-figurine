"""measure.py : both people apart, neck sizes and the space between her hair and her back (for the wobble heads).  color_r1/work/e9.npz -> heads/w/woman.npz, man.npz"""
import numpy as np, scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
J='projects/couple_remote_bag/'; z=np.load(J+'color_r1/work/e9.npz'); v,f,l=z['v'].astype(float),z['f'],z['l']; n=len(v); G=sp.coo_matrix((np.ones(len(f)*2),(np.r_[f[:,0],f[:,1]],np.r_[f[:,1],f[:,2]])),(n,n)); k,c=connected_components(G,False); print('pieces',k)
import trimesh
for name,want in (('woman',-1),('man',1)):
    ids=[i for i in range(k) if (c==i).sum()>1000 and np.sign(v[c==i][:,0].mean())==want]; keep=np.isin(c[f[:,0]],ids); g=f[keep]; u,inv=np.unique(g,return_inverse=True); q=v[u]; h=inv.reshape(-1,3); np.savez(J+f'heads/w/{name}.npz',v=q,f=h,l=l[keep]); m=trimesh.Trimesh(q,h,process=False); print(name,len(h),'closed',m.is_watertight,'volume cm3',round(m.volume/1000,1))
    for zz in (np.arange(70,82,1.) if name=='woman' else np.arange(82,97,1.)):
        s=m.section(plane_origin=[0,0,zz],plane_normal=[0,0,1]); 
        if s is None: continue
        P=[np.asarray(d) for d in s.discrete]; print(' z',zz,' | '.join('x %.1f..%.1f y %.1f..%.1f'%(p[:,0].min(),p[:,0].max(),p[:,1].min(),p[:,1].max()) for p in sorted(P,key=lambda p:-len(p))[:5]))
