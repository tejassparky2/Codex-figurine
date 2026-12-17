"""q5_hairline.py IN OUT : owner 2026-12-18 "Clean the hairline notches first well".  One smooth 3D curve traced on the bare clay (hz.py views: her right temple -> parting -> left),
conforming cut along it, hair black on one side and skin on the other within 2 mm, then the faint clay strands left on the skin side are smoothed (rule: clay follows paint)."""
import sys, math; sys.path[:0]=["scripts","scripts/auto",".",__file__.rsplit("q5_",1)[0]]
import numpy as np, scipy.sparse as sp; from scipy.sparse.csgraph import connected_components; from scipy.ndimage import gaussian_filter1d; from scipy.spatial import cKDTree
import quick_render as Q, hz; from clay_smooth import smooth_along; from pipeline.conforming_cut import split
z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); L=z["l"].astype(np.int16).copy(); cap=z["cap"].copy(); bg=z["brush_gold"].copy(); S=Q.Studio(V,F,L,["#808080"]*8); CAM={v:hz.cam(S,v)[1] for v in hz.VIEWS}; V0=V.copy()
def lift(v,pts):
    y,t,tg=CAM[v]; a=math.radians(y); R=np.array([[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1]]); e=math.radians(12); d=np.array([0,math.cos(e),-math.sin(e)]); X=(V0-S.c.astype(float))@R.T; w=X-(tg-d*1400); o=[]
    for x,q in pts:
        r=d+np.array([1.,0,0])*(x-500)/500*t+np.cross([1.,0,0],d)*(500-q)/500*t; r/=np.linalg.norm(r); s=w@r; i=np.flatnonzero(np.linalg.norm(w-s[:,None]*r,axis=1)<.3); i=i[s[i]<s[i].min()+.5]; i=i[np.linalg.norm(w[i]-s[i][:,None]*r,axis=1).argmin()][None]; o.append(V0[i[s[i].argmin()]])
    return np.array(o)
print({v:round(CAM[v][1]*2800/1000,4) for v in CAM},"mm per pixel")
C=np.vstack([lift("burn",[(20,300),(70,350),(130,402),(190,443),(250,475),(310,495),(375,500),(425,487),(455,450),(478,398),(515,345),(543,290),(556,230),(563,165),(572,95)]),
             lift("right",[(178,842),(205,806),(255,779),(312,750),(382,705),(452,653),(499,602),(534,554),(574,504),(605,452),(624,402),(627,345),(632,295),(655,258),(695,236),(745,214),(792,186),(826,152)]),
             lift("top",[(215,607),(270,603),(340,599),(400,588),(430,596),(470,620),(520,638),(565,638),(610,618),(655,592),(697,582),(732,594),(762,625),(800,660),(850,696)]),
             lift("left",[(345,400),(380,436),(425,470),(463,508),(487,552),(497,610),(492,660)])])
print("gaps between traced points, mm, max",np.linalg.norm(np.diff(C,axis=0),axis=1).max().round(2),"")
print(np.c_[np.arange(len(C)),C].round(1).tolist())
l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]; u=np.arange(0,l[-1],.04); K=np.stack([np.interp(u,l,C[:,i]) for i in range(3)],1); K=gaussian_filter1d(K,.45/.04,axis=0,mode="nearest"); tan=np.gradient(K,axis=0); tan/=np.linalg.norm(tan,axis=1)[:,None]; TK=cKDTree(K)
fn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); G=V[F].mean(1); near=np.flatnonzero(TK.query(G,distance_upper_bound=1.5)[0]<1.5); h=G[near]; nn=fn[near]; NK=np.zeros_like(K); idx=cKDTree(h).query_ball_point(K,1.2); NK=np.array([nn[i].sum(0) for i in idx]); NK/=np.linalg.norm(NK,axis=1)[:,None]; NK=gaussian_filter1d(NK,20,axis=0,mode="nearest"); NK/=np.linalg.norm(NK,axis=1)[:,None]
B=np.cross(NK,tan)                                                   # in the surface, across the line
def field(P):
    d,k=TK.query(P,distance_upper_bound=3); s=np.full(len(P),np.nan); m=np.isfinite(d)&(k>8)&(k<len(K)-9); w=P[m]-K[k[m]]; off=(w*NK[k[m]]).sum(1); x=(w*B[k[m]]).sum(1); x[np.abs(off)>1.4]=np.nan; s[m]=x; return s
up=field(V); hairv=np.unique(F[L==1]); g=np.nanmedian(up[hairv][np.abs(up[hairv])<1.5]); B*=np.sign(g); print("hair side sign",np.sign(g))
s=field(V); s[np.abs(s)>.5]=np.nan; V,F,(L,cap,bg),*_=split(V,F,s,[L,cap,bg]); c=field(V[F].mean(1)); ar=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2
a=(c>0)&(c<2)&(L==0); b=(c<0)&(c>-2)&(L==1); print("skin -> hair %.2f mm2, hair -> skin %.2f mm2"%(ar[a].sum(),ar[b].sum())); L[a]=1; L[b]=0
# ---- loose crumbs of either colour near the line
q=np.flatnonzero(np.isfinite(field(V[F].mean(1)))&np.isin(L,(0,1))); f=F[q]
for lab in (0,1):
    m=np.flatnonzero(L==lab); f=F[m]; n_,cc=connected_components(sp.coo_matrix((np.ones(2*len(f)),(np.r_[f[:,0],f[:,1]],np.r_[f[:,1],f[:,2]])),(len(V),)*2),False); cc=cc[f[:,0]]; A=np.bincount(cc,ar[m],n_); sm=np.isin(m,q)&(A[cc]<1.2); print("crumbs",("skin","hair")[lab],len(np.unique(cc[sm])),ar[m[sm]].sum().round(2),"mm2"); L[m[sm]]=1-lab
# ---- clay strands left on the skin side
N=V.copy()
for v,p,r in (("right",[(665,285),(730,262),(790,240)],.75),("right",[(660,345),(730,320),(805,290)],.75),("right",[(655,375),(730,352),(800,318)],.6),("burn",[(575,290),(575,350)],.5),("burn",[(490,470),(500,400),(545,340)],.5),("top",[(590,640),(560,690),(530,742)],.6),("top",[(625,640),(590,690)],.5),("top",[(745,650),(772,692),(815,705)],.6),("left",[(325,410),(380,455),(440,500)],.5)): N=smooth_along(N,F,lift(v,p),r,.6,3.4)
m_=np.linalg.norm(N-V,axis=1); N=V+(N-V)*np.minimum(1,.3/np.maximum(m_,1e-9))[:,None]
sv=field(V); k=np.where(np.isnan(sv),1,np.clip(-sv/.35,0,1)); k[np.unique(F[L==1])]=0; V=V+(N-V)*k[:,None]; print("clay moved max %.3f mm"%np.abs(np.linalg.norm((N-V),axis=1)*1).max())
e=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); k=np.unique(e[:,0]*(len(V)+1)+e[:,1],return_counts=True)[1]; print("edges not shared by 2:",(k!=2).sum(),"faces",len(F))
np.savez(sys.argv[2],v=V.astype(z["v"].dtype),f=F.astype(z["f"].dtype),l=L.astype(z["l"].dtype),cap=cap,brush_gold=bg)
