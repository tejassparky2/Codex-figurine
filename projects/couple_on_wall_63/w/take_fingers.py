"""take_fingers.py IN.npz OUT.npz : takes the two extra rear fingers off each hand on the wall (Tripo added the side fingers of the back picture to the four of the front) and rounds the new side of the hand.
The curve of each hand runs from the slit between finger 2 and 3 (counted from behind) to the heel of the hand, read off slices 0.8 mm above the wall (order 63, 2 Jan 2027)."""
import sys,numpy as np,manifold3d as mf,scipy.sparse as sp; from scipy.sparse.linalg import spsolve; from scipy.spatial import cKDTree; from scipy.interpolate import splprep,splev
Z0=57.58; TOP=66.5
C={'hisR':([(-51.5,6.6),(-50.5,8.5),(-49.1,10.2),(-47.3,11.8),(-45.2,12.9),(-43,13.35)],[(-42.5,17),(-57,17),(-57,6.2)]),
   'herR':([(-1.6,8.75),(-.75,10.1),(.55,11.4),(2.2,12.5),(4.1,13.1),(6.2,13.35)],[(6.6,17),(-3.2,17),(-3.2,8.4)]),
   'herL':([(52.1,8.5),(51.35,9.9),(50.15,11.3),(48.6,12.65),(46.6,13.55),(44.3,13.8)],[(44,18),(58,18),(58,8.2)])}
z=np.load(sys.argv[1]); v,f,rgb=z['v'].astype(float),z['f'].astype(int),z['rgb']; per_face=len(rgb)==len(f); print('rgb per','face' if per_face else 'vertex',rgb.shape)
M=mf.Manifold(mf.Mesh(v.astype(np.float32),f.astype(np.uint32))); cut=None; L=[]
for n,(a,b) in C.items():
    t,_=splprep(np.array(a).T,s=0,k=3); c=np.array(splev(np.linspace(0,1,60),t)).T; p=np.r_[c,np.array(b)]
    if np.sum(p[:,0]*np.roll(p[:,1],-1)-np.roll(p[:,0],-1)*p[:,1])<0: p=p[::-1]
    k=mf.CrossSection([p.astype(np.float32)]).extrude(TOP-Z0).translate((0,0,Z0)); cut=k if cut is None else cut+k; L.append((n,c))
R=M-cut; parts=R.decompose(); parts.sort(key=lambda q:-q.volume()); print('pieces',len(parts),[round(q.volume(),2) for q in parts[:5]]); R=parts[0]; g=R.to_mesh(); V=np.asarray(g.vert_properties)[:,:3].astype(float); F=np.asarray(g.tri_verts).astype(int)
# cut faces = not on the old surface; finer there
for it in range(6):
    e=np.linalg.norm(V[F]-V[np.roll(F,-1,1)],axis=2); far=np.zeros(len(F),bool); cc=V[F].mean(1)
    near=np.zeros(len(F),bool)
    for n,c in L: near|=(cKDTree(c).query(cc[:,:2])[0]<3.2)&(cc[:,2]>Z0-.2)&(cc[:,2]<TOP)
    long=near&(e.max(1)>.34)
    if not long.any(): break
    E=np.sort(np.r_[F[long][:,[0,1]],F[long][:,[1,2]],F[long][:,[2,0]]],1); ln=np.linalg.norm(V[E[:,0]]-V[E[:,1]],axis=1); E=np.unique(E[ln>.34],axis=0); key={(a,b):i+len(V) for i,(a,b) in enumerate(E.tolist())}; V=np.r_[V,V[E].mean(1)]; keys=np.array(sorted(key)); N=V.shape[0]
    h=lambda a,b: np.minimum(a,b).astype(np.int64)*N+np.maximum(a,b); K=h(keys[:,0],keys[:,1]); o=np.argsort(K); val=np.array([key[tuple(q)] for q in keys.tolist()])[o]; K=K[o]
    def mid(a,b): q=h(a,b); i=np.clip(np.searchsorted(K,q),0,len(K)-1); return np.where(K[i]==q,val[i],-1)
    m=np.c_[mid(F[:,0],F[:,1]),mid(F[:,1],F[:,2]),mid(F[:,2],F[:,0])]; cnt=(m>=0).sum(1); out=[F[cnt==0]]
    q=cnt==3; a,b,c_=F[q].T; x,y,w=m[q].T; out+=[np.c_[a,x,w],np.c_[x,b,y],np.c_[w,y,c_],np.c_[x,y,w]]
    for s in range(3):
        r=lambda A:np.roll(A,-s,1); q=(cnt==1)&(r(m)[:,0]>=0); a,b,c_=r(F[q]).T; x=r(m[q])[:,0]; out+=[np.c_[a,x,c_],np.c_[x,b,c_]]
        q=(cnt==2)&(r(m)[:,2]<0); a,b,c_=r(F[q]).T; x,y=r(m[q])[:,0],r(m[q])[:,1]; out+=[np.c_[x,b,y],np.c_[a,x,y],np.c_[a,y,c_]]
    F=np.vstack(out)
old=cKDTree(v); d=old.query(V,workers=-1)[0]; new=np.zeros(len(V),bool)
for n,c in L: new|=(cKDTree(c).query(V[:,:2])[0]<.06)&(V[:,2]>Z0-.05)&(V[:,2]<TOP)
S=cKDTree(V[new]); dd=S.query(V,workers=-1)[0]; w=np.clip((2.6-dd)/1.4,0,1); w[V[:,2]<Z0+.25]=0; I=np.flatnonzero(w>0); print('cut vertices',new.sum(),'moved',len(I))
E=np.unique(np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1),axis=0); E=E[(w[E]>0).any(1)]; J=np.unique(E); mp=-np.ones(len(V),int); mp[J]=np.arange(len(J)); e=mp[E]; A=sp.coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(len(J),)*2).tocsr(); D=sp.diags(np.asarray(A.sum(1)).ravel()); Lp=sp.eye(len(J))-sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
lam=float(sys.argv[3]) if len(sys.argv)>3 else 14.; X=V[J].copy()
for k in range(2): X=np.column_stack([spsolve((sp.eye(len(J))+lam*sp.diags(w[J])@Lp).tocsc(),X[:,i]) for i in range(3)])
V[J]=X
t=cKDTree(v[f].mean(1) if per_face else v); q=(V[F].mean(1) if per_face else V); i=t.query(q,workers=-1)[1]; rg=rgb[i]; np.savez(sys.argv[2],v=V,f=F,rgb=rg)
e=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); u,cn=np.unique(e[:,0].astype(np.int64)*len(V)+e[:,1],return_counts=True); print('faces',len(F),'open or non-manifold edges',int((cn!=2).sum()))
