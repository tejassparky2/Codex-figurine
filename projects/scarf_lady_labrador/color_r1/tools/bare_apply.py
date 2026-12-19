"""bare_apply.py IN FACES OUT : apply bare_edge.py --faces `to` labels, never on protect faces (designed / sculpt-traced features)."""
import sys,numpy as np
z=np.load(sys.argv[1]); D={k:z[k] for k in z.files}; to=np.load(sys.argv[2])["to"]; L=D["l"].astype(np.int16); pr=D["protect"].astype(bool)
V=D["v"].astype(float); F=D["f"].astype(np.int64); A=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2
m=(to>=0)&~pr&(to!=L); print("repaint",m.sum(),"faces",A[m].sum().round(2),"mm2; skipped protect",((to>=0)&pr&(to!=L)).sum()); L[m]=to[m]; D["l"]=L; np.savez(sys.argv[3],**D)
