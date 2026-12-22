"""r5_protect.py IN OUT : protect = ONLY the designed / sculpt-traced face features (eye white, iris, lash, brows, teeth, pearl) + 0.25 mm ring, and whatever was
protected outside her head (dog eyes).  The hairline, ear lock and every body edge stay FREE so clay_snap / bare_edge / edge_cut / islands re-check them
(HANDOFF lesson: a protected drawn line is never re-checked against the clay)."""
import sys, numpy as np; from c5 import *; from scipy.spatial import cKDTree
D=load(sys.argv[1]); Q=hf(D); L=D["l"]; p0=D["protect"]; head=(np.abs(Q)<30).all(1); fr_=Q[:,1]<9
eL=(np.abs(Q[:,0]+.5)<4.6)&(np.abs(Q[:,2]-3)<2.0); eR=(np.abs(Q[:,0]-9.6)<2.9)&(np.abs(Q[:,2]-5.3)<1.5)
bL=(np.abs(Q[:,0]-.5)<4.9)&(np.abs(Q[:,2]-5.5)<1.0); bR=(np.abs(Q[:,0]-9.2)<2.3)&(np.abs(Q[:,2]-7.3)<1.4)&(np.linalg.norm(Q-[9.47,3.02,7.01],axis=1)<3.3)
mo=(np.abs(Q[:,0]-5.2)<5.5)&(np.abs(Q[:,2]+6.4)<1.6); pe=np.hypot(Q[:,0]+12.31,Q[:,2]+3.58)<1.0
feat=head&fr_&(((eL|eR)&np.isin(L,[BLACK,WHITE]))|((bL|bR)&(L==BLACK))|(mo&(L==WHITE)))|(head&pe&(L==WHITE)&(Q[:,1]<14))
import scipy.sparse as sp, scipy.sparse.csgraph as cg          # brows / lashes with their retouched tails: the whole small black piece a box touches
a_,b_=adj(D["f"]); k_=(L[a_]==BLACK)&(L[b_]==BLACK); n_=len(L); nc_,cp_=cg.connected_components(sp.coo_matrix((np.ones(k_.sum()),(a_[k_],b_[k_])),shape=(n_,n_)),directed=False)
ar_=np.bincount(cp_,area(D["v"],D["f"]),nc_); hit_=np.zeros(nc_,bool); hit_[cp_[feat&(L==BLACK)]]=True; feat|=head&(L==BLACK)&hit_[cp_]&(ar_[cp_]<25)
i=np.flatnonzero(head); d,_=cKDTree(Q[feat]).query(Q[i],distance_upper_bound=.25); p=p0&~head; p[i[np.isfinite(d)]]=True
A=area(D["v"],D["f"]); print("protect %d -> %d faces (%.1f -> %.1f mm2); features %.1f mm2"%(p0.sum(),p.sum(),A[p0].sum(),A[p].sum(),A[feat].sum())); D["protect"]=p; save(sys.argv[2],D)
