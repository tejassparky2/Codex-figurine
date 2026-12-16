"""b1_rings.py IN.npz OUT.npz : every sculpted bangle = one colour (art order gold, purple x2, gold x2, purple x2, gold).
Grooves tracked on the unrolled map -> middle line of each ring = seed -> flood over the surface that stops at the deepest groove (watershed on clay curvature); skin and saree are seeded from their old paint >= 1.2 mm inside, so the forearm / saree edge lands on its crease too.  Then edge_cut (no pins)."""
import sys,heapq; sys.path[:0]=["../../scripts/auto","../../scripts","../..","../../scripts/qa"]
import numpy as np, clay_lines as CL, edge_cut as EC
from qa_az.core import Part
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree
z=dict(np.load(sys.argv[1])); V=z["v"].astype(float); F=z["f"].astype(np.int64); L=z["l"].astype(np.int64).copy(); L[z["brush_gold"].astype(bool)]=6; cap=z["cap"].astype(bool); C=V[F].mean(1)
m=np.load("color_r3o/work/map.npz"); H,t,th,Fd=m["H"],m["t"],m["th"],m["Fd"]; cy=np.load("color_r3o/work/cyl.npz"); n=len(th)
print("cap share of map, by 30 deg",[round(float(cap[np.maximum(Fd[:,k:k+60],0)].mean()),2) for k in range(0,n,60)])
h=np.where(np.isfinite(H),H,0); K=np.gradient(np.gradient(gaussian_filter(h,(2.0,3.0),mode=("nearest","wrap")),axis=0),axis=0)/0.05**2       # > 0 = groove
V0=[-8.7,-7.27,-5.47,-3.67,-1.73,0.43,2.5,4.67,6.6]; J0=180; RNG=[(-78,186),(-78,186),(-70,186),(-70,170),(-60,150),(-25,170),(-5,178),(-3,182),(-3,180)]
TR=[]
for k,(v0,(a,b)) in enumerate(zip(V0,RNG)):
    tr={}
    for sgn in (1,-1):
        cur=v0; sl=0.0; j=J0
        while a*2<=j<=b*2:
            jj=j%n; w=np.abs(t-(cur+sl))<0.30; q=np.flatnonzero(w); s=K[q,jj]-2.0*(t[q]-(cur+sl))**2*4; new=t[q[s.argmax()]]; new=0.6*(cur+sl)+0.4*new; sl=0.9*sl+0.1*(new-cur); cur=new; tr[j]=cur; j+=sgn
    TR.append(tr)
NAM=[6,4,4,6,6,4,4,6]; seeds=[]; pts=[]
for k in range(8):
    js=sorted(set(TR[k])&set(TR[k+1]))
    for j in js:
        mid=0.5*(TR[k][j]+TR[k+1][j]); jj=j%n; i=int(np.abs(t-mid).argmin()); f=Fd[i,jj]
        if f<0 or cap[f]: continue
        wd=TR[k+1][j]-TR[k][j]
        if wd<1.2 or wd>2.8: continue
        # the sample must sit on the raised ring, never on the surface beside it
        if H[i,jj]<np.nanmax(H[max(0,i-14):i+15,jj])-0.45: continue
        if K[i,jj]>0.3: continue
        seeds.append((f,k)); pts.append(C[f])
