import sys; sys.path.insert(0,'projects/krishna_flute_seated/ready4'); from fx import *
m=M(W+'new.npz')
# flute = a cylinder: axis from the normals of its gold middle part, then every skin / green face lying on that cylinder is flute
C,N,A=m.C.cen,m.C.n,m.C.area; sd=[m.at('chestF',x,y) for x,y in ((330,170),(230,290),(300,220))]; near=np.zeros(len(C),bool)
for i in sd: near|=np.linalg.norm(C-C[i],axis=1)<4
r=m.reg(sd,m.con<10,near)&(m.l==G); w=A[r]; ax=np.linalg.eigh((N[r]*w[:,None]).T@N[r])[1][:,0]; c0=np.average(C[r],axis=0,weights=w)
for _ in range(3):
    Pm=np.eye(3)-np.outer(ax,ax); q=r&(np.abs(N@ax)<.15); K=(N[q]@Pm); K/=np.linalg.norm(K,axis=1)[:,None]; X=C[q]; M1=np.einsum('i,ijk->jk',A[q],np.eye(3)-K[:,:,None]*K[:,None,:]); b=np.einsum('i,ijk,ik->j',A[q],np.eye(3)-K[:,:,None]*K[:,None,:],X); c0=np.linalg.lstsq(M1+1e-9*np.eye(3),b,rcond=None)[0]; c0+=ax*((X.mean(0)-c0)@ax)
rel=C-c0; t=rel@ax; rad=rel-t[:,None]*ax; R=np.linalg.norm(rad,axis=1); R0=np.median(R[q]); rn=rad/np.maximum(R,1e-9)[:,None]; al=np.abs(t); g=(m.l==G)&(R<R0+.6)&(R>R0-.4)&((N*rn).sum(1)>.8); print('axis',ax.round(3),'radius',R0.round(2),'gold along',np.percentile(t[g&(al<45)],[1,50,99]).round(1))
fl=(np.abs(R-R0)<.22)&((N*rn).sum(1)>.9)&(al<45)&np.isin(m.l,[S,GR])
for k,n in ((S,'skin'),(GR,'green')): h=fl&(m.l==k); print('on the flute',n,A[h].sum().round(2),'mm2 at t',np.percentile(t[h],[0,50,100]).round(1) if h.any() else '')
m.l[fl]=G
# lower end: fitted again on its own gold faces (the flute is not perfectly straight)
def cyl(lo,hi,ax,c0):
    for _ in range(4):
        rel=C-c0; t=rel@ax; rad=rel-t[:,None]*ax; R=np.linalg.norm(rad,axis=1); rn=rad/np.maximum(R,1e-9)[:,None]; q=(t>lo)&(t<hi)&(np.abs(R-R0)<.35)&((N*rn).sum(1)>.93)&(m.l==G); K=N[q]-(N[q]@ax)[:,None]*ax; K/=np.linalg.norm(K,axis=1)[:,None]; w=A[q]
        ax2=np.linalg.eigh((N[q]*w[:,None]).T@N[q])[1][:,0]; ax=ax2 if ax2@ax>0 else -ax2; Q=np.eye(3)[None]-K[:,:,None]*K[:,None,:]; c1=np.linalg.lstsq(np.einsum('i,ijk->jk',w,Q)+1e-9*np.eye(3),np.einsum('i,ijk,ik->j',w,Q,C[q]),rcond=None)[0]; c0=c1+ax*((c0-c1)@ax)
    return ax,c0
