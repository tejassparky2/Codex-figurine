"""bodies_plate.py TILT OUTDIR [APART] : both bodies (heads and necks off) on one plate, soles on z 0, APART mm further from each other than in the pose -> OUTDIR/n.npz (labels as JOB.yaml: skin black white blue red); prints the height of every colour at that tilt"""
import sys, os, json, numpy as np
T=float(sys.argv[1]); O=sys.argv[2]; G=float(sys.argv[3]) if len(sys.argv)>3 else 8.; os.makedirs(O,exist_ok=True); D='projects/couple_remote_bag/heads/w/'; a=np.radians(T); R=np.array([[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]]); V,F,L,n=[],[],[],0; S={}
for k in 'wm':
    z=np.load(D+(k+'_body_u2.npz' if k=='w' else k+'_body.npz')); v=z['v'].astype(float); lo=v[:,2].min(); s=np.array([-G if k=='w' else 0.,0.,-lo]); v=v+s; w=(v@R.T)[:,2].min(); t=np.array([0,0,-w])@R; v=v+t; S[k]=(s+t).tolist(); V.append(v); F.append(z['f'].astype(np.int64)+n); L.append(z['l'].astype(int)); n+=len(v); print(k,'size',np.ptp(v,axis=0).round(1),'soles on the plate' if T==0 else '')
V=np.vstack(V); c=[(V[:,0].min()+V[:,0].max())/2,0,0]; V=V-c; F=np.vstack(F); L=np.concatenate(L); json.dump(dict(shift={k:(np.array(q)-c).tolist() for k,q in S.items()}),open(O+'/boxes.json','w')); np.savez(O+'/n.npz',v=V,f=F,l=L); W=V@R.T; Z=W[F][:,:,2]
nm='skin black white blue red'.split(); print('plate',np.ptp(W,axis=0).round(1))
for i in range(5): m=L==i; print(f'  {nm[i]:6s} {Z[m].min():6.1f} .. {Z[m].max():6.1f}')
A=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2
for i,b in ((3,1),(1,3)):
    m=L==i; z=np.sort(np.unique(np.round(Z[m].mean(1)))); print('  ',nm[i],'mm2 per 10 mm of height:',' '.join(f'{int(h)}:{A[m&(Z.mean(1)>=h)&(Z.mean(1)<h+10)].sum():.0f}' for h in np.arange(0,W[:,2].max(),10) if A[m&(Z.mean(1)>=h)&(Z.mean(1)<h+10)].sum()>.01))
