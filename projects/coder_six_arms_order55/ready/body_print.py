"""body_print.py = pieces/body.py with a sign at 80 %, 2.7 mm higher (2026-12-23).  body_print.py IN.npz OUT.npz : the man without the four plain blocks: a slot for every piece (its outline + 0.3 mm, thickness + 0.2 each side) is cut out of the hands, colours kept; the laptop sign is cut into the lid."""
import sys, json, numpy as np, manifold3d as M; sys.path[:0]=['scripts','projects/coder_six_arms_order55/pieces']
import npz_store, face_trace as FT; from scipy import sparse; from scipy.sparse.csgraph import connected_components as cc
J='projects/coder_six_arms_order55/pieces/'; FR=json.load(open(J+'frames.json')); CS=M.CrossSection
PP='projects/coder_six_arms_order55/ready/p/'; SLAB={'console':(-2.0,4.0),'tile':(-2.4,4.8),'tablet':(-1.9,4.4),'bag':(-2.6,5.8)}          # back of the piece on the block's own depth axis, thickness
def pose(k):
    f=FR[k]; u,v,n=[np.array(f[i],float) for i in('u','v','n')]; n=np.cross(u,v)*np.sign(np.cross(u,v)@n); return np.stack([u,v,n],1),np.array(f['centre'],float)+n*SLAB[k][0]     # columns = piece axes; point = R @ p + t
def put(m,k,dz=0.): R,t=pose(k); return m.transform(np.c_[R,t+R[:,2]*dz])
def shell(k,V,F,L,lab,t):
    """what is still visible of the plain block in front of / behind the piece (bag: it was a cushion): the seen area, cut away; thumb and fingers stay"""
    import cv2; f=FR[k]; u,v,n=[np.array(f[i],float) for i in('u','v','n')]; P=V-np.array(f['centre'],float); a,b,d=P@u,P@v,P@n; W,H=f['w'],f['h']; N=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]])@n; ok=(L==lab)&(np.abs(a[F]).max(1)<W/2+1)&(np.abs(b[F]).max(1)<H/2+1)&(np.abs(d[F]).max(1)<8); o=M.Manifold()
    for s,z0 in ((1,t-.3),(-1,-4.)):
        g=np.zeros((int((H+4)*30),int((W+4)*30)),np.uint8); q=np.stack([(a[F[ok&(N*s>0)]]+W/2+2)*30,(b[F[ok&(N*s>0)]]+H/2+2)*30],2).round().astype(np.int32); [cv2.fillConvexPoly(g,t_,1) for t_ in q]; h=np.zeros_like(g); sk=(L==0)&(np.abs(a[F]).max(1)<W/2+2)&(np.abs(b[F]).max(1)<H/2+2)&((d[F]*s).min(1)>.8)&((d[F]*s).max(1)<12); q=np.stack([(a[F[sk]]+W/2+2)*30,(b[F[sk]]+H/2+2)*30],2).round().astype(np.int32); [cv2.fillConvexPoly(h,t_,1) for t_ in q]; g[cv2.erode(h,np.ones((7,7),np.uint8))>0]=0; g=cv2.morphologyEx(g,cv2.MORPH_OPEN,np.ones((5,5),np.uint8)); c,_=cv2.findContours(g,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE); c=[cv2.approxPolyDP(i,1.5,True)[:,0]/30.-[W/2+2,H/2+2] for i in c if cv2.contourArea(i)>60]
        if c: o=o+M.Manifold.extrude(CS(c,M.FillRule.EvenOdd),4.3).translate((0,0,z0))
    return o
