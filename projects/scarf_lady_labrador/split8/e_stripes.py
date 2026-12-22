"""e_stripes.py IN.npz OUT.npz [TOPZ] : every scarf stripe edge = ONE flat cut across the scarf (plane fitted to the old edge), the yellow patch behind the loop -> blue (art: blue), loop stripe's top edge moved down along the scarf so yellow ends at TOPZ"""
import sys; sys.path[:0]=['.','scripts']
import numpy as np, face_trace as FT
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; from scipy.spatial import cKDTree
z=dict(np.load(sys.argv[1],allow_pickle=True)); v=z['v'].astype(float); f=z['f'].astype(np.int64); l=z['l'].astype(int); z.setdefault('protect',np.zeros(len(f),bool)); ex=[z['cap'],z['protect']]; TOPZ=float(sys.argv[3]); rng=np.random.default_rng(1)
GV,GF,GL,GX=v,f,l,ex; c0=v[f].mean(1); IN=((c0>[-53,-46,36])&(c0<[-9,-11,103])).all(1); uq,inv=np.unique(f[IN],return_inverse=True); v=v[uq]; f=inv.reshape(-1,3); l=l[IN]; ex=[x[IN] for x in ex]; FREEZE=np.flatnonzero(np.isin(uq,np.unique(GF[~IN]))); NV0=len(v); print('scarf area',len(f),'faces')
_cs=FT.cut_split
FT.cut_split=lambda V,F,s,arr: _cs(V,F,s,arr,freeze_verts=FREEZE)
def adj(f):
    e=np.sort(np.r_[f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]],1); i=np.tile(np.arange(len(f)),3); q=np.lexsort(e.T[::-1]); e=e[q]; i=i[q]; s=(e[1:]==e[:-1]).all(1); return i[:-1][s],i[1:][s],e[:-1][s]
def comp(l,A,B):
    s=l[A]==l[B]; return connected_components(coo_matrix((np.ones(s.sum()),(A[s],B[s])),shape=(len(l),)*2),directed=False)[1]
o=np.array([-22.94,-30.27,90.99]); ax=np.array([.213,.596,.774]); s1=np.array([.942,-.336,0]); s2=np.array([.26,.729,-.633])
def isl(l,lim,only):
    for _ in range(4):
        A,B,E=adj(f); k=comp(l,A,B); T=v[f]; a=np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1)/2; w=np.bincount(k,a); L_=np.linalg.norm(v[E[:,0]]-v[E[:,1]],axis=1); sm=(w[k]<lim)&np.isin(l,only); x=(l[A]!=l[B]); h=np.zeros((k.max()+1,8))
        for p,q in ((A,B),(B,A)): u=x&sm[p]&~sm[q]; np.add.at(h,(k[p[u]],l[q[u]]),L_[u])
        ok=sm&(h[k].sum(1)>0); 
        if not ok.any(): break
        print('  islands ->',len(np.unique(k[ok])),'%.2f mm2'%a[ok].sum()); l=l.copy(); l[ok]=h[k[ok]].argmax(1)
    return l
