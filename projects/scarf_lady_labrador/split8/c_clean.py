"""c_clean.py IN.npz OUT.npz [tol .008] [--person P.npy OUTP.npy] : takes out micro triangles (manifold simplify, every colour / person kept as its own surface so borders stay), then reports the biggest move and how far any colour border shifted"""
import sys,time,numpy as np,manifold3d as m3
from scipy.spatial import cKDTree
t0=time.time(); z=dict(np.load(sys.argv[1],allow_pickle=True)); tol=float(sys.argv[3]); v=z['v'].astype('f4'); f=z['f'].astype(np.int64); l=z['l'].astype(int); per=np.load(sys.argv[5]).astype(int) if '--person' in sys.argv else np.zeros(len(f),int); cap=z['cap'].astype(int); pr=z['protect'].astype(int)
key=l+20*per+100*cap; o=np.argsort(key,kind='stable'); ks,st=np.unique(key[o],return_index=True); st=np.r_[st,len(f)]
M=m3.Manifold(m3.Mesh(vert_properties=v,tri_verts=f[o].astype('u4'),run_index=(3*st).astype('u4'),run_original_id=np.arange(1,len(ks)+1,dtype='u4'))); print(M.status(),M.num_tri()); S=M.simplify(tol); q_=sorted(S.decompose(),key=lambda b:-b.volume()); print('bodies',len(q_),[round(b.volume(),4) for b in q_[1:4]]); S=q_[0]; m=S.to_mesh(); V=np.asarray(m.vert_properties)[:,:3]; F=np.asarray(m.tri_verts).astype(np.int64); r=np.asarray(m.run_index)//3; k=np.zeros(len(F),int)
for a,b,q in zip(r[:-1],r[1:],np.asarray(m.run_original_id)): k[a:b]=ks[q-1]
d=cKDTree(v).query(V,workers=-1)[0]; print('faces',len(f),'->',len(F),'volume',round(M.volume(),1),'->',round(S.volume(),1),'new vertices off the old ones max %.4f'%d.max(),'%.0f s'%(time.time()-t0))
def bord(V,F,k):
    e=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); i=np.tile(np.arange(len(F)),3); q=np.lexsort(e.T[::-1]); e=e[q]; i=i[q]; s=(e[1:]==e[:-1]).all(1); x=k[i[:-1][s]]!=k[i[1:][s]]; return V[e[:-1][s][x]].mean(1)
A,B=bord(v,f,l),bord(V,F,k%20); dd=cKDTree(B).query(A,workers=-1)[0]; print('colour border shift p50 %.3f p99 %.3f max %.3f mm'%(*np.percentile(dd,[50,99]),dd.max()))
P2=(k//20)%5; T=V[F].astype(float); C=T.mean(1); prm=pr[cKDTree(v[f].mean(1)).query(C,workers=-1)[1]]
sys.path[:0]=['../../scripts/qa','../..','../../scripts']; from joint_relief import unpinch
V,rep=unpinch(V,F); print('slicer weld: non-manifold',[r_['model']['nonmanifold'] for r_ in rep],'on the plate',[r_['plate']['nonmanifold'] for r_ in rep],{k_:v_ for k_,v_ in rep[-1]['model'].items() if np.isscalar(v_)})
a=np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1)/2; print('area per colour',{int(q):round(float(a[k%20==q].sum())) for q in np.unique(k%20)}); np.savez(sys.argv[2],v=V,f=F.astype('i4'),l=(k%20).astype('i4'),cap=(k>=100),protect=prm.astype(z['protect'].dtype))
if '--person' in sys.argv: np.save(sys.argv[6],P2.astype(np.int8))
