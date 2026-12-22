"""printed_fit.py plate_1.gcode PLATE_MESH.npz (TILT | M.npy) --own PART.npz --near NAME=part.npz ... : does the part AS PRINTED (outer wall lines of the slice, .42 mm wide) still leave glue room to its neighbours?"""
import sys,argparse,numpy as np
from pathlib import Path
from scipy.spatial import cKDTree
sys.path.insert(0,str(Path(__file__).resolve().parents[1])); import fast3mf
p=argparse.ArgumentParser(description=__doc__); p.add_argument('g');p.add_argument('plate');p.add_argument('rot');p.add_argument('--own',required=True);p.add_argument('--near',action='append',required=True);p.add_argument('--w',type=float,default=.42);a=p.parse_args()
own=np.load(a.own); V=own['v'].astype(float); F=own['f'].astype(np.int64)
if a.rot.endswith('.npy'): M=np.load(a.rot)
else: c,s=np.cos(np.radians(float(a.rot))),np.sin(np.radians(float(a.rot))); M=np.array([[1,0,0],[0,c,-s],[0,s,c]])
Q=V@M.T; pl=np.load(a.plate)['v'].astype(float); pl=pl if a.rot.endswith('.npy') else pl@M.T; pl[:,2]-=pl[:,2].min()
g=fast3mf.gcode(a.g); A0,A1,h=fast3mf.segments(g,lambda k:'outer wall' in k.lower() or 'overhang' in k.lower())
A0,A1=A0[:,:2],A1[:,:2]; off=((A1.min(0)+A1.max(0))-(pl[:,:2].min(0)+pl[:,:2].max(0)))/2; n=np.maximum(1,(np.hypot(*(A1-A0).T)/.15).astype(int)); i=np.repeat(np.arange(len(n)),n); k=(np.arange(len(i))-np.repeat(np.cumsum(n)-n,n)+.5)/n[i]
W=np.c_[A0[i]+k[:,None]*(A1-A0)[i]-off,h[i]-.08]
if a.rot.endswith('.npy'):                       # first copy on the plate
    m=len(V); sh=pl[:m].mean(0)-Q.mean(0) if len(pl)!=len(V) else pl.mean(0)-Q.mean(0); W=W[W[:,0]<0]
else: sh=np.array([0,0,-Q[:,2].min()])
U=(W-sh)@M                                       # printed line centres in model coordinates
def pts(z,s=.02):
    v,f=z['v'].astype(float),z['f'].astype(np.int64); T=v[f]; N=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); ar=np.linalg.norm(N,axis=1); N/=ar[:,None]+1e-15; j=np.repeat(np.arange(len(f)),np.maximum(1,np.ceil(ar/2/s)).astype(int)); r=np.random.default_rng(0).random((len(j),2)); b=r.sum(1)>1; r[b]=1-r[b]; return T[j,0]+r[:,:1]*(T[j,1]-T[j,0])+r[:,1:]*(T[j,2]-T[j,0]),N[j]
B,BN=pts(own); d,j=cKDTree(B).query(U,workers=-1,distance_upper_bound=1.); ok=np.isfinite(d); U,j=U[ok],j[ok]; edge=U+BN[j]*a.w/2; e=((edge-B[j])*BN[j]).sum(1); print('printed skin against the model: middle %.3f mm, 95 %% within %.3f..%.3f'%(np.median(e),*np.percentile(e,[2.5,97.5])))
for t in a.near:
    nm,f=t.split('=',1); Z=np.load(f); C,CN=pts(Z); dd,q=cKDTree(C).query(edge,workers=-1,distance_upper_bound=.8); m=np.isfinite(dd); m[m]=(BN[j[m]]*CN[q[m]]).sum(1)<-.5; s=((edge[m]-C[q[m]])*CN[q[m]]).sum(1)
    if m.sum()<50: continue
    b=np.nonzero(s<-.02)[0]
    if len(b):                                   # where: clusters of touching line, longest first
        from scipy.sparse.csgraph import connected_components; from scipy.sparse import coo_matrix
        X=edge[m][b]; pr=cKDTree(X).query_pairs(.6,output_type='ndarray'); lab=connected_components(coo_matrix((np.ones(len(pr)),(pr[:,0],pr[:,1])),(len(X),)*2),directed=False)[1] if len(pr) else np.arange(len(X)); c=np.bincount(lab)
        for q_ in np.argsort(-c)[:6]: w_=lab==q_; print('   touch %5.1f mm of line at %s, size %s, depth max %.2f middle %.2f, own wall offset there %.2f'%(c[q_]*.15,X[w_].mean(0).round(1),np.ptp(X[w_],0).round(1),-s[b][w_].min(),-np.median(s[b][w_]),np.median(e[m][b][w_])))
    print('%-6s printed glue gap p5 / p25 / middle / p75 %s mm; line length touching (< 0) %.2f %%, deepest %.3f mm'%(nm,np.percentile(s,[5,25,50,75]).round(2).tolist(),100*(s<0).mean(),max(0,-s.min())))
