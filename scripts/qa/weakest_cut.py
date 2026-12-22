"""weakest_cut.py MESH.npz "name:ax,ay,az,ar:bx,by,bz,br[:x0,x1,y0,y1,z0,z1]" ... [--vox .3] : the smallest cross-section (mm2) that holds ball A on ball B, anywhere in between (exact minimum cut through the solid), and where it is.
Use it when fragile_gate.py flags a big feature (mug, outstretched hand, neck): it answers "where would it snap, and how thick is it there".  Force figure: 30 MPa x section^1.5 / 6 / distance from the cut to ball A."""
import argparse, sys, numpy as np
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import maximum_flow, breadth_first_order
sys.path[:0]=['.','scripts']; from qa_az import render as RD
p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('mesh'); p.add_argument('pairs',nargs='+'); p.add_argument('--vox',type=float,default=.3); a=p.parse_args()
z=np.load(a.mesh); V,F=z['v'].astype(float),z['f'].astype(np.int64)
import trimesh
T=V[F]
def solid(lo,hi,h):          # parity of the crossings along +z, exact for closed meshes
    nx,ny,nz=np.maximum(1,np.ceil((hi-lo)/h).astype(int)); m=(T[:,:,0].min(1)<hi[0])&(T[:,:,0].max(1)>lo[0])&(T[:,:,1].min(1)<hi[1])&(T[:,:,1].max(1)>lo[1]); t=T[m]; S=np.zeros((nx,ny,nz+1),int)
    px=lo[0]+(np.arange(nx)+.5)*h+1.3e-5; py=lo[1]+(np.arange(ny)+.5)*h+2.7e-5
    for q in t:
        i0,i1=np.searchsorted(px,[q[:,0].min(),q[:,0].max()]); j0,j1=np.searchsorted(py,[q[:,1].min(),q[:,1].max()])
        if i0==i1 or j0==j1: continue
        X,Y=np.meshgrid(px[i0:i1],py[j0:j1],indexing='ij'); A,B,C=q; d=(B[0]-A[0])*(C[1]-A[1])-(C[0]-A[0])*(B[1]-A[1])
        if abs(d)<1e-14: continue
        u=((X-A[0])*(C[1]-A[1])-(C[0]-A[0])*(Y-A[1]))/d; w=((B[0]-A[0])*(Y-A[1])-(X-A[0])*(B[1]-A[1]))/d; ins=(u>=0)&(w>=0)&(u+w<=1)
        if not ins.any(): continue
        Z=A[2]+u*(B[2]-A[2])+w*(C[2]-A[2]); k=np.clip(np.ceil((Z-lo[2])/h-.5).astype(int),0,nz); I,J=np.nonzero(ins); np.add.at(S,(I+i0,J+j0,k[I,J]),1)
    return (np.cumsum(S,2)[:,:,:nz]%2)==1
for s in a.pairs:
    f=s.split(':'); A,B=[np.array(list(map(float,q.split(',')))) for q in f[1:3]]; h=a.vox
    if len(f)>3: b=np.array(list(map(float,f[3].split(',')))).reshape(3,2); lo,hi=b[:,0],b[:,1]
    else: lo=np.minimum(A[:3]-A[3],B[:3]-B[3])-6; hi=np.maximum(A[:3]+A[3],B[:3]+B[3])+6
    G=solid(lo,hi,h); ids=np.full(G.shape,-1); n=int(G.sum()); ids[G]=np.arange(n); P=lo+(np.argwhere(G)+.5)*h; e=[]
    for ax in range(3):
        x=np.take(ids,np.arange(G.shape[ax]-1),ax).ravel(); y=np.take(ids,np.arange(1,G.shape[ax]),ax).ravel(); m=(x>=0)&(y>=0); e.append(np.c_[x[m],y[m]])
    e=np.vstack(e); sA=np.flatnonzero(np.linalg.norm(P-A[:3],axis=1)<A[3]); sB=np.flatnonzero(np.linalg.norm(P-B[:3],axis=1)<B[3]); assert len(sA) and len(sB),(s,len(sA),len(sB)); big=10**6
    r=np.r_[e[:,0],e[:,1],np.full(len(sA),n),sB]; c=np.r_[e[:,1],e[:,0],sA,np.full(len(sB),n+1)]; w=np.r_[np.full(2*len(e),1),np.full(len(sA)+len(sB),big)].astype(np.int32)
    M=coo_matrix((w,(r,c)),shape=(n+2,)*2).tocsr(); R=maximum_flow(M,n,n+1); res=M-R.flow; res.data[res.data<0]=0; res.eliminate_zeros(); o=breadth_first_order(res,n,return_predecessors=False); side=np.zeros(n+2,bool); side[o]=True
    k=side[e[:,0]]!=side[e[:,1]]; q=(P[e[k,0]]+P[e[k,1]])/2; ax=np.abs(P[e[k,0]]-P[e[k,1]])>h/2; per=ax.sum(0)*h*h; area=float(np.linalg.norm([ (np.where(side[e[k,0]],1,-1)[:,None]*(P[e[k,1]]-P[e[k,0]]))[:,j].sum()*h for j in range(3)])); mid=q.mean(0); arm=np.linalg.norm(mid-A[:3])
    print('%-10s weakest section %.1f mm2 (faces xyz %s) at %s, spread %s, %.0f mm from the held end: breaks at about %.0f N'%(f[0],area,per.round(1).tolist(),mid.round(1).tolist(),np.ptp(q,0).round(1).tolist(),arm,30*area**1.5/6/max(arm,1)))