c=v[f].mean(1); p=c-o; h_=p@ax; near=(np.abs(p)<15).all(1); r=np.hypot(p@s1-1.,p@s2-2.)
T=v[f]; nf=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); nf/=np.linalg.norm(nf,axis=1)[:,None]+1e-15; rad=np.outer(p@s1-1.,s1)+np.outer(p@s2-2.,s2); rad/=np.linalg.norm(rad,axis=1)[:,None]
back=near&(l==4)&(p@s2>5.2)&((nf*rad).sum(1)<.6); print('patch behind the loop -> blue',int(back.sum())); l[back]=3; l=isl(l,2.,(4,5)); A,B,E=adj(f); k=comp(l,A,B); T=v[f]; w=np.bincount(k,np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1)/2); s_=(l==3)&(w[k]<4)&near; print('  blue slivers in the loop',int(s_.sum())); l[s_]=4
JOBS=[((3,4),(-41,-41,41),(-30.45,-29,46),(0,0,1)),((3,4),(-48,-38,75),(-33,-27,80),(0,0,1)),((3,4),(-29.85,-36,41),(-15,-26,44),(0,0,1)),((3,4),(-32,-31,75),(-16,-22,79),(0,0,1)),((4,5),(-45,-41,53),(-31,-28,58),(0,0,1)),((4,5),(-47,-39,64),(-32,-27,69),(0,0,1)),((4,5),(-31,-35,53),(-15,-25,56),(0,0,1)),((4,5),(-32,-33,64),(-16,-23,67),(0,0,1)),((3,4),(-30,-36,91),(-15,-19,99),ax),((4,5),(-30,-36,85),(-15,-24,91),ax),((3,5),(-34,-40,79),(-18,-26,90),None)]
for (a,b),lo,hi,nn in JOBS:
    A,B,E=adj(f); m=((l[A]==a)&(l[B]==b))|((l[A]==b)&(l[B]==a)); mid=v[E].mean(1); allm=np.isin(l[A],(3,4,5))&(l[A]!=l[B]); m&=((mid>np.array(lo)-.3)&(mid<np.array(hi)+.3)).all(1); X=mid[m]; w=np.linalg.norm(v[E[m,0]]-v[E[m,1]],axis=1); best=(-1,)
    for _ in range(3000):
        q=X[rng.choice(len(X),3,replace=False)]; n=np.cross(q[1]-q[0],q[2]-q[0]); g=np.linalg.norm(n)
        if g<4: continue
        n/=g; 
        if nn is not None and abs(n@np.array(nn))<np.cos(np.radians(28)): continue
        s=w[np.abs((X-q[0])@n)<(.6 if nn is None else .3)].sum()
        if s>best[0]: best=(s,n,q[0])
    s,n,q=best; I=np.abs((X-q)@n)<(1. if nn is None else .55)
    for _ in range(3): q=np.average(X[I],0,w[I]); n2=np.linalg.svd((X[I]-q)*w[I,None]**.5,full_matrices=False)[2][2]; n=n2*np.sign(n2@n); I=np.abs((X-q)@n)<.55
    fa=c=v[f].mean(1); d=(c-q)@n; nr=np.linalg.norm(c-X[I].mean(0),axis=1)<np.linalg.norm(X[I]-X[I].mean(0),axis=1).max()+3; up=a if d[nr&(l==a)].mean()>d[nr&(l==b)].mean() else b; dn=b if up==a else a; rms=np.sqrt(np.average(((X[I]-q)@n)**2,weights=w[I])); sh=0.
    top=(a,b)==(3,4) and nn is ax
    if top:
        if n[2]<0: n=-n; up,dn=dn,up
        tube=(l==4)&nr; 
        while v[f[tube&((c-q)@n<sh)]].max((0,1))[2]>TOPZ: sh-=.05
    fv=np.full(len(v),np.nan); vn=np.flatnonzero(cKDTree(X[I]).query(v,distance_upper_bound=4.5+abs(sh))[0]<np.inf); fv[vn]=(v[vn]-q)@n-sh; fv[np.abs(fv)<.004]=0
    v,f,ar,cut=FT.cut_split(v,f,fv,[l]+ex); l=ar[0]; ex=ar[1:]; c=v[f].mean(1); d=(c-q)@n-sh; tr=cKDTree(np.r_[X[I],mid[allm&~np.isin(np.arange(len(allm)),np.flatnonzero(m)[I])]]); dd,j=tr.query(c,distance_upper_bound=1.3); new=np.where(d>0,up,dn)
    LP=nn is None; off=(X-q)@n; U=X[np.abs(off)<(2.2 if LP else 1.6)]; T=v[f]; nf=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); w_=np.flatnonzero(cKDTree(X[I]).query(c,distance_upper_bound=.5)[0]<.5); M_=nf[w_]/np.sqrt(np.linalg.norm(nf[w_],axis=1))[:,None]; u=np.linalg.svd(M_,full_matrices=False)[2][2]; u/=u@n; U=U-np.outer((U-q)@n,u); cd=(c-q)@n                       # U = the scarf's own cross-section on the cut plane; a face belongs to the scarf if it lies on that outline
    R_=2.2 if LP else 1.6; W=.6 if LP else .13; tx=cKDTree(X[I]); tu=cKDTree(U)
    for o_ in (-1.2,-.7,-.3,.3,.7,1.2):                                    # small triangles round the edge, so nothing sticks out past the scarf
        fv=np.full(len(v),np.nan); vn=np.flatnonzero(tx.query(v,distance_upper_bound=3.5)[0]<np.inf); fv[vn]=(v[vn]-q)@n-sh-o_; fv[np.abs(fv)<.004]=0; v,f,ar,_=FT.cut_split(v,f,fv,[l]+ex); l=ar[0]; ex=ar[1:]
    fv=np.full(len(v),np.nan); vn=np.flatnonzero(tx.query(v,distance_upper_bound=2.6)[0]<np.inf); cv=(v[vn]-q)@n; fv[vn]=tu.query(v[vn]-np.outer(cv,u),workers=-1)[0]-W; fv[np.abs(fv)<.004]=0; v,f,ar,_=FT.cut_split(v,f,fv,[l]+ex); l=ar[0]; ex=ar[1:]; c=v[f].mean(1); cd=(c-q)@n; d=cd-sh; new=np.where(d>0,up,dn)
    g=np.isin(l,(a,b))&(np.abs(cd)<R_+.6); w_=np.flatnonzero(g); dp=tu.query(c[w_]-np.outer(cd[w_],u),workers=-1)[0]; fr=np.array([0,-1.,0])-u*(np.array([0,-1.,0])@u)/(u@u); fr/=np.linalg.norm(fr); la=np.cross(u,fr); la/=np.linalg.norm(la); ul,ud=U@la,U@fr; lo_,hi_=ul<np.percentile(ul,8),ul>np.percentile(ul,92); base=np.interp(c[w_]@la,[ul[lo_].mean(),ul[hi_].mean()],[ud[lo_].min(),ud[hi_].min()]); front=(c[w_]@fr)>base+.7      # raised part of the scarf, clear of the sweater
    g[w_]=dp<np.where(new[w_]==3,1.6,np.where(front,.8,.13) if not LP else W+.005)     # turning blue is safe on the sweater too (same blue); any other colour only on the scarf itself
    if top: g|=(l==4)&(np.linalg.norm(c-X[I].mean(0),axis=1)<11)&(d>0)
    ch=g&(new!=l); l=l.copy(); l[ch]=new[ch]; print((a,b),'edge at',q.round(1),'wavy rms %.3f max %.2f mm'%(rms,np.abs((X[I]-q)@n).max()),'used %.0f of %.0f mm'%(w[I].sum(),w.sum()),'moved %.2f'%sh,'faces recoloured',int(ch.sum()),'scarf runs',(u/np.linalg.norm(u)).round(2))
