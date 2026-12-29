"""heads_plate.py TILT OUTDIR : both heads side by side on one plate, each on the plate at that tilt (upright frame kept, tilt_project turns them) -> OUTDIR/n.npz (labels 0 skin 1 black 2 white 3 red), boxes.json"""
import sys, json, os, numpy as np
T=float(sys.argv[1]); O=sys.argv[2]; os.makedirs(O,exist_ok=True); D='projects/couple_remote_bag/heads/w/'; a=np.radians(T); R=np.array([[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]]); V,F,L,N,n,x=[],[],[],[],0,0.; B={}
for k in 'wm':
    z=np.load(D+k+'_head_u1.npz'); v=z['v'].astype(float); w=v@R.T; s=np.array([x-w[:,0].min(),-(w[:,1].min()+w[:,1].max())/2,-w[:,2].min()]); x+=np.ptp(w[:,0])+14; m=s@R; v=v+m; l=z['l'].astype(int).copy(); assert not (l==3).any(); l[l==4]=3; B[k]=[float(q) for q in m]; V.append(v); F.append(z['f'].astype(np.int64)+n); L.append(l); N.append(z['new']); n+=len(v)
V=np.vstack(V); V[:,0]-=(V[:,0].min()+V[:,0].max())/2; F=np.vstack(F); L=np.concatenate(L); W=V@R.T; json.dump(dict(shift=B,x=float(-(x-14)/2)),open(O+'/boxes.json','w')); np.savez(O+'/n.npz',v=V,f=F,l=L,new=np.concatenate(N)); print('plate',np.ptp(W,axis=0).round(1),'lowest',W[:,2].min().round(3),'colours',np.unique(L))
