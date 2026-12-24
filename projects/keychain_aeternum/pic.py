"""pic.py : assembled view (ring through the loop) and the plate, one file per view, labels 0 silver 1 black 2 red"""
import numpy as np, os
H=os.path.dirname(os.path.abspath(__file__)); L={'silver':0,'black':1,'red':2,'ringred':2,'ringblack':1}
def go(out,ring):
    V,l=[],[]
    for n,c in L.items():
        z=np.load(f'{H}/w/k_{n}.npz'); v=z['v'].copy(); v=v+ring if n.startswith('ring') else v; V.append(v[z['f']].reshape(-1,3)); l.append(np.full(len(z['f']),c,np.int8))
    V=np.vstack(V); V=np.c_[V[:,0],-V[:,2],V[:,1]]; np.savez(out,v=V,f=np.arange(len(V)).reshape(-1,3).astype(np.int32),l=np.concatenate(l))
go(H+'/w/asm.npz',np.array([0,39.5,2.6]))
