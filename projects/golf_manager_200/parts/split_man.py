"""split_man.py : golf man for the U1 with 3 stops: silver goes off the body (club, buckle, watch = own small parts printed lying down), flat pocket for the round shirt badge, soles cut flat (1.0 mm).
c3.npz -> parts/w/man.npz (0 skin 1 black 2 white 3 navy 4 beige 5 gold 6 brown), club_raw.npz, frames.json (place + direction of every pocket)"""
import sys,json; sys.path[:0]=['scripts','scripts/auto']; import numpy as np,manifold3d as mf; from paint_bool import Paint,biggest; from scipy.spatial import cKDTree
J='projects/golf_manager_200/'; O=J+'parts/w/'; M=mf.Manifold; mf.set_circular_segments(128); z=np.load(J+'color_r1/work/c3.npz'); v,F,l=z['v'].astype(float),z['f'].astype(np.int64),z['l'].astype(int).copy(); c=v[F].mean(1)
l[(l==6)&(c[:,2]>110)]=3; l[(l==1)&(c[:,2]>156)&(c[:,2]<158)&(c[:,1]>6)&(c[:,1]<10)&(abs(c[:,0]+4.8)<2)]=0
N=np.cross(v[F[:,1]]-v[F[:,0]],v[F[:,2]]-v[F[:,0]]); A=np.linalg.norm(N,axis=1)/2; N/=np.maximum(2*A,1e-12)[:,None]
def frame(n):
    n=n/np.linalg.norm(n); u=np.cross(n,[0,0,1.]); u=-u/np.linalg.norm(u); w=np.cross(n,u); return np.array([u,w,n])      # u to the right in the picture, w up, n out
