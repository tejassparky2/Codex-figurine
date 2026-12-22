"""f_biscuit.py LADY.npz DOG.npz LADY_OUT DOG_OUT [GAP .2] : the split left thin shards of the dog's lips on her biscuit.  Biscuit = a clean block (box fitted to its real faces); everything outside it goes back to the dog; the dog's mouth gets GAP mm of glue room round it"""
import sys,numpy as np,manifold3d as m3
from scipy.spatial import cKDTree
a=sys.argv; GAP=float(a[5]) if len(a)>5 else .2
def man(z,i): f=z['f'].astype('u4'); return m3.Manifold(m3.Mesh(vert_properties=z['v'].astype('f4'),tri_verts=f,run_index=np.array([0,3*len(f)],'u4'),run_original_id=np.array([i],'u4'),face_id=np.arange(len(f),dtype='u4')))
ZL,ZD=[dict(np.load(p,allow_pickle=True)) for p in a[1:3]]; L,D=man(ZL,1),man(ZD,2); v=ZL['v'].astype(float); f=ZL['f'].astype(int); l=ZL['l'].astype(int); T=v[f]; n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); ar=np.linalg.norm(n,axis=1)/2; n/=2*ar[:,None]+1e-15; c=T.mean(1)
y=(l==4)&(c[:,0]>12)
# block axes = the three big face directions (area-weighted), greedy
N,W=n[y],ar[y]; axs=[]
for k in range(3):
    M=N if not axs else N-np.dot(N,np.array(axs).T)@np.array(axs); ok=(np.abs(N@np.array(axs).T)<.35).all(1) if axs else np.ones(len(N),bool); best=max((N[i] for i in np.random.default_rng(0).choice(np.flatnonzero(ok),400)),key=lambda q:W[ok][np.abs(N[ok]@q)>.97].sum()); s=ok&(np.abs(N@best)>.95); q=(N[s]*np.sign(N[s]@best)[:,None]*W[s,None]).sum(0); 
    for b in axs: q=q-(q@b)*b
    axs.append(q/np.linalg.norm(q))
R=np.array(axs); print('block axes',R.round(2).tolist()); P=c[y]@R.T; lim=[]
for k in range(3):
    s=np.abs(N@R[k])>.93; h=[]
    for sg in (-1,1):
        m=s&(np.sign(N@R[k])==sg); o=np.argsort(P[m,k]); cw=np.cumsum(W[m][o]); hh,e=np.histogram(P[m,k],np.arange(P[:,k].min()-.2,P[:,k].max()+.4,.2),weights=W[m]); h.append((round(float(e[hh.argmax()]+.1),2),round(float(hh.max()),1),round(float(W[m].sum()),1)))
    lim.append(h); print('axis',k,'extent %.2f..%.2f'%(P[:,k].min(),P[:,k].max()),'main faces (pos, mm2 there, total)',h)
np.savez('projects/scarf_lady_labrador/split8/block.npz',R=R,lim=np.array([[h[0][0],h[1][0]] for h in lim]))
B=np.array([[-85.2,-81.75],[.24,9.25],[-56.3,-39.]]); PL=[]                                   # real faces of the block: planes fitted to its own flat faces near the dog
Qa=c@R.T; Na=n@R.T
for k,sg,pos in ((0,1,-81.97),(0,-1,-85.17),(1,-1,.30),(1,1,9.25),(2,-1,-56.3)): PL.append((R[k]*sg,R[k]*pos))     # measured from inside the block (grid of first walls)
def outside(X): return np.max([(X-q_)@n_ for n_,q_ in PL],0)
def box(b):
    q=np.array([[b[0][i],b[1][j],b[2][k]] for i in (0,1) for j in (0,1) for k in (0,1)])@R; return m3.Manifold.hull_points(q.astype('f4'))
