import numpy as np, sys; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc; from scipy.spatial import cKDTree
n=np.load(sys.argv[1]); L=np.load(sys.argv[2])['l']; q,d,i,f=n['q'],n['d'],n['i'],n['iface']; m=(q[:,1]<-30)&(q[:,2]>71)&(q[:,0]>22)&(q[:,0]<58); p=q[m]; print('face zone: support points',m.sum(),'| nearer than .7 mm',(m&(d<.7)).sum(),'| interface',(m&f).sum())
if m.sum():
    e=cKDTree(p).query_pairs(.7,output_type='ndarray'); g=cc(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(len(p),)*2),False)[1]
    for k in np.argsort(-np.bincount(g))[:12]: s=g==k; t=p[s]; near=d[m][s]<.7; print(s.sum(),'x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f'%(*t[:,0].take([0]),0,0,0,0,0) if False else (s.sum(),*[(round(float(t[:,j].min()),1),round(float(t[:,j].max()),1)) for j in range(3)]),'near',near.sum(),{int(c):int(w) for c,w in zip(*np.unique(L[i[m][s][near]],return_counts=True))},'at',t[near].mean(0).round(1).tolist() if near.any() else '')
