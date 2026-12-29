"""flat_foot.py : the ends of her hair (1.0 mm) and the lowest beard / hair of his head (0.5 mm) cut flat, so both heads stand on the plate by themselves; seen only from below.  w_head_pp.npz / m_head.npz -> *_head_u1.npz"""
import sys; sys.path[:0]=['scripts','scripts/auto']
import numpy as np, manifold3d as mf; from paint_bool import Paint, biggest
D='projects/couple_remote_bag/heads/w/'
for k,s,d in (('w','w_head_pp.npz',1.),('m','m_head.npz',.5)):
    z=np.load(D+s); P=Paint(); m=P.add(z['v'],z['f'],z['l']); b=m.bounding_box(); q=biggest(m-P.solid(mf.Manifold.cube((200,200,50)).translate((-100,-100,b[2]+d-50)),1)); v,f,l,new=P.out(q); a=v[f]; lo=v[:,2].min(); foot=(a[:,:,2]<lo+.01).all(1); A=np.linalg.norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=1)/2
    e=np.sort(np.r_[f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]],1); c=np.unique(e,axis=0,return_counts=True)[1]; np.savez(D+k+'_head_u1.npz',v=v,f=f,l=l,new=new); print(k,'stands on',round(A[foot].sum(),1),'mm2, open edges',(c!=2).sum(),'labels',np.unique(l),'height',round(np.ptp(v[:,2]),1))