ax2,c2=cyl(-25,4,ax,c0); rel=C-c2; t2=rel@ax2; rad=rel-t2[:,None]*ax2; R=np.linalg.norm(rad,axis=1); rn=rad/np.maximum(R,1e-9)[:,None]; fl=(R<R0+.28+.17*(t2<-9))&(R>R0-.45-.3*(t2<-9))&((N*rn).sum(1)>np.where(t2<-9,.78,.86))&(t2>-27)&(t2<4)&(m.l==S); print('lower flute skin',A[fl].sum().round(2),'axis turned deg',np.degrees(np.arccos(min(1,ax@ax2))).round(2)); m.l[fl]=G
m.grow('bead',[(470,400),(515,390),(500,500)],G,2.0,12)
m.grow('under',[(120,183),(463,238)],GR,1.2,12); m.grow('under',[(150,220),(455,290)],GR,1.2,12)
m.grow('fluteback',[(110,150),(130,130)],G,7,10,[GR])
m.grow('chestL',[(355,270),(345,300),(325,372),(322,405),(318,450)],G,1.0,14,[S])
m.grow('stolechest',[(100,150),(130,60),(85,200)],S,4,10,[GR]); m.grow('neckgold',[(470,100),(490,70)],S,2,10,[G])
m.grow('neckblack',[(40,190),(85,245)],GR,1.4,12,[B]); m.grow('neckblack',[(145,250),(100,180)],G,1.4,12,[B,S])
m.grow('armcrumb',[(515,255)],S,1.5,10,[G]); m.grow('ring',[(165,310),(200,318),(115,285)],G,2.2,12,[S]); m.grow('crownL',[(270,265)],G,.8,12,[B])

def tube(v,P,r,to,frm,ext=.16):  # rope = everything within r of the line through the picked middle points
    ii=[m.at(v,x,y) for x,y in P]; Q=C[ii]-N[ii]*r; h=np.zeros(len(C),bool)
    for a,b in zip(Q,Q[1:]):
        d=b-a; L=np.linalg.norm(d); d/=L; k=np.clip((C-a)@d,-.2,L+.2); q_=C-a-k[:,None]*d; D_=np.linalg.norm(q_,axis=1); h|=(D_<r+ext)&(((N*q_).sum(1)/np.maximum(D_,1e-9))>.4)
    h&=np.isin(m.l,frm); print('tube',v,A[h].sum().round(2)); m.l[h]=to
tube('cordB',[(145,0),(128,60),(110,120),(97,180),(85,240),(76,300),(73,360),(80,420),(105,480),(135,525)],.9,G,[GR],.3)
tube('cordM',[(0,300),(60,318),(120,330),(180,338),(240,340),(300,335),(340,322),(380,300)],.9,G,[GR],.3); tube('cordM2',[(60,0),(100,40),(132,75),(170,97),(230,125),(300,148),(380,160),(470,163),(538,166)],.9,G,[GR],.3)
tube('ropeL',[(212,200),(225,240),(250,285),(300,315)],.9,G,[GR],.3); m.grow('ropeL',[(110,190),(135,205),(85,185)],S,2,10,[G]); m.grow('neckg2',[(375,180),(410,215),(355,250),(275,340)],S,2,10,[G])
m.grow('cord',[(100,190),(170,130)],G,3,20,[GR]); m.grow('cordL',[(60,190),(200,185),(350,150),(470,110)],G,3,20,[GR])
m.grow('fluteback',[(105,100),(100,140)],G,1.5,10,[GR]); m.grow('crownL',[(270,250),(285,285),(268,265)],G,.8,14,[B])
m.grow('chain0',[(425,60),(440,75),(468,150),(462,140),(485,180)],G,.6,14,[GR,S]); m.grow('chestF',[(245,145),(255,130),(262,165)],G,.8,14,[GR,S])
m.grow('chestF',[(500,360),(490,385),(515,310)],S,4,10,[GR]); m.grow('chestF',[(380,255),(375,290)],S,2,10,[G])
m.grow('thumb2',[(355,350)],GR,2.4,12,[S,G]); m.grow('chestL',[(275,330),(230,420)],GR,2.4,12,[S])
h=(m.l==G)&(m.l0==G)&(np.linalg.norm(C-C[m.at('chestL',178,400)],axis=1)<.7); m.grow('chestL',[(178,400)],GR,.7,12,[G])


