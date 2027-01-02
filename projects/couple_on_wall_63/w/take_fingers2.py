"""take_fingers2.py IN.npz OUT.npz [round_mm] : takes the two extra rear fingers off each hand on the wall and gives the hand a round side (Tripo had added the side fingers of the back picture to the four of the front: 6 fingers + thumb; order 63, 2 Jan 2027).
Only a small zone beside the new side is rebuilt (distance field, 0.1 mm, smooth maximum of hand and cut line); everything else keeps its triangles.  Curves read off slices 0.8 mm above the wall: from the slit between finger 2 and 3, counted from behind, to the heel of the hand."""
import sys,numpy as np,manifold3d as mf; from scipy.spatial import cKDTree; from scipy.interpolate import splprep,splev; from scipy import ndimage as ni; from skimage.measure import marching_cubes
Z0,VX,K=57.58,.1,float(sys.argv[3]) if len(sys.argv)>3 else 2.4
C={'hisR':([(-56,5.2),(-53.2,5.9),(-51.35,7.0),(-50.3,8.6),(-48.9,10.3),(-47.1,11.9),(-45,13.0),(-42.8,13.6),(-39,14.6)],[(-39,19),(-58,19)]),
   'herR':([(-3.4,7.9),(-2.2,8.3),(-1.3,9.0),(-.55,10.3),(.75,11.55),(2.4,12.6),(4.3,13.2),(6.4,13.6),(9.5,14.4)],[(9.5,19),(-5,19)]),
   'herL':([(56,7.0),(53.4,7.7),(51.9,8.8),(51.1,10.1),(49.95,11.5),(48.4,12.85),(46.4,13.7),(44.2,14.15),(41,15)],[(41,20),(58,20)])}
z=np.load(sys.argv[1]); v,f,rgb=z['v'].astype(float),z['f'].astype(int),z['rgb']; M=mf.Manifold(mf.Mesh(v.astype(np.float32),f.astype(np.uint32)))
def sm(a,b,k): h=np.maximum(k-np.abs(a-b),0)/k; return np.maximum(a,b)+h**3*k/6
for n,(a,b) in C.items():
    t,_=splprep(np.array(a).T,s=0,k=3); c=np.array(splev(np.linspace(0,1,400),t)).T; p=np.r_[c,np.array(b)]
    if np.sum(p[:,0]*np.roll(p[:,1],-1)-np.roll(p[:,0],-1)*p[:,1])<0: p=p[::-1]
    R=mf.CrossSection([p.astype(np.float32)]); mid=c[(c[:,1]>c[:,1].min()+1)]; lo=np.r_[c[60:340].min(0)-[4.5,4.5],Z0-.6]; hi=np.r_[c[60:340].max(0)+[4.5,4.5],Z0+7]
    G=[np.arange(lo[i],hi[i],VX) for i in range(3)]; sh=tuple(len(g) for g in G); occ=np.zeros(sh,bool)
    import cv2
    for k,h in enumerate(G[2]):
        I=np.zeros((sh[1],sh[0]),np.uint8); q=[np.round((np.asarray(w)-lo[:2])/VX*256).astype(np.int32) for w in M.slice(float(h)).to_polygons()]
        if q: cv2.fillPoly(I,q,1,shift=8)
        occ[:,:,k]=I.T>0
    box=((v>lo-1)&(v<hi+1)).all(1); ff=f[box[f].any(1)]; r=np.random.default_rng(0).dirichlet((1,1,1),(len(ff),6)); S=np.vstack([(v[ff][:,None]*r[...,None]).sum(2).reshape(-1,3),v[ff].mean(1)]); nf=np.cross(v[ff[:,1]]-v[ff[:,0]],v[ff[:,2]]-v[ff[:,0]]); nf/=np.maximum(np.linalg.norm(nf,axis=1,keepdims=True),1e-12); NS=np.vstack([np.repeat(nf,6,0),nf])
    X=np.stack(np.meshgrid(*G,indexing='ij'),-1).reshape(-1,3); near=ni.binary_dilation(occ,iterations=14)&~ni.binary_erosion(occ,iterations=32); d=np.full(len(X),3.3); m=near.ravel(); dd,ii=cKDTree(S).query(X[m],workers=-1); pl=np.abs(((X[m]-S[ii])*NS[ii]).sum(1)); d[m]=np.where(dd<.45,np.minimum(pl,dd),dd); sd=np.where(occ.ravel(),-d,d).reshape(sh)
    xy=np.stack(np.meshgrid(G[0],G[1],indexing='ij'),-1).reshape(-1,2); dc=cKDTree(c).query(xy)[0]; ins=np.array([cv2.pointPolygonTest(p.astype(np.float32).reshape(-1,1,2),(float(x),float(y)),False)>0 for x,y in xy]); g=np.where(ins,dc,-dc).reshape(sh[0],sh[1])[:,:,None]
    # the slits between the fingers that go away are closed first (ball 1.3 mm), else they stay as dents in the new side
    r_=1.3; out_=ni.distance_transform_edt(~occ)*VX; fat=out_<r_; clo=ni.distance_transform_edt(fat)*VX>r_; cs=np.where(clo,-ni.distance_transform_edt(clo)*VX+VX/2,ni.distance_transform_edt(~clo)*VX-VX/2); cs=ni.gaussian_filter(cs,2.); w=np.clip((np.broadcast_to(g,sh)+1.7)/1.2,0,1); w=w*w*(3-2*w); sd=sd*(1-w)+np.minimum(sd,cs)*w
    F=sm(sd,np.broadcast_to(g,sh),K); F=np.where(np.broadcast_to(g,sh)<-K-.3,sd,F); W_=np.clip((np.broadcast_to(g,sh)+K)/1.2,0,1); F=F*(1-W_)+ni.gaussian_filter(F,1.6)*W_
    vv,tt,_,_=marching_cubes(np.pad(F,1,constant_values=3.),0.,spacing=(VX,)*3); vv=vv-VX+lo; mc=mf.Manifold(mf.Mesh(vv.astype(np.float32),tt[:,::-1].astype(np.uint32)))
    if mc.volume()<0: mc=mf.Manifold(mf.Mesh(vv.astype(np.float32),tt.astype(np.uint32)))
    lim=mf.CrossSection.square((hi[0]-lo[0]-1.2,hi[1]-lo[1]-1.2)).translate((lo[0]+.6,lo[1]+.6)); z1=(R.offset(K+.25,mf.JoinType.Round)^lim); z2=(R.offset(K+.29,mf.JoinType.Round)^lim)
    P1=z1.extrude(6.).translate((0,0,Z0)); P2=z2.extrude(6.06).translate((0,0,Z0-.03)); M=(M-P1)+(mc^P2); q=M.decompose(); q.sort(key=lambda s:-s.volume()); print(n,'mc ok',mc.status(),'pieces',len(q),[round(s.volume(),3) for s in q[1:5]]); M=q[0]
g=M.to_mesh(); V=np.asarray(g.vert_properties)[:,:3].astype(float); F=np.asarray(g.tri_verts).astype(int); rg=rgb[cKDTree(v).query(V,workers=-1)[1]]; np.savez(sys.argv[2],v=V,f=F,rgb=rg)
e=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); u,cn=np.unique(e[:,0].astype(np.int64)*len(V)+e[:,1],return_counts=True); print('faces',len(F),'open or non-manifold edges',int((cn!=2).sum()))
