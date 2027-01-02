"""smooth_new.py OLD.npz NEW.npz OUT.npz [rounds] : calms only the vertices that are not in OLD (the rebuilt zone) and 0.35 mm round them; Taubin steps, nothing shrinks"""
import sys,numpy as np,scipy.sparse as sp; from scipy.spatial import cKDTree
o=np.load(sys.argv[1])['v'].astype(float); z=np.load(sys.argv[2]); V,F=z['v'].astype(float),z['f'].astype(int); N=int(sys.argv[4]) if len(sys.argv)>4 else 14
new=cKDTree(o).query(V,workers=-1)[0]>2e-4; new&=V[:,2]>57.75; d=cKDTree(V[new]).query(V,workers=-1)[0]; w=np.clip((.45-d)/.25,0,1)*(V[:,2]>57.7); E=np.unique(np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1),axis=0); E=E[(w[E]>0).any(1)]; J=np.unique(E); m=-np.ones(len(V),int); m[J]=np.arange(len(J)); e=m[E]
A=sp.coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(len(J),)*2).tocsr(); dg=np.maximum(np.asarray(A.sum(1)).ravel(),1); X=V[J].copy(); wj=w[J][:,None]
for k in range(N):
    for s in (.55,-.57): X+=wj*s*((A@X)/dg[:,None]-X)
print('moved',int((w>0).sum()),'most %.3f mm, middle %.4f'%(np.linalg.norm(X-V[J],axis=1).max(),np.median(np.linalg.norm(X-V[J],axis=1)[w[J]>0]))); V[J]=X; np.savez(sys.argv[3],v=V,f=F,rgb=z['rgb'])