def chain(v,P,r,to,frm):   # tiny bead chain on the chest: everything within r of the picked line
    ii=[m.at(v,x,y) for x,y in P]; Q=C[ii]; h=np.zeros(len(C),bool)
    for a,b in zip(Q,Q[1:]): d=b-a; L=np.linalg.norm(d); d/=L; k=np.clip((C-a)@d,0,L); h|=np.linalg.norm(C-a-k[:,None]*d,axis=1)<r
    h&=np.isin(m.l,frm); print('chain',v,A[h].sum().round(2)); m.l[h]=to
m.grow('belt',[(200,148),(150,148),(300,155),(400,150),(470,125),(350,150)],G,3.2,9,[S]); m.patch('belt',[(375,155),(430,143)],G,1.5)
m.grow('chestT',[(275,190),(300,195),(315,205)],S,1.6,10,[GR])
chain('chestT',[(165,75),(185,110),(205,150),(230,180),(262,205),(300,212),(340,208),(375,200)],.42,G,[S,GR])
# back cloth / skin: one clean line down from the rope to the belt
# owner circles 2026-12-23 ~02:07
chain('k1',[(240,10),(230,60),(212,110),(205,150),(195,195),(180,240),(170,300),(162,350),(155,390)],.40,G,[S,GR]); m.grow('k1',[(250,215),(225,245),(262,195),(215,262)],GR,1.7,12,[S,GR,G] if False else [S])
m.grow('k1',[(270,100),(330,60)],GR,1.6,12,[G])
m.grow('k1',[(262,230),(240,215),(225,265),(212,230)],GR,1.7,10,[S,G]); m.grow('chestT',[(140,105),(165,145),(195,180),(232,200),(275,250)],GR,1.6,9,[G])
m.grow('k3',[(30,60),(38,110),(50,170),(62,225)],G,8,8,[GR]); m.grow('k2',[(200,295),(360,500),(355,520)],G,3,8,[GR]); m.grow('bead',[(388,220),(400,330),(412,450),(368,160)],G,6,8,[GR]); m.grow('chestT',[(92,335),(115,375),(145,415)],G,6,8,[GR])
# places the new off-fold list found (scripts/qa/off_fold.py)
m.grow('o44',[(285,258),(265,262),(335,250)],GR,1.3,10,[S]); m.grow('chestT',[(40,297),(25,285)],G,2.2,9,[S])
m.grow('o18',[(250,258),(262,240),(290,240),(320,240)],GR,2.4,9,[S]); m.patch('o31',[(247,258),(288,282)],S,1.5); m.grow('o36',[(272,233)],GR,1.,9,[B]); m.grow('o55',[(255,171),(355,255),(473,322),(137,96)],G,3,9,[S])
m.patch('o55',[(171,160),(242,215),(446,358)],G,1.); m.grow('o56',[(304,214)],S,.8,9,[G])
m.grow('o56',[(218,184),(168,251),(268,218)],S,3.5,9,[GR]); m.grow('o67',[(362,50),(329,117)],S,3.5,9,[GR]); m.grow('o67',[(253,251)],G,.8,9,[GR])
m.grow('o16',[(305,298),(355,265),(221,349)],GR,4,9,[G]); m.grow('o8',[(27,159),(20,120)],S,1.5,9,[G])
chain('o11',[(255,131),(288,101),(322,59),(347,25)],.42,G,[S]); m.grow('o11',[(121,210)],GR,1.2,9,[G]); m.grow('o12',[(332,223),(285,273)],GR,1.2,9,[G])
at,h_,yw,el=VW['cordM2']; d_,r_,u_=SF.ray(yw,el); a0=np.array(at,float)
ch=m.l!=m.l0; from scipy.spatial import cKDTree as KD; seeds=[C[ch]]+[C[[m.at('stoleback',x,y)]] for x,y in ((290,440),(350,405),(430,385),(515,360))]+[C[[m.at('stoleend',x,y)]] for x,y in ((60,320),(120,325),(200,400),(300,450),(390,415),(440,425),(460,480))]
dd=KD(np.concatenate(seeds)).query(C,workers=-1,distance_upper_bound=3)[0]; pr=dd>np.where(ch.any(),.9,.9); far=KD(np.concatenate(seeds[1:])).query(C,distance_upper_bound=3)[0]; pr&=far>1.6; print('free to smooth',A[~pr].sum().round(0),'mm2 | changed in all',A[ch].sum().round(1))

