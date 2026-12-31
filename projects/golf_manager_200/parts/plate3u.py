"""plate3u.py : the small gold parts for the U1 (by layer, all inside the gold line's frame, off the front right corner): red flag | long line + flag plate (no brim) | cup, small plate, badge (brim 4 mm)"""
import numpy as np; A='projects/golf_manager_200/parts/a/'
def mv(n,xy):
    for q in (n if isinstance(n,(list,tuple)) else [n]):
        z=np.load(A+q+'.npz'); np.savez(A+'u'+q[1:]+'.npz',v=z['v']+np.array([xy[0]-c[0],xy[1]-c[1],0]),f=z['f'],l=z['l'])
def mid(ns): v=np.vstack([np.load(A+q+'.npz')['v'] for q in ns]); return (v.min(0)+v.max(0))/2
for ns,xy in((['q_line'],(0,-9)),(['q_brace'],(-60,-9)),(['q_flag'],(4,-9)),(['q_plaque'],(32,-9)),(['q_cup'],(64,-9)),(['q_badge_blue','q_badge_gold'],(96,-9))): c=mid(ns); mv(ns,xy)
import itertools; B={n:np.load(A+'u_'+n+'.npz')['v'] for n in('line','brace','flag','plaque','cup','badge_gold')}; print({n:(v.min(0)[:2].round(0).tolist(),v.max(0)[:2].round(0).tolist()) for n,v in B.items()})
from scipy.spatial import cKDTree
print('least room between two parts',min((round(float(cKDTree(B[a][:,:2]).query(B[b][:,:2])[0].min()),1),a,b) for a,b in itertools.combinations(B,2)))
