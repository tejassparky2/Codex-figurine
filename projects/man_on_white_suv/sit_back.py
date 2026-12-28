"""sit_back.py [BACK=7] [DEG=14] [SINK=3] : owner 2026-12-29 "And he seems sitting in very edge" -> he moves BACK mm further onto the bonnet; the shins swing DEG forward at the knee so that they pass in front of the grille, the soles stay level (ankle turned back).
color_r1/work/f1.npz -> f2.npz (same triangles, same colours) + seat.json {ty, tz} for on_car.py and seat.py."""
import sys,json,numpy as np; sys.path.insert(0,'scripts'); import npz_store
J='projects/man_on_white_suv/'; A=[float(x) for x in sys.argv[1:]]+[None]*3; back=7. if A[0] is None else A[0]; deg=14. if A[1] is None else A[1]; sink=3. if A[2] is None else A[2]
z=np.load(J+'color_r1/work/f1.npz'); v=z['v'].astype(np.float64).copy(); S=lambda t:(lambda t:t*t*(3-2*t))(np.clip(t,0,1)); th=np.radians(deg)
def turn(v,w,yc,zc,a):                               # rotate about the x axis through (yc, zc) by w * a; + a = the lower end swings to the front (-y)
    b=w*a; y,q=v[:,1]-yc,v[:,2]-zc; o=v.copy(); o[:,1]=yc+y*np.cos(b)+q*np.sin(b); o[:,2]=zc-y*np.sin(b)+q*np.cos(b); return o
w1=S((45-v[:,2])/19)*S((5.5-v[:,1])/5.5); w2=S((13-v[:,2])/8)
u=turn(v,w1,-3.,38.,th); m=v[:,2]<13; a=v[(v[:,2]>9)&(v[:,2]<11)]; an=np.array([[0,a[:,1].mean(),10.]]); an2=turn(an,np.ones(1),-3.,38.,th)[0]; u=turn(u,w2*(v[:,1]<5),an2[1],an2[2],-th)
u[:,2]-=u[v[:,2]<1][:,2].min() if False else 0
low=u[:,2].min(); print('soles now at z %.2f'%low,'spread of the sole %.2f mm'%np.ptp(u[(v[:,2]<.15)][:,2]),'feet moved %.1f mm to the front'%(v[v[:,2]<1][:,1].mean()-u[v[:,2]<1][:,1].mean()))
f=z['f']; n0=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); n1=np.cross(u[f[:,1]]-u[f[:,0]],u[f[:,2]]-u[f[:,0]]); c=(n0*n1).sum(1)/(np.linalg.norm(n0,axis=1)*np.linalg.norm(n1,axis=1)+1e-12); print('triangles turned more than 60 deg:',int((c<.5).sum()))
d={k:z[k] for k in z}; d['v']=u; np.savez(J+'color_r1/work/f2.npz',**d)
# seat height: the bonnet under him (car/w/car.npz, top surface) against his underside
car=np.load(J+'car/w/car.npz')['v']; ty=-1.5+back; h=.7
def grid(p,op,init):
    i=((p[:,0]+24)/h).astype(int); j=((p[:,1]-3)/h).astype(int); ok=(i>=0)&(i<int(48/h))&(j>=0)&(j<int(30/h)); G=np.full((int(48/h),int(30/h)),init); op.at(G,(i[ok],j[ok]),p[ok,2]); return G
q=u[(u[:,1]>1)&(u[:,2]>25)&(u[:,2]<50)]+[0,ty,0]; from_=grid(q,np.minimum,np.inf); t=np.load(J+'car/w/car.npz'); T=t['v'][t['f']]; T=T[(T[:,:,1].min(1)<40)&(T[:,:,2].max(1)>45)]; r=np.random.default_rng(0); b=r.dirichlet((1,1,1),(len(T),14)); s=np.einsum('nkc,ncd->nkd',b,T).reshape(-1,3); top=grid(s,np.maximum,-np.inf); D=top-from_; D=D[np.isfinite(D)]
tz=float(D.max()-sink); print('rests at %.1f, sits %.1f mm into the bonnet -> tz %.2f, top of the hair %.1f'%(D.max(),sink,tz,tz+u[:,2].max()),'| cells touching %.0f mm2'%((D>tz).sum()*h*h)); json.dump(dict(ty=ty,tz=round(tz,2)),open(J+'seat.json','w'))