sys.path[:0]=['.']; from pipeline.conforming_cut import split
V=m.V.astype(float); pxy=lambda X:((((X-a0)@r_)/h_+1)*270,(1-((X-a0)@u_)/h_)*270); c0_=C[m.at('cordM2',178,190)]
x,y=pxy(V); s=np.full(len(V),np.nan); inz=(np.linalg.norm(V-c0_,axis=1)<7)&(y>70)&(y<285); own=np.zeros(len(V),bool); own[np.unique(m.F[np.isin(m.l,[S,GR])])]=True; q=inz&own&(np.abs(x-172)<60); s[q]=(x[q]-172)/270*h_; s[np.abs(s)<1e-4]=1e-4
V2,F2,(L2,pr2,row),*_=split(V,m.F.astype(np.int64),s,[m.l.astype(np.int16),pr,np.arange(len(m.F))]); C2=V2[F2].mean(1); x,y=pxy(C2); N2=np.cross(V2[F2[:,1]]-V2[F2[:,0]],V2[F2[:,2]]-V2[F2[:,0]]); N2/=np.maximum(np.linalg.norm(N2,axis=1),1e-12)[:,None]
z=(np.linalg.norm(C2-c0_,axis=1)<6)&np.isin(L2,[S,GR])&(np.abs(x-172)<45)&(y>95)&(y<268)&(N2@d_>.2); rope=lambda x:np.interp(x,[60,100,132,170,230,300],[0,40,75,97,125,148]); z&=y>rope(x)+12
L2[z&(x<172)]=GR; L2[z&(x>172)]=S; pr2[z]=False; print('faces',len(m.F),'->',len(F2))

# belly: the green cloth ends on a level line left and right of the beads (was torn, no fold in the clay there); the green beads between them stay
def level(V2,F2,L2,pr2,row,x0,x1,zb,up,dn):
    own=np.zeros(len(V2),bool); own[np.unique(F2[np.isin(L2,[S,GR])])]=True; q=own&(V2[:,0]>x0-1)&(V2[:,0]<x1+1)&(V2[:,1]>127)&(V2[:,1]<138)&(np.abs(V2[:,2]-zb)<4); s=np.full(len(V2),np.nan); s[q]=V2[q,2]-zb; s[np.abs(s)<1e-4]=1e-4
    V3,F3,(L3,p3,r3),*_=split(V2,F2.astype(np.int64),s,[L2,pr2,row]); X=V3[F3].mean(1); n_=np.cross(V3[F3[:,1]]-V3[F3[:,0]],V3[F3[:,2]]-V3[F3[:,0]]); aa=np.linalg.norm(n_,axis=1); n_/=np.maximum(aa,1e-12)[:,None]
    z=(X[:,0]>x0)&(X[:,0]<x1)&(X[:,1]>127)&(X[:,1]<138)&(n_[:,1]<-.5); u1=z&(L3==GR)&(X[:,2]>zb)&(X[:,2]<zb+up); u2=z&(L3==S)&(X[:,2]<zb)&(X[:,2]>zb-dn); print('level',zb,'to skin',(aa[u1].sum()/2).round(2),'to green',(aa[u2].sum()/2).round(2)); L3[u1]=S; L3[u2]=GR; p3[u1|u2]=False; return V3,F3,L3,p3,r3
