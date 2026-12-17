"""every colour patch below MX mm2 that is NOT glue face: label, area, centre, mean normal, neighbour colours"""
import sys; sys.path.insert(0,"leak"); from tr import *
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc
N="skin black white brown orange red blue beige denim grey pink green".split(); MX=float(sys.argv[2])
M=Mesh(sys.argv[1]); a,b=adj(M.V,M.F); L=M.L; k=(L[a]==L[b])&((M.cap[a]>0)==(M.cap[b]>0)); n,c=cc(coo_matrix((np.ones(k.sum()),(a[k],b[k])),shape=(len(M.F),)*2),directed=False); A=M.A; ar=np.bincount(c,A); cp=np.bincount(c,M.cap>0)>0
B=np.zeros((n,13)); e=np.linalg.norm(M.V[M.F[a]].mean(1)*0+1,axis=1)
q=c[a]!=c[b]; lb=np.where(M.cap>0,12,L); np.add.at(B,(c[a[q]],lb[b[q]]),1); np.add.at(B,(c[b[q]],lb[a[q]]),1)
C=M.C; nn=M.nrm()
for i in sorted(np.flatnonzero((ar<MX)&~cp&(ar>.12)),key=lambda i:-ar[i]):
    w=np.flatnonzero(c==i); x=np.average(C[w],0,A[w]); m=np.average(nn[w],0,A[w]); B[i]/=B[i].sum(); print(f"{N[L[w[0]]]:7s} {ar[i]:6.2f} at {x[0]:6.1f} {x[1]:6.1f} {x[2]:6.1f} n {m[0]:5.2f} {m[1]:5.2f} {m[2]:5.2f}", " ".join(f"{(N+['CAP'])[j]}:{B[i,j]:.2f}" for j in np.argsort(-B[i])[:3] if B[i,j]>.02))