l=isl(l,2.,(3,4,5))
def tidy(l,box,r=.5,lim=.33,its=3):
    # whiskers thinner than ~r/2 go to the colour round them (straight edges have half/half and stay)
    c=v[f].mean(1); T=v[f]; a=np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1)/2; w=np.flatnonzero(((c>box[0])&(c<box[1])).all(1)); n_=np.maximum(1,np.ceil(a[w]/.012)).astype(int); i=np.repeat(w,n_); u=rng.random((len(i),2)); fl=u.sum(1)>1; u[fl]=1-u[fl]; S=T[i,0]+u[:,:1]*(T[i,1]-T[i,0])+u[:,1:]*(T[i,2]-T[i,0]); ww=np.repeat(a[w]/n_,n_); t=cKDTree(S); tot=0
    for _ in range(its):
        A,B,E=adj(f); x=(l[A]!=l[B])&(np.isin(l[A],(4,5))|np.isin(l[B],(4,5))); q=w[np.isin(l[w],(1,3,4,5))]; q=q[cKDTree(v[E[x]].mean(1)).query(c[q],distance_upper_bound=.4,workers=-1)[0]<.4]; nb=t.query_ball_point(c[q],r,workers=-1); ln=np.array([len(x) for x in nb]); fl_=np.concatenate(nb).astype(int); o_=np.repeat(np.arange(len(q)),ln); H=np.zeros((len(q),8)); np.add.at(H,(o_,l[i[fl_]]),ww[fl_]); H/=H.sum(1)[:,None]+1e-12; bad=H[np.arange(len(q)),l[q]]<lim; l=l.copy(); l[q[bad]]=H[bad].argmax(1); tot+=a[q[bad]].sum()
    print('whiskers recoloured %.2f mm2'%tot); return l
T=v[f]; A,B,E=adj(f); nf=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); nf/=np.linalg.norm(nf,axis=1)[:,None]+1e-15; c=v[f].mean(1); ok=(l[A]==4)&(l[B]==4)&~((((c[B]-c[A])*nf[A]).sum(1)>1e-5)&((nf[A]*nf[B]).sum(1)<np.cos(np.radians(33)))); k=connected_components(coo_matrix((np.ones(ok.sum()),(A[ok],B[ok])),shape=(len(f),)*2),directed=False)[1]; knee=(l==4)&(((c>[-43.8,-41,51.5])&(c<[-41.8,-37.8,55])).all(1)); kk=np.unique(k[knee]); ar_=np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1)/2; w=np.bincount(k,ar_); spot=np.isin(k,kk[w[kk]<6])&(l==4); print('yellow spot by the knee -> black %.2f mm2'%ar_[spot].sum()); l=l.copy(); l[spot]=1
l=tidy(l,((-50,-43,40),(-13,-17,100)),.5,.36,5); l=isl(l,1.,(1,3,4,5)); print('yellow top',v[f[(l==4)&(v[f].mean(1)[:,0]<0)]].max((0,1))[2].round(2)); assert np.allclose(v[:NV0],GV[uq]); m_=np.r_[uq,len(GV)+np.arange(len(v)-NV0)]; v=np.r_[GV,v[NV0:]]; f=np.r_[GF[~IN],m_[f]]; l=np.r_[GL[~IN],l]; ex=[np.r_[x[~IN],y_] for x,y_ in zip(GX,ex)]; e=np.sort(np.r_[f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]],1); print('open edges',int((np.unique(e[:,0]*len(v)+e[:,1],return_counts=True)[1]!=2).sum())); z.pop('src',None); z.update(v=v.astype('f4'),f=f.astype('i4'),l=l.astype('i4'),cap=ex[0],protect=ex[1]); np.savez(sys.argv[2],**z)