seeds=np.array(seeds); pts=np.array(pts); print("ring seeds",np.bincount(seeds[:,1]))
# each ring as a circle in its own plane -> seeds all the way round (underside too)
fn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); fn/=np.maximum(np.linalg.norm(fn,axis=1),1e-12)[:,None]; O=cy["O"]; loc=np.flatnonzero(np.linalg.norm(C-O,axis=1)<20); band=np.zeros(len(F),bool); ext=[]
for k in range(8):
    p=pts[seeds[:,1]==k]; m0=p.mean(0); nn=np.linalg.svd(p-m0,full_matrices=False)[2][2]; e1=np.linalg.svd(p-m0,full_matrices=False)[2][0]; e2=np.cross(nn,e1); X=np.c_[(p-m0)@e1,(p-m0)@e2]; q=np.linalg.lstsq(np.c_[2*X,np.ones(len(X))],(X**2).sum(1),rcond=None)[0]; R=np.sqrt(q[2]+q[0]**2+q[1]**2); rs=np.hypot(X[:,0]-q[0],X[:,1]-q[1])-R; hs=(p-m0)@nn
    an=np.arctan2(X[:,1]-q[1],X[:,0]-q[0]); G=lambda a:np.c_[np.ones(len(a)),np.cos(a),np.sin(a),np.cos(2*a),np.sin(2*a)]; W=np.diag([0,0,0,1.,1.])*len(p)*0.02; cr=np.linalg.solve(G(an).T@G(an)+W,G(an).T@rs); ch=np.linalg.solve(G(an).T@G(an)+W,G(an).T@hs)
    D=C[loc]-m0; x=D@e1-q[0]; y=D@e2-q[1]; a=np.arctan2(y,x); dr=np.hypot(x,y)-R-G(a)@cr; dh=D@nn-G(a)@ch; ou=(fn[loc]*((np.cos(a)[:,None]*e1)+np.sin(a)[:,None]*e2)).sum(1)
    sd=(np.abs(dh)<0.30)&(np.abs(dr)<(1.1 if k in(5,6) else 0.55))&(ou>0.6)&~cap[loc]; ext.append(np.c_[loc[sd],np.full(sd.sum(),k)]); band[loc[(np.abs(dh)<1.15)&(dr>-1.6)&(dr<0.8)]]=True
    if k==7:                                                                        # beside the last ring (elbow side) and inside its circle = the arm itself, never saree
        sd_=np.sign(np.array((12.,-27,16)-m0)@nn); inarm=np.zeros(len(F),bool); w_=loc[(dh*sd_>0.6)&(dh*sd_<6.0)&(dr<-1.3)&(dr>-5)&(ou>0.2)&(L[loc]!=0)]; inarm[w_]=True; print("arm faces beside ring 7",inarm.sum())
    print("ring",k,"R",R.round(2),"fit resid p95 r/h",np.percentile(np.abs(rs-G(an)@cr),95).round(2),np.percentile(np.abs(hs-G(an)@ch),95).round(2),"arc deg seeds",len(np.unique(np.degrees(an)//5))*5,"->",len(np.unique(np.degrees(a[sd])//5))*5)
seeds=np.vstack([seeds]+ext); pts=C[seeds[:,0]]
near=np.linalg.norm(C-O,axis=1)<26; arm=(C[:,0]>-6)&(C[:,0]<27)&(C[:,1]<-14)&(C[:,2]>4)&(C[:,2]<30); near|=arm; idx=np.flatnonzero(near); P=Part(V,F,L); lo,hi=C[idx].min(0)-1,C[idx].max(0)+1; Q,box=CL.crop(P,lo,hi); kf,ke,E=CL.curvature(Q,0.12); fa,fb=E["fa"],E["fb"]; inv=np.full(len(F),-1); inv[box]=np.arange(len(box)); Lq=L[box]; cq=C[box]; cp=cap[box]
bd=Lq[fa]!=Lq[fb]; dB=cKDTree(0.5*(cq[fa[bd]]+cq[fb[bd]])).query(cq)[0]; dR=cKDTree(pts).query(cq)[0]
lab=np.full(len(box),-1)                                                             # 0..7 rings, 8 skin, 9 saree, 10.. other colours (as they are), locked
zone=(dR<9.0)|arm[box]; bn=band[box]
lab[(Lq==0)&(dR>1.8)&(dB>1.2)&~bn]=8; lab[(Lq==4)&(dR>2.2)&(dB>1.2)&~bn]=9; brd=(Lq==6)&(dR>3.0)&~bn; lab[brd&(dB>0.7)]=11; oth=~np.isin(Lq,(0,4,6)); lab[oth]=10; lab[~zone&(Lq==0)]=8; lab[~zone&(Lq==4)]=9; sb=bd&((Lq[fa]==0)|(Lq[fb]==0)); dS=cKDTree(0.5*(cq[fa[sb]]+cq[fb[sb]])).query(cq)[0]; far=(dS>1.3)&(dR>2.5)&~bn; lab[far&(Lq==4)]=9; lab[far&(Lq==6)]=11; lab[far&(Lq==0)]=8   # only edges against SKIN move outside the bangles; the saree border keeps its own edge
lab[~zone&(Lq==6)]=11; lock=cp|~zone|oth
lab[cp&(Lq==0)]=8; lab[cp&(Lq==4)]=9; lab[cp&(Lq==6)]=10
ia=inarm[box]&~cp; lab[ia]=-1; sf=inv[seeds[:,0]]; lab[sf]=seeds[:,1]
wr=np.maximum(0,-ke); N=len(box); o=np.r_[fa,fb]; p=np.r_[fb,fa]; w2=np.r_[wr,wr]; s=np.argsort(o,kind="stable"); o,p,w2=o[s],p[s],w2[s]; ptr=np.searchsorted(o,np.arange(N+1))
hq=[]; done=lab>=0; cnt=0; done[np.flatnonzero(cp)]=True
lab0=lab.copy()
for i in np.flatnonzero(lab>=0):
    for q in range(ptr[i],ptr[i+1]):
        if lab[p[q]]<0: heapq.heappush(hq,(round(w2[q],2),cnt,p[q],lab[i])); cnt+=1
while hq:
    lv,_,i,k=heapq.heappop(hq)
    if lab[i]>=0: continue
    lab[i]=k
    for q in range(ptr[i],ptr[i+1]):
        j=p[q]
        if lab[j]<0 and not cp[j]: heapq.heappush(hq,(max(lv,round(w2[q],2)),cnt,j,k)); cnt+=1
A=np.linalg.norm(np.cross(Q.V[Q.F[:,1]]-Q.V[Q.F[:,0]],Q.V[Q.F[:,2]]-Q.V[Q.F[:,0]]),axis=1)/2
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
for k_,to,mx in ((9,8,25),(8,9,0),(7,6,0)):                                        # a small saree-coloured patch alone on the forearm = skin
    if not mx: continue
    sm=(lab[fa]==k_)&(lab[fb]==k_); cc=connected_components(coo_matrix((np.ones(sm.sum()),(fa[sm],fb[sm])),shape=(N,N)),directed=False)[1]; ar=np.bincount(cc,A*(lab==k_)); q=(lab==k_)&(ar[cc]<mx)&~cp; print("small patches",k_,"->",to,A[q].sum().round(2),"mm2"); lab[q]=to
for _ in range(3):                                                                  # a ring colour sitting alone beside its ring -> the part it touches most
    sm=lab[fa]==lab[fb]; cc=connected_components(coo_matrix((np.ones(sm.sum()),(fa[sm],fb[sm])),shape=(N,N)),directed=False)[1]; ar=np.bincount(cc,A)
    for k_ in range(8):
        u=np.unique(cc[lab==k_]); 
        for c_ in u[ar[u]<ar[u].max()]:
            b_=((cc[fa]==c_)^(cc[fb]==c_)); nb=np.where(cc[fa[b_]]==c_,lab[fb[b_]],lab[fa[b_]]); nb=nb[nb!=k_]
            if len(nb) and ar[c_]<20: print("  stray piece of ring",k_,ar[c_].round(2),"mm2 ->",np.bincount(nb).argmax()) if ar[c_]>0.3 else None; lab[(cc==c_)&~cp]=np.bincount(nb).argmax()
print("ring areas mm2",[round(float(A[lab==k].sum()),1) for k in range(8)],"left",int((lab<0).sum()))
col=np.array(NAM+[0,4,0,6]); new=Lq.copy(); k=(lab>=0)&(lab!=10)&~cp; new[k]=col[lab[k]]
for a in (0,4,6):
    for b in (0,4,6):
        if a!=b: print(f"  {a}->{b}: {A[(Lq==a)&(new==b)].sum():.1f} mm2",end="")
print(); L1=L.copy(); L1[box]=new; ringq=np.full(len(F),-1); ringq[box]=lab
fr=np.zeros(len(F),bool); fr[box]=zone&~cp; V2,F2,L2,par=V,F,L1,np.arange(len(F))
for sg,dr in ((0.25,0.25),(0.15,0.12)):
    V2,F2,L2,q=EC.cut_region(V2,F2,L2,fr[par],sigma=sg,drift=dr,band=0.8,crease_deg=181.0,valley_k0=0); par=par[q]
for k_ in z:
    if k_ not in("v","f") and len(z[k_])==len(F): z[k_]=z[k_][par]
gold=L2==6; l=L2.copy(); old=z["l"].astype(int); l[gold]=old[gold]; l[gold&(old==0)]=4      # purple filament under every gold part (as everywhere else)
z["v"],z["f"],z["brush_gold"],z["l"]=V2,F2,gold,l.astype(z["l"].dtype); np.savez(sys.argv[2],**z)
np.savez("color_r3o/work/rings.npz",ring=ringq[par]); import trimesh; T=trimesh.Trimesh(V2,F2,process=False); print(len(F),"->",len(F2),"watertight",T.is_watertight,T.body_count)