V2,F2,L2,pr2,row=level(V2,F2,L2,pr2,row,124,127.8,32.3,4,1.2)
# back: smooth lower end of the green cloth on the gold dhoti (was torn in three places)
at,h_,yw,el=VW['stoleback']; d_,r_,u_=SF.ray(yw,el); a0=np.array(at,float); q0=C[m.at('stoleback',430,420)]; f_=np.poly1d(np.polyfit([318,340,365,400,430,470,505,535],[478,458,441,427,417,407,398,392],3)); c_=np.load(W+'vis.npz')['c'][row]
def go(V2,F2,L2,pr2,row,c_):
    x,y=pxy(V2); s=np.full(len(V2),np.nan); q=(np.linalg.norm(V2-q0,axis=1)<9)&(x>322)&(x<538)&(np.abs(y-f_(x))<40); own=np.zeros(len(V2),bool); own[np.unique(F2[np.isin(L2,[G,GR])])]=True; q&=own; s[q]=(f_(x[q])-y[q])/270*h_; s[np.abs(s)<1e-4]=1e-4
    V3,F3,(L3,p3,r3,c3),*_=split(V2,F2.astype(np.int64),s,[L2,pr2,row,c_]); X=V3[F3].mean(1); x,y=pxy(X); n=np.cross(V3[F3[:,1]]-V3[F3[:,0]],V3[F3[:,2]]-V3[F3[:,0]]); n/=np.maximum(np.linalg.norm(n,axis=1),1e-12)[:,None]
    z=(np.linalg.norm(X-q0,axis=1)<9)&np.isin(L3,[G,GR])&(x>322)&(x<538)&(np.abs(y-f_(x))<22)&(n@d_>.2); L3[z&(y<f_(x))]=GR; L3[z&(y>f_(x))]=G; p3[z]=False; print('stole back faces',len(F2),'->',len(F3)); return V3,F3,L3,p3,r3,c3
V2,F2,L2,pr2,row,c_=go(V2,F2,L2,pr2,row,c_)
# colours printed on a layer only for something nobody sees -> the colour beside it
zf=V2[F2][:,:,2]; lo,hi=zf.min(1),zf.max(1); ed=np.sort(np.r_[F2[:,[0,1]],F2[:,[1,2]],F2[:,[2,0]]],1); k=ed[:,0]*len(V2)+ed[:,1]; o=np.argsort(k,kind='stable'); fi=np.tile(np.arange(len(F2)),3)[o]; e=np.flatnonzero(k[o][1:]==k[o][:-1]); a_,b_=fi[e],fi[e+1]
for t_,z0_,z1_ in ((G,71.9,73.4),(S,17.7,18.0),(S,100.4,100.9),(GR,107.9,108.3),(B,61.0,61.35)):
    h=(L2==t_)&(lo<z1_)&(hi>z0_)&(c_<3); n0=h.sum(); ar=np.linalg.norm(np.cross(V2[F2[h,1]]-V2[F2[h,0]],V2[F2[h,2]]-V2[F2[h,0]]),axis=1).sum()/2
    for _ in range(60):
        cnt=np.zeros((len(F2),5),np.int32); u=h[a_]&~h[b_]; np.add.at(cnt,(a_[u],L2[b_[u]]),1); u=h[b_]&~h[a_]; np.add.at(cnt,(b_[u],L2[a_[u]]),1); cnt[:,t_]=0; w=cnt.max(1)>0
        if not w.any(): break
        L2[w]=cnt[w].argmax(1); h[w]=False
    print('hidden',t_,z0_,z1_,'faces',n0,'mm2',round(ar,2),'left',int(h.sum()))
np.savez(W+'s2.npz',v=V2,f=F2.astype(np.int32),l=L2,protect=pr2,row=row)
np.savez(W+'s1.npz',v=m.V,f=m.F,l=m.l.astype(np.int8))
sheet(m,['k1','o31','o36','o55','o56','o67','o16','o8','o11','o12','o28','o18'],W+'a1.jpg')
