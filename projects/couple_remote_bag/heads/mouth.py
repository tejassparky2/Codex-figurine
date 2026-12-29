"""mouth.py : how high the hole in the head is open, round the neck (z of the rim of the pocket per direction) -> how high the neck rim must reach so that the spring stays hidden"""
import sys; sys.path[:0]=['projects/couple_remote_bag/heads']
import numpy as np, trimesh, seat
D='projects/couple_remote_bag/heads/w/'
for k,(x,y,zt,sink) in seat.SEATS.items():
    z=np.load(D+k+'_head.npz'); m=trimesh.Trimesh(z['v'],z['f'],process=False); r=[]
    A=np.radians(np.arange(0,360,15)); 
    for a in A:
        d=np.array([np.cos(a),np.sin(a),0]); H=np.arange(zt-3,zt+16,.25); o=np.c_[np.full(len(H),x),np.full(len(H),y),H]; hit=m.ray.intersects_any(o,np.tile(d,(len(H),1))); r.append(H[np.argmax(hit)] if hit.any() else 99)
    print(k,'neck rim now',zt+sink,'| open up to z per direction (0 = image right, 90 = back):',' '.join(f'{int(round(np.degrees(a)))}:{v:.1f}' for a,v in zip(A,r)))
    B=np.c_[np.ones(len(A)),np.cos(A),np.sin(A)]; from_=np.array(r)
    from scipy.optimize import linprog
    s=linprog(B.sum(0),A_ub=-B,b_ub=-from_,bounds=[(None,None)]*3); print('   lowest flat tilted rim that covers it: middle %.1f, right %+.1f, back %+.1f'%tuple(s.x),'-> from %.1f to %.1f'%((B@s.x).min(),(B@s.x).max()))
