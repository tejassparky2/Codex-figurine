"""t1_refine.py IN OUT : finer triangles on the dog's face so traced lines come out smooth (parent = row in the print file's mesh)"""
import sys, numpy as np; sys.path[:0]=['.','scripts']; import decal_refine as D
z=dict(np.load(sys.argv[1])); v,f,l,par=z['v'].astype(float),z['f'].astype(np.int64),z['l'],z['parent']
for lv in range(2):
    t=v[f]; c=t.mean(1); e=np.linalg.norm(t-np.roll(t,1,1),axis=2).max(1)
    B=lambda x0,x1,z0,z1,y:(c[:,0]>x0)&(c[:,0]<x1)&(c[:,1]<y)&(c[:,2]>z0)&(c[:,2]<z1); s=(B(29,48,73,83.6,-32)|B(31.5,42.5,83.6,89.5,-44)|B(33,39.5,96.3,101.3,-30)|B(47.3,55,92,98,-28))&(e>.22)
    if lv==0: print('edge now',np.percentile(e[s],[10,50,90]).round(3))
    v,f,l,par=D.refine(v,f,l,par,s)[:4]; print(lv,s.sum(),len(f))
np.savez(sys.argv[2],v=v,f=f,l=l,parent=par)