def place(m,R,o): return m.transform(np.c_[R.T,np.asarray(o)[:,None]])
mean=lambda k:(N[k]*A[k][:,None]).sum(0)/A[k].sum()
l0=l.copy(); l[(l==1)&(c[:,0]>20)&(c[:,2]>60)&(c[:,2]<92)]=0      # what is left of the grip on the fingers = skin
P=Paint(); man=P.add(v,F,l); cut=[]; FR={}
# club: free below the hand (box), grip inside the hand (cone-topped cylinder along the fitted axis)
a0,a1=np.array([25.81,-10.98,58.]),np.array([24.99,-11.18,84.]); ax=(a1-a0)/(a1-a0)[2]; box=M.cube((24,24,75)).translate((20.9,-26,-1.)); R=frame(ax); st=a0+ax*(73.5-58)
hole=place(M.cylinder(11.4,3.33,3.33)+M.cylinder(2.6,3.33,.6).translate((0,0,11.39)),R,st); hole=hole.trim_by_plane((0,-1,0),8.95); cut.append(P.solid(box+hole,0));      # flat at the back like the grip (y -9.1) + 0.15 mm: flat on flat, goes in one way only
FR['club']=dict(start=st.tolist(),axis=(ax/np.linalg.norm(ax)).tolist(),r=3.13)
# badge pocket on the chest
q=np.array([10.8,136.2]); k=(abs(c[:,0]-q[0])<8)&(abs(c[:,2]-q[1])<8)&(N[:,1]<-.2)&(c[:,1]<0); near=k&(np.hypot(c[:,0]-q[0],c[:,2]-q[1])<4.9); n=mean(near); Rb=frame(n); o=(c[near]*A[near][:,None]).sum(0)/A[near].sum(); d=(c[near]-o)@Rb[2]; fl=d.min()-.15; print('badge: chest there is %.2f to %.2f mm round its middle plane, direction'%(d.min(),d.max()),n.round(2),'pocket floor',fl.round(2)); cut.append(P.solid(place(M.cylinder(8,4.75,4.75).translate((0,0,fl)),Rb,o),3)); FR['badge']=dict(o=(o+Rb[2]*fl).tolist(),R=Rb.tolist(),d=9.1,high=float(d.max()-fl))
# buckle: flat place on the belt
sil=(l==7)&(c[:,2]>94)&(abs(c[:,0])<5); br=(l==6)&(np.hypot(c[:,0]-.0,c[:,2]-99)<5)&(N[:,1]<-.8); w=A[sil]; o=(c[sil]*w[:,None]).sum(0)/w.sum(); n=np.linalg.svd((c[sil]-o)*np.sqrt(w)[:,None],full_matrices=False)[2][2]; n=n if n[1]<0 else -n; Rk=frame(n); s=(c[sil]-o)@Rk.T; lo,hi=np.percentile(s,.5,axis=0),np.percentile(s,99.5,axis=0); print('buckle on the belt plane: across',lo[0].round(2),hi[0].round(2),'up',lo[1].round(2),hi[1].round(2),'out',lo[2].round(2),hi[2].round(2),'belt itself',((c[br]-o)@Rk[2]).min().round(2),((c[br]-o)@Rk[2]).max().round(2))
rr2=lambda w,h:mf.CrossSection.batch_hull([mf.CrossSection.circle(.6,32).translate((x*(w/2-.6),y*(h/2-.6))) for x in(-1,1) for y in(-1,1)])
def rr(w,h,r,t): return M.extrude(mf.CrossSection.batch_hull([mf.CrossSection.circle(r,48).translate((x*(w/2-r),y*(h/2-r))) for x in(-1,1) for y in(-1,1)]),t)
oc=o+Rk[0]*(lo[0]+hi[0])/2+Rk[1]*(lo[1]+hi[1])/2; W,H=hi[0]-lo[0],hi[1]-lo[1]; fk=lo[2]+.15-.75; cut.append(P.solid(place(rr(W+.25,H+.25,1.3,5).translate((0,0,fk)),Rk,oc),6)); FR['buckle']=dict(o=(oc+Rk[2]*fk).tolist(),R=Rk.tolist(),w=float(W),h=float(H),out=float(hi[2]-fk))
# the watch stays on the man in silver (z 92.0 - 97.7, all of it under the shirt at 100.8): 6 mm is too small for a glued part (owner 31 Dec: perfect fit, same look, no exceptions)
floor=P.solid(M.cube((200,200,50)).translate((-100,-100,-49.)),1); g=man
for q in cut: g=g-q
g=biggest(g-floor)
# hollow under each shoe filled level with the sole (owner: soles always flat to glue): outline of heel + front closed, 1.6 mm thick
gm=P.out(g); gs=mf.Manifold(mf.Mesh(gm[0].astype(np.float32),gm[1].astype(np.uint32))); CS=mf.CrossSection; bl=[CS([p]) for p in (gs.slice(1.03)+gs.slice(1.4)).to_polygons() if CS([p]).area()>25]; bx=[((b.bounds()[0]+b.bounds()[2])/2,b) for b in bl]; mid=np.median([x for x,_ in bx]); print('sole pieces',[(round(x,1),round(b.area())) for x,b in bx])
for side in(-1,1):
    k=[b for x,b in bx if (x-mid)*side>0]; 
    if not k: continue
    o=sum(k[1:],k[0]); u=o.offset(2.3,mf.JoinType.Round).offset(-2.4,mf.JoinType.Round)      # same outline as the pocket in the base (closed by 2.4), 0.4 mm smaller; other=sum([b for x,b in bx if (x-mid)*side<=0],CS()).offset(.5,mf.JoinType.Round); g=g+P.solid(M.extrude(u-other,1.6).translate((0,0,1.)),1)
g=biggest(g); V,f,L,new=P.out(g); V[:,2]-=1.
club=biggest((man^P.solid(M.cube((23.9,24,74.9)).translate((20.95,-26,-1.)),7))); cv,cf,cl,_=P.out(club); np.savez(O+'club_raw.npz',v=cv,f=cf,l=cl)
e=np.sort(np.r_[f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]],1); cnt=np.unique(e,axis=0,return_counts=True)[1]; T=V[f]; a=np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1)/2; bot=(T[:,:,2]<.01).all(1)
print('open edges',(cnt!=2).sum(),'faces',len(f),'stands on %.0f mm2'%a[bot].sum(),'silver left %.2f mm2'%a[L==7].sum()); cw=T.mean(1); L[(L==7)&~((cw[:,0]>25)&(cw[:,2]>90))]=6; print('watch silver %.1f mm2'%a[L==7].sum())
for i,n in enumerate('skin black white navy beige gold brown'.split()): print('  ',n,round(T[L==i][:,:,2].min(),2),round(T[L==i][:,:,2].max(),2),round(a[L==i].sum()),'mm2')
FR['cut']=1.; json.dump(FR,open(O+'frames.json','w'),indent=1); np.savez(O+'man.npz',v=V,f=f,l=L.astype(np.int16),new=new)
