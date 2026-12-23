"""a2_planes.py IN VIEWS OUT : scarf stripes = straight cuts across the cloth, as in the approved picture: loop blue | grey, left tail yellow | blue (bottom). Paint + cut triangles only, clay unchanged."""
import sys, numpy as np; sys.path[:0]=['.','scripts']; from pipeline.conforming_cut import split; from scripts.fold_pick import adj; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc
z=dict(np.load(sys.argv[1])); V,F,L=z['v'].astype(float),z['f'].astype(np.int64),z['l'].astype(int).copy(); W=np.load(sys.argv[2]); pr=z['protect'] if 'protect' in z else np.zeros(len(F),bool); par=np.arange(len(F))
def cut(pts,inside,lo,hi,seed,R,reach):
    """plane through pts; colour hi on the side of `inside`, lo on the other, only on the piece of cloth (no crossing of folds) that carries seed, within R of the points and `reach` of the plane"""
    global V,F,L,par
    m=pts.mean(0); n=np.linalg.svd(pts-m)[2][2]; n*=np.sign((inside-m)@n); print('off the plane mm',np.abs((pts-m)@n).round(2).tolist())
    C=V[F].mean(1); N=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); A=np.linalg.norm(N,axis=1); N/=A[:,None]+1e-15; use=np.isin(L,(lo,hi))&(np.linalg.norm(C-m,axis=1)<R)&(A>1e-7); a,b,_=adj(F,len(V)); q=use[a]&use[b]; dot=(N[a]*N[b]).sum(1); conc=((C[b]-C[a])*N[a]).sum(1)>1e-4; q&=~(conc&(dot<.8)); g=cc(coo_matrix((np.ones(q.sum()),(a[q],b[q])),(len(F),)*2),False)[1]
    sel=use&(g==g[np.where(use,np.linalg.norm(C-seed,axis=1),9e9).argmin()])&(np.abs((C-m)@n)<reach); s=np.full(len(V),np.nan); v=np.unique(F[sel]); s[v]=(V[v]-m)@n; out=np.ones(len(F),bool); out[sel]=False
    V,F,(L,par,sl),k=split(V,F,s,[L,par,sel])[:4]; C2=V[F].mean(1); new=np.where((C2-m)@n>0,hi,lo); ar=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2; ch=sl&(new!=L)&np.isin(L,(lo,hi)); print('cloth mm2',ar[sl].sum().round(1),'changed',ar[ch].sum().round(2),'cut',k); L=L.copy(); L[ch]=new[ch]
g=lambda n,p: np.array([W[n][y,x] for x,y in p],float)
cut(np.r_[g('scF',((262,322),(307,256),(345,200))),g('scTop',((330,450),(284,530),(240,592)))],g('scF',((400,280),))[0],3,5,g('scF',((300,262),))[0],9,2.6)
E0=[];C=V[F].mean(1); a,b,e=adj(F,len(V)); m=((L[a]==3)&(L[b]==4)|(L[a]==4)&(L[b]==3)); mid=V[e[m]].mean(1); lab=g('fr',((160,300),(230,308),(300,315))); print('front line z',lab[:,2].round(2).tolist())
t=mid[(np.abs(mid[:,2]-np.interp(mid[:,0],lab[:,0],lab[:,2]))<.35)&(mid[:,0]>lab[0,0]-.5)&(mid[:,0]<lab[2,0]+.5)&(mid[:,1]<lab[:,1].max()+1.2)]; print('edge points',len(t))
k=np.polyfit(t[:,0],t[:,2],1); print('slope',k.round(3)); x=np.linspace(t[:,0].min(),t[:,0].max(),4); y=np.interp(x,np.sort(t[:,0]),t[np.argsort(t[:,0]),1]); P0=np.r_[np.c_[x,y,np.polyval(k,x)],np.c_[x,y+4,np.polyval(k,x)]]
cut(P0,P0[:4].mean(0)+[0,0,3],3,4,P0[1]+[0,0,.3],9,1.6)
keep={q:v[par] for q,v in z.items() if q not in('v','f','l') and getattr(v,'ndim',0) and len(v)==len(z['l'])}; np.savez(sys.argv[3],v=V,f=F,l=L,**keep); print('faces',len(z['l']),'->',len(F))
