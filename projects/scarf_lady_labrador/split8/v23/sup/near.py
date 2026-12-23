"""near.py MODEL.npz plate_1.gcode TILT OUT.npz : EVERY support line (branches too, not only the interface) in the model's own frame + distance to the figure (outer walls add about .2 mm)"""
import sys, numpy as np; from scipy.spatial import cKDTree; sys.path[:0]=['scripts']; import fast3mf
z=np.load(sys.argv[1]); V,F=z['v'].astype(float),z['f']; a=np.radians(float(sys.argv[3])); R=np.array([[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]]); T=V@R.T; zmin=T[:,2].min(); g=fast3mf.gcode(sys.argv[2]); out=[]
O=fast3mf.segments(g,lambda k:"outer wall" in k.lower() or "overhang" in k.lower())[1]; off=np.median([O[:,:2].min(0)-T[:,:2].min(0),O[:,:2].max(0)-T[:,:2].max(0)],axis=0)
for f,test in ((0,lambda k:k.strip().lower()=="support"),(1,lambda k:k.lower().startswith("support interface"))):
    A,B,h=fast3mf.segments(g,test); n=np.maximum(1,(np.hypot(*(B-A).T)/.25).astype(int)); i=np.repeat(np.arange(len(n)),n+1); k=(np.arange(len(i))-np.repeat(np.cumsum(n+1)-n-1,n+1))/n[i]; out.append(np.c_[A[i]+k[:,None]*(B-A)[i],h[i],np.full(len(i),f)])
S=np.vstack(out); q=(S[:,:3]-[off[0],off[1],-zmin])@R; d,i=cKDTree(V[F].mean(1)).query(q,distance_upper_bound=1.5,workers=-1); np.savez(sys.argv[4],q=q,iface=S[:,3]>0,d=d,i=np.where(i<len(F),i,-1),h=S[:,2]); print('points',len(q))