zone=box([[-90,-75],[-9,14],[-62,-51.2]])                                                        # only the half near the dog; the hand is never touched
BLK=box([[-90,-75],[-9,14],[-62,-38.]])
for n_,q_ in PL: BLK=BLK.trim_by_plane((-n_).tolist(),float(-n_@q_))
pr=Qa[y&(np.abs(Qa[:,2]+49.4)<.5)][:,:2]; an=np.linspace(0,2*np.pi,16,endpoint=False); pr=(pr[:,None]+.04*np.c_[np.cos(an),np.sin(an)][None]).reshape(-1,2); print('clean outline at -49.4:',pr.min(0).round(2),pr.max(0).round(2))
from scipy.spatial import ConvexHull
pr=pr[ConvexHull(pr).vertices]; BLK=BLK^m3.Manifold.hull_points((np.r_[np.c_[pr,np.full(len(pr),-62.)],np.c_[pr,np.full(len(pr),-38.)]]@R).astype('f4'))
bits=sorted(((L^zone)-BLK).decompose(),key=lambda q:-q.volume()); mv=[]
for b in bits:
    m=b.to_mesh(); fi=np.asarray(m.face_id); r_=np.asarray(m.run_index)//3; own=np.concatenate([np.arange(a_,b_) for a_,b_,i in zip(r_[:-1],r_[1:],np.asarray(m.run_original_id)) if i==1] or [np.zeros(0,int)]); lab=np.bincount(l[fi[own]],minlength=8); lab_ok=lab[0]==0
    if b.volume()>.002: print('  piece %.3f mm3'%b.volume(),'at',np.asarray(m.vert_properties)[:,:3].mean(0).round(1),'labels',lab.tolist(),'-> dog' if lab_ok else 'STAYS (hand)')
    if lab_ok: mv.append(b)
S=m3.Manifold.batch_boolean(mv,m3.OpType.Add); L2=L-(zone-BLK); bod=sorted(L2.decompose(),key=lambda q:-q.volume()); print('lady bodies',[round(q.volume(),3) for q in bod[:4]]); L2=bod[0]
q=np.asarray((L2^BLK^box([[-90,-75],[-9,14],[-62,-42.]])).to_mesh().vert_properties)[:,:3]
off=np.array([[i,j,k] for i in (-1,1) for j in (-1,1) for k in (-1,1)])*GAP@R; H=m3.Manifold.hull_points((q[:,None]+off[None]).reshape(-1,3).astype('f4'))
S=(L^zone)-BLK; D2=(D+S)-H; bod=sorted(D2.decompose(),key=lambda q:-q.volume()); print('dog bodies',[round(q.volume(),3) for q in bod[:6]]); 
keep=[b for b in bod[1:] if b.volume()>.05]; D2=bod[0]; print('dropped loose bits',len(bod)-1,'%.3f mm3'%sum(b.volume() for b in bod[1:])); print('overlap lady|dog %.4f mm3'%(L2^D2).volume(),'closest %.3f mm'%L2.min_gap(D2,1.) )
def out(M,path,ZZ,me,other):
    m=M.to_mesh(); V=np.asarray(m.vert_properties)[:,:3]; F=np.asarray(m.tri_verts).astype(np.int64); r=np.asarray(m.run_index)//3; oid=np.asarray(m.run_original_id); fi=np.asarray(m.face_id).astype(np.int64); src=np.zeros(len(F),int)
    for a_,b_,i in zip(r[:-1],r[1:],oid): src[a_:b_]=i
    lab=np.full(len(F),-1); k=src==me; lab[k]=ZZ['l'][fi[k]]
    if me==2: k=src==1; q_=ZL['l'][np.clip(fi,0,len(l)-1)]; lab[k&(q_!=4)]=q_[k&(q_!=4)]
    else: k=src==0; lab[k]=4; C_=V[F].mean(1); t_=(lab==4)&(C_[:,0]>12)&(outside(C_)>.3); lab[t_]=0; print('yellow on fingers -> skin',int(t_.sum()))
    C=V[F].mean(1); u=lab<0
    if me==2: k=src==2; joint=u|(k&(ZZ['cap'][np.where(k,fi,0)].astype(bool))&(C[:,2]>40)); lab[joint]=7; u=lab<0; print('dog joint faces -> pink',int(joint.sum()))
    cand=(~u)&(lab!=4) if me==2 else ~u
    if u.any(): lab[u]=lab[cand][cKDTree(C[cand]).query(C[u])[1]]
    cp=np.zeros(len(F),bool); k=src==me; cp[k]=ZZ['cap'][fi[k]]; e=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); _,nn=np.unique(e[:,0]*len(V)+e[:,1],return_counts=True); print(path,'faces',len(F),'open',int((nn!=2).sum()),'new faces',int(u.sum())); np.savez(path,v=V,f=F.astype('i4'),l=lab.astype('i4'),cap=cp,protect=np.zeros(len(F),bool))
out(L2,a[3],ZL,1,2); out(D2,a[4],ZD,2,1)
