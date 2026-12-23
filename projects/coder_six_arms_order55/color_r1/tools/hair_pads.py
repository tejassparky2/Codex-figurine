"""hair_pads.py IN.npz OUT.npz --pal .. : brows, moustache, beard whose hairs are SCULPTED as a fringe: the black grows over every sculpted strand (rough clay connected to the
black the texture gave), the notches between strands close, and one smooth edge is cut around it (solid shape, 0 loose strands).  Thresholds on the command line."""
import argparse, sys, numpy as np; from pathlib import Path
R=Path(__file__).resolve().parents[4]; sys.path[:0]=[str(R),str(R/'scripts'),str(R/'scripts/qa'),str(R/'scripts/auto')]
import npz_store, face_trace as FT, review_crops as RC; from scipy import sparse; from scipy.spatial import cKDTree; from scipy.sparse.csgraph import connected_components as cc
ap=argparse.ArgumentParser(); ap.add_argument('inp'); ap.add_argument('out'); ap.add_argument('--pal',required=True); ap.add_argument('--part',action='append',required=True,help='name:x0,x1,y0,y1,z0,z1:rough:reach:close:margin:smoothing passes (~ = strands may stand apart, ! = black on smooth clay is dropped):x,y,z/x,y,z (a point on every black piece it starts from)'); a=ap.parse_args()
z=dict(np.load(a.inp)); N,_=RC.hexes(a.pal); V,F,L=z['v'].astype(float),z['f'].astype(np.int64),z['l'].astype(np.int16); BK,SK=N.index('black'),N.index('skin'); prot=z['protect'].astype(bool) if 'protect' in z else np.zeros(len(F),bool); rgb=z.get('rgb')
def pieces(f,m,C,inb,pts):            # only the black pieces that lie at the named points
    i=np.flatnonzero(m&inb); e=np.sort(np.concatenate([f[i][:,[0,1]],f[i][:,[1,2]],f[i][:,[2,0]]]),1); k=e[:,0].astype(np.int64)*(f.max()+1)+e[:,1]; o=np.argsort(k,kind='stable'); q=k[o][1:]==k[o][:-1]; t=np.tile(np.arange(len(i)),3)[o]
    c=cc(sparse.coo_matrix((np.ones(q.sum()),(t[:-1][q],t[1:][q])),shape=(len(i),)*2),directed=False)[1]; T=cKDTree(C[i]); r=np.zeros(len(m),bool); r[i[np.isin(c,[c[T.query(p)[1]] for p in pts])]]=True; return r
for spec in a.part:
    nm,bx,ro,re,cl,mg,it,pt=spec.split(':'); loose='~' in it; strict='!' in it; it=int(it.strip('~!')); pts=[[float(t) for t in q.split(',')] for q in pt.split('/')]; b=np.array([float(t) for t in bx.split(',')]).reshape(3,2); ro,re,cl,mg=map(float,(ro,re,cl,mg)); C=V[F].mean(1)
    k=np.flatnonzero(np.all((C>b[:,0]-4)&(C<b[:,1]+4),1)); inb=np.all((C[k]>b[:,0])&(C[k]<b[:,1]),1); vi,inv=np.unique(F[k],return_inverse=True); f=inv.reshape(-1,3); v=V[vi]; n=len(v)
    e=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]); W=sparse.coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tocsr(); W.data[:]=1; W=sparse.diags(1/np.maximum(np.asarray(W.sum(1)).ravel(),1))@W
    def sm(x,it):
        for _ in range(it): x=.5*x+.5*(W@x)
        return x
    fn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); vn=np.zeros((n,3)); [np.add.at(vn,f[:,i],fn) for i in range(3)]; vn/=np.linalg.norm(vn,axis=1)[:,None]+1e-12
    ns=sm(vn,50); ns/=np.linalg.norm(ns,axis=1)[:,None]+1e-12; rough=sm(np.linalg.norm(vn-ns,axis=1),3)
    seed=np.zeros(n,bool); s=pieces(f,L[k]==BK,C[k],inb,pts); own=np.zeros(len(F),bool); own[k[s]]=True; seed[f[s].ravel()]=True; vb=np.all((v>b[:,0])&(v<b[:,1]),1); near=cKDTree(v[seed]).query(v,distance_upper_bound=re+.1)[0]<=re
    lv=np.full(n,SK); [lv.__setitem__(f[:,i],L[k]) for i in range(3)]; ok=vb&near&((rough>ro)&np.isin(lv,[SK,BK])|seed); g=W.multiply(sparse.diags(ok.astype(float))).tocsr(); m=ok[e[:,0]]&ok[e[:,1]]; _,c=cc(sparse.coo_matrix((np.ones(m.sum()),(e[m,0],e[m,1])),shape=(n,n)),directed=False); ok&=np.isin(c,np.unique(c[seed]))|loose
    ok&=(rough>.7*ro)|(not strict)
    q=v[ok]; d=cKDTree(q).query(v)[0]; A=d<cl                                            # grow
    d2=cKDTree(v[~A]).query(v,distance_upper_bound=4)[0]; d2=np.minimum(d2,4); s=np.where(A,cl-mg-d2,0); do=cKDTree(v[A]).query(v,distance_upper_bound=4)[0]; s=np.where(A,s,cl-mg+np.minimum(do,4)); s=sm(s,it)   # shrink back: inside < 0
    fld=np.full(len(V),np.nan); far=~(vb&(np.abs(s)<3)); s2=s.copy(); s2[far]=np.nan; fld[vi]=s2; a0=(np.linalg.norm(fn,axis=1)/2)[(L[k]==BK)&inb].sum()
    arr=[L,own,prot]+([rgb] if rgb is not None and len(rgb)==len(F) else []); V,F,arr,nc=FT.cut_split(V,F,fld,arr); L=arr[0]; own,prot=arr[1],arr[2]; rgb=arr[3] if len(arr)>3 else rgb
    full=np.zeros(len(V)); full[vi]=np.where(vb,s,3.); C=V[F].mean(1); k=np.flatnonzero(np.isin(F,vi[vb]).any(1)); sf=full[F[k]].sum(1)
    lab=L[k]; blk=(lab==SK)|own[k]; new=np.where(sf<0,BK,SK); L[k[blk]]=new[blk]; prot[k[(sf<0)|((sf<1.5)&(lab==SK))]]=True; ar=np.linalg.norm(np.cross(V[F[k,1]]-V[F[k,0]],V[F[k,2]]-V[F[k,0]]),axis=1)/2; print(f'{nm}: black {a0:.1f} -> {ar[L[k]==BK].sum():.1f} mm2 | cut {nc} | rough p50/p90 {np.percentile(rough[vb],50):.3f} {np.percentile(rough[vb],90):.3f}')
z.update(v=V.astype(np.float32),f=F.astype(np.int32),l=L,protect=prot); z.pop('rgb',None)
if rgb is not None and len(rgb) in(len(F),len(V)): z['rgb']=rgb
np.savez(a.out,**z)