if __name__=='__main__':
    z=np.load(sys.argv[1]); V0,F0=z['v'].astype(float),z['f'].astype(np.int64); V,F,L=z['v'].astype(np.float32),z['f'].astype(np.uint32),z['l'].astype(int); L0=L
    # sign </> on the lid
    f=FR['lid']; u,v,n=[np.array(f[i],float) for i in('u','v','n')]; c=np.array(f['centre'],float); P=V.astype(float)-c; a,b,d=P@u,P@v,P@n; front=(np.abs(a)<f['w']/2)&(np.abs(b)<f['h']/2)&(d>.6)&(d<4)
    seg=[((-4.6,5.0),(-10.0,.2)),((-10.0,.2),(-4.6,-4.6)),((2.0,6.3),(-2.6,-6.3)),((5.2,5.0),(10.6,.2)),((10.6,.2),(5.2,-4.6))]; SC,UP=.78,3.3; seg=[tuple((x*SC+.3*(1-SC)+dx,y*SC+UP) for x,y in q) for q,dx in zip(seg,(-.9,-.9,0,.3,.3))];      # print version: the sign ends above the highest jeans (z 39.4), so four spools are enough at every height
    D=np.full(len(V),9.)
    for p,q in seg: p,q=np.array(p),np.array(q); t=np.clip(((a-p[0])*(q-p)[0]+(b-p[1])*(q-p)[1])/((q-p)@(q-p)),0,1); D=np.minimum(D,np.hypot(a-p[0]-t*(q-p)[0],b-p[1]-t*(q-p)[1]))
    s=np.where(front,D-.95*.86,np.nan); V2,F2,(L,),nc=FT.cut_split(V.astype(float),F.astype(np.int64),s,[L]); full=np.zeros(len(V2)); full[:len(V)]=np.where(front,D-.95*.86,5.); hit=(full[F2].sum(1)<0)&(L==5); L=L.copy(); L[hit]=2; V,F=V2.astype(np.float32),F2.astype(np.uint32); print('sign faces',hit.sum(),'cut',nc)
    ID=int(M.Manifold.reserve_ids(1)); m=M.Manifold(M.Mesh(vert_properties=V,tri_verts=F,run_index=np.array([0,3*len(F)],np.uint32),run_original_id=np.array([ID],np.uint32),face_id=np.arange(len(F),dtype=np.uint32))); print('body status',m.status(),'faces',m.num_tri()); base=len(F)
    for k in SLAB:
        q=np.load(PP+k+'.npz'); W,H=FR[k]['w'],FR[k]['h']; t=SLAB[k][1]; b=M.Manifold(M.Mesh(vert_properties=q['v'],tri_verts=q['f'].astype(np.uint32))) if False else None
        o_=np.load(PP+k+'_out.npz'); o_=CS([o_[i] for i in o_.files],M.FillRule.EvenOdd).offset(.28,M.JoinType.Round,2,48); out=M.CrossSection.batch_boolean([o_,o_.translate((0,.4))],M.OpType.Add) if k!='bag' else CS.square((W+1.2,H+1.2)).translate((-W/2-.6,-H/2-.25)); tool=M.Manifold.extrude(out,t+.4).translate((0,0,-.2))
        if k=='bag': up=CS.square((W+2,H/2+5.6)).translate((-W/2-1.5,-4.6)); tool=tool+M.Manifold.extrude(up,t+3).translate((0,0,-1.6))+shell(k,V0,F0,L0,6,t)
        m=m-put(tool,k)
    KEEP={}      # owner 2026-12-23 "See for minimum split": the tile stays on the man (its height has a free spool); 0.3 mm bigger all round, so the hand and the tile are one solid
    if '--keep-tile' in sys.argv:
        from shapes import slab; k='tile'; t=SLAB[k][1]; q=np.load(PP+k+'.npz'); w=M.Manifold(M.Mesh(vert_properties=q['v'],tri_verts=q['f'][q['l']==2].astype(np.uint32))); o_=np.load(PP+k+'_out.npz'); o_=CS([o_[i] for i in o_.files],M.FillRule.EvenOdd).offset(.3,M.JoinType.Round,2,48)
        ink=w.slice(t-.4); gr=slab(o_,t+.5).translate((0,0,-.25)); wh=(gr^M.Manifold.extrude(ink,3).translate((0,0,t+.25-.8))).as_original(); gr=(gr-M.Manifold.extrude(ink,3).translate((0,0,t+.25-.8))).as_original(); KEEP={gr.original_id():7,wh.original_id():2}; v0=m.volume(); m=m+(put(gr,k)+put(wh,k)); print('tile on the man: pieces',[round(c.volume(),2) for c in m.decompose()][:4],'added',round(m.volume()-v0,1),'mm3')
    g=m.to_mesh(); V=np.asarray(g.vert_properties)[:,:3]; F=np.asarray(g.tri_verts).astype(np.int64); fid=np.asarray(g.face_id).astype(np.int64); src=np.repeat(np.asarray(g.run_original_id),np.diff(np.asarray(g.run_index))//3); own=src==ID      # the slot walls carry their own face numbers: they are skin, never a colour of the man (2026-12-23: 540 mm2 came out blue)
    # which triangles still come from the man: same plane / label by nearest old face
    from scipy.spatial import cKDTree
    C=V[F].mean(1); T=cKDTree(z['v'][z['f']].mean(1)); d,i=T.query(C); L=np.where(own,L[np.minimum(fid,base-1)],0)
    n0=len(F); e=np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1); kk=e[:,0]*len(V)+e[:,1]; o=np.argsort(kk,kind='stable'); mm=kk[o][1:]==kk[o][:-1]; tt=np.tile(np.arange(n0),3)[o]; nc,g=cc(sparse.coo_matrix((np.ones(mm.sum()),(tt[:-1][mm],tt[1:][mm])),shape=(n0,)*2),directed=False); big=np.bincount(g).argmax(); print('bodies',nc,'kept faces',(g==big).sum(),'dropped',(g!=big).sum()); F,L,src=F[g==big],L[g==big],src[g==big]
    C=V[F].mean(1); arm=(C[:,2]>50)&(np.abs(C[:,0])>24)&(~((C[:,2]>95)&(np.abs(C[:,0])<27.5))); bad=arm&np.isin(L,[1,6,7,8]); print('block colour left on the hands',bad.sum(),'faces -> skin'); L[bad]=0
    if KEEP:
        for i_,c_ in KEEP.items(): L[src==i_]=c_
        # a rest of the old block that still stands out of the tile (skin island in the green) takes the tile's colour
        e=np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1); kk=e[:,0]*len(V)+e[:,1]; o=np.argsort(kk,kind='stable'); mm=kk[o][1:]==kk[o][:-1]; tt=np.tile(np.arange(len(F)),3)[o]; a_,b_=tt[:-1][mm],tt[1:][mm]; sm=(L[a_]==0)&(L[b_]==0); nc,h=cc(sparse.coo_matrix((np.ones(sm.sum()),(a_[sm],b_[sm])),shape=(len(F),)*2),directed=False); ar=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2; S=np.bincount(h,ar); near=np.zeros(nc,bool); near[h[a_[(L[a_]==0)&(L[b_]==7)]]]=True; near[h[b_[(L[b_]==0)&(L[a_]==7)]]]=True; isl=(L==0)&near[h]&(S[h]<15); print('rest of the old block -> tile colour',ar[isl].sum().round(2),'mm2'); L[isl]=7
    u_,inv=np.unique(F,return_inverse=True); np.savez(sys.argv[2],v=V[u_].astype(np.float32),f=inv.reshape(-1,3).astype(np.int32),l=L.astype(np.int16)); print(sys.argv[2],len(F))
