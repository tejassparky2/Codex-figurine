"""corner.py : inner corner of her right eye: edge_finish pulled the lash 0.2 mm into the white; paint there taken back from the clean eye cut (a6).  e4 -> e5"""
import sys; sys.path[:0]=['scripts']
import numpy as np, npz_store
from scipy.spatial import cKDTree
W='projects/couple_remote_bag/color_r1/work/'; z=dict(np.load(W+'e4.npz')); a=np.load(W+'a6.npz'); K=np.load('projects/couple_remote_bag/color_r1/s5/points.npz'); p=K['eWL_p'][262,485]
c=z['v'][z['f']].mean(1); ca=a['v'][a['f']].mean(1); i=np.flatnonzero(np.linalg.norm(c-p,axis=1)<.55); j=np.flatnonzero(np.linalg.norm(ca-p,axis=1)<1.); new=a['l'][j][cKDTree(ca[j]).query(c[i])[1]]; print(len(i),'faces near, changed',(new!=z['l'][i]).sum()); z['l'][i]=new; np.savez(W+'e5.npz',**z)
