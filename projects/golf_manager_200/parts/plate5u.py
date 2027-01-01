"""plate5u.py : small plate for the U1 with everything that is only Simply Silver, Black and Pure White: 4 strong golf sticks (lying), golf club, bag foot, 3 loose balls (golf, order 62) + car badges and easy wobble holders (order 60).  No spool change after the father print.  -> parts/a/p5_*.npz"""
import itertools,numpy as np; from scipy.spatial import cKDTree
A='projects/golf_manager_200/parts/a/'; C='projects/golf_manager_200/parts/c/'; B={}
def put(src,dst,xy,lab=None,ref=None):
    z=np.load(src); v=z['v'].astype(float); f=z['f'] if lab is None else z['f'][z['l']==lab]; r=v if ref is None else ref; c=(r.min(0)+r.max(0))/2; c[2]=r[:,2].min(); u=np.unique(f); g=np.full(len(v),-1); g[u]=np.arange(len(u)); w=v[u]-c+[xy[0],xy[1]-67.5,0]; np.savez(A+dst,v=w,f=g[f],l=np.zeros(len(f),int)); B.setdefault(dst.split('_')[1],[]).append(w)
for k,xy in(('f1',(-38,26)),('f2',(-9,26)),('f3',(22,26)),('f45',(54,26))): r=np.load(C+k+'.npz')['v'].astype(float); put(C+k+'.npz','p5_%s_silver.npz'%k,xy,7,r); put(C+k+'.npz','p5_%s_black.npz'%k,xy,1,r)
r=np.vstack([np.load(A+n)['v'] for n in('r_club_silver.npz','r_club_black.npz')]); put(A+'r_club_silver.npz','p5_club_silver.npz',(0,-8),None,r); put(A+'r_club_black.npz','p5_club_black.npz',(0,-8),None,r); put(A+'r_foot.npz','p5_foot.npz',(-30,-42))
for i in range(3): put(A+'r_ball%d.npz'%i,'p5_ball%d.npz'%i,(2+18*i,-42))
S='projects/man_on_white_suv/car/w/'; r=np.vstack([np.load(S+n)['v'] for n in('badge2_black.npz','badge2_silver.npz')]).astype(float); print('badges',np.ptp(r,0).round(1)); h=np.load('projects/couple_remote_bag/wob2/w/p_hook3.npz')['v'].astype(float); print('holders',np.ptp(h,0).round(1)); BX=(0,58)
put(S+'badge2_black.npz','p5_badge_black.npz',BX,None,r); put(S+'badge2_silver.npz','p5_badge_silver.npz',BX,None,r); put('projects/couple_remote_bag/wob2/w/p_hook3.npz','p5_hook.npz',(0,92))
Q={k:np.vstack(v) for k,v in B.items()}; print({k:(v.min(0)[:2].round(0).tolist(),v.max(0)[:2].round(0).tolist()) for k,v in Q.items()}); print('least room',sorted((round(float(cKDTree(Q[a][:,:2]).query(Q[b][:,:2])[0].min()),1),a,b) for a,b in itertools.combinations(Q,2))[:3])
