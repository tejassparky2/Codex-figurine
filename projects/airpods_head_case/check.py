"""customer's two binary STL parts -> welded npz, size, bodies, open edges (shape unchanged)"""
import numpy as np, sys; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
D=np.dtype([('n','<f4',3),('v','<f4',(3,3)),('a','<u2')])
for nm in ('Face','Body'):
    p=f'input/Drake-Pro2-Lightning-{nm}.stl'; h=open(p,'rb').read(84); n=int(np.frombuffer(h[80:],'<u4')[0]); t=np.fromfile(p,D,offset=84); assert len(t)==n,(n,len(t))
    v=t['v'].reshape(-1,3); u,i=np.unique(v.view('V12').ravel(),return_inverse=True); V=np.frombuffer(u.tobytes(),'<f4').reshape(-1,3); F=i.reshape(-1,3); F=F[(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,0]!=F[:,2])]
    e=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); k=e[:,0].astype(np.int64)*len(V)+e[:,1]; c=np.unique(k,return_counts=True)[1]
    g=coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(len(V),)*2); b=connected_components(g)[0]; vol=np.einsum('ij,ij->i',V[F[:,0]].astype(float),np.cross(V[F[:,1]].astype(float),V[F[:,2]].astype(float))).sum()/6000
    print(nm,'tris',n,'min',V.min(0).round(2),'max',V.max(0).round(2),'size',np.ptp(V,axis=0).round(2),'bodies',b,'open edges',int((c==1).sum()),'bad edges',int((c>2).sum()),'volume cm3',round(vol,1)); np.savez(f'work_{nm}.npz',v=V,f=F.astype(np.int32))
