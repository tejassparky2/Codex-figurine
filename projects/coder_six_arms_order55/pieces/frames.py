"""frames.py MESH : the plane, tilt and size of the four held blocks and the laptop lid (what our own pieces must match). Writes frames.json"""
import sys, json, numpy as np; sys.path.insert(0,'scripts'); import npz_store
from scipy import sparse; from scipy.sparse.csgraph import connected_components as cc
z=np.load(sys.argv[1]); V,F,L=z['v'].astype(float),z['f'].astype(np.int64),z['l'].astype(int); N='skin black white shirt jeans grey red green blue'.split(); C=V[F].mean(1); n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); A=np.linalg.norm(n,axis=1)/2; n/=2*A[:,None]+1e-12
B={'console':((-60,-24),(4,22),(95,122),('black','blue','red')),'tile':((30,58),(6,24),(96,124),('green',)),'tablet':((-66,-30),(-3,14),(62,96),('black',)),'bag':((34,66),(-3,16),(60,94),('red',)),'lid':((-24,24),(-32,-20),(28,62),('grey',))}
out={}
for k,(x,y,zz,c) in B.items():
    m=np.isin(L,[N.index(i) for i in c])&(C[:,0]>x[0])&(C[:,0]<x[1])&(C[:,1]>y[0])&(C[:,1]<y[1])&(C[:,2]>zz[0])&(C[:,2]<zz[1])
    fr=m&(n[:,1]<-.85); nf=(n[fr]*A[fr,None]).sum(0); nf/=np.linalg.norm(nf); fr&=(n@nf>.985); nf=(n[fr]*A[fr,None]).sum(0); nf/=np.linalg.norm(nf); bk=m&(n@nf<-.985); d=C@nf; df,db=np.average(d[fr],weights=A[fr]),np.average(d[bk],weights=A[bk]) if bk.any() else np.nan
    p=V[np.unique(F[m])]; e1=np.cross([0,0,1.],-nf); e1/=np.linalg.norm(e1); e2=np.cross(-nf,e1); e2*=np.sign(e2[2]); q=np.c_[p@e1,p@e2]; best=None
    for a in np.radians(np.arange(-30,30,.25)):
        r=q@np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]]); w=np.ptp(r,0); 
        if best is None or w.prod()<best[0]: best=(w.prod(),a,w,(r.max(0)+r.min(0))/2)
    a=best[1]; u=np.cos(a)*e1+np.sin(a)*e2; v=-np.sin(a)*e1+np.cos(a)*e2
    if v[2]<0: u,v=-u,-v
    if u[0]<0: u=-u
    ctr=((p@u).max()+(p@u).min())/2*u+((p@v).max()+(p@v).min())/2*v+(df+db)/2*nf
    flat=np.abs(d[fr]-df); out[k]=dict(n=nf.round(4).tolist(),u=u.round(4).tolist(),v=v.round(4).tolist(),centre=ctr.round(2).tolist(),w=round(float(np.ptp(p@u)),2),h=round(float(np.ptp(p@v)),2),t=round(float(df-db),2),tilt=round(float(np.degrees(np.arctan2(u[2],u[0]))),1),lean=round(float(np.degrees(np.arcsin(-nf[2]))),1),front_flat_p95=round(float(np.percentile(flat,95)),2))
    print(k,{i:out[k][i] for i in('w','h','t','tilt','lean','centre','front_flat_p95')})
json.dump(out,open('projects/coder_six_arms_order55/pieces/frames.json','w'),indent=1)
