"""size_options.py NAME BASE_MM HAIR_MM : owner 2026-12-30 "how can we make it 18cm can we increase figurine size?" -> the MAN bigger, the car the same.
The man grows about his seat, is set down on the bonnet again (4 mm in) and tried until his hair is HAIR_MM above the road -> car/w/opt_NAME.npz (picture) + the scale."""
import sys,json,numpy as np; sys.path.insert(0,'scripts'); import npz_store
J='projects/man_on_white_suv/'; name,B,hair=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]); z=np.load(J+'color_r1/work/f2.npz'); v0,f,l=z['v'].astype(float),z['f'],z['l']; Q=json.load(open(J+'seat.json')); c=np.load(J+'car/w/car.npz')
h=.7; T=c['v'][c['f']]; T=T[(T[:,:,1].min(1)<50)&(T[:,:,2].max(1)>45)]; b=np.random.default_rng(0).dirichlet((1,1,1),(len(T),14)); s_=np.einsum('nkc,ncd->nkd',b,T).reshape(-1,3); N=(70,50); O=(-24.5,0)
def grid(p,op,init): i=((p[:,0]-O[0])/h).astype(int); j=((p[:,1]-O[1])/h).astype(int); ok=(i>=0)&(i<N[0])&(j>=3)&(j<N[1]); G=np.full(N,init); op.at(G,(i[ok],j[ok]),p[ok,2]); return G
top=grid(s_,np.maximum,-np.inf); piv=np.array([0,12.,40.])                      # his seat stays where it is
def place(s):
    u=(v0-piv)*s+piv+[0,Q['ty'],0]; q=u[(v0[:,1]>1)&(v0[:,2]>25)&(v0[:,2]<50)]; D=top-grid(q,np.minimum,np.inf); D=D[np.isfinite(D)]; tz=D.max()-4; u[:,2]+=tz; return u,(D>tz).sum()*h*h
lo,hi=.9,1.6
for _ in range(14): s=(lo+hi)/2; u,a=place(s); lo,hi=(s,hi) if u[:,2].max()<hair else (lo,s)
print(name,'man x %.3f'%s,'| man %.1f mm high'%np.ptp(u[:,2]),'| hair %.1f above the road'%u[:,2].max(),'| soles %.1f above the road, %.1f mm in front of the car'%(u[:,2].min(),c['v'][:,1].min()-u[:,1].min()),'| glue %.0f mm2'%a,'| wide %.1f'%np.ptp(u[:,0]))
r=np.load(J+'car/w/r.npz'); L=np.array([5,1,0,6,7])[l]; V=np.concatenate([r['v'],u]); F=np.concatenate([r['f'],f+len(r['v'])]); LL=np.concatenate([r['l'],L])
if B>0: b=np.load(J+f'base/pill{"" if B>20 else int(B)}/assembled.npz'); V=V+b['fig_off']; n=len(V); V=np.concatenate([V,b['bv']]); F=np.concatenate([F,b['bf']+n]); LL=np.concatenate([LL,np.where(b['bl']==0,1,0)])
np.savez(J+f'color_r1/work/f_{name}.npz',v=u-[0,Q['ty'],u[:,2].min()],f=f,l=l); json.dump(dict(ty=Q['ty'],tz=float(u[:,2].min()),scale=s),open(J+f'seat_{name}.json','w'))      # the man alone, soles on z = 0, for seat.py
np.savez(J+f'car/w/opt_{name}.npz',v=V,f=F,l=LL); print('   all together %.1f high, %.1f long, %.1f wide'%tuple(np.ptp(V,0)[[2,1,0]]))
