import sys,time; sys.path.insert(0,'projects/family_four_heart/base/fit_chk'); from cam import *
import manifold3d as m
D=parts(['mom','girl']); t0=time.time()
def man(v,f):
    M=m.Mesh(np.asarray(v,np.float32),np.asarray(f,np.uint32)); 
    try: M.merge()
    except Exception as e: print('merge',e)
    b=m.Manifold(M); return b
B={k:man(*D[k][:2]) for k in D}; print({k:(str(b.status()),round(b.volume())) for k,b in B.items()},round(time.time()-t0,1))
lo=np.array([17,-26,40.]); hi=np.array([60,20,112.]); box=m.Manifold.cube(tuple(hi-lo)).translate(tuple(lo)); A=B['mom']^box; G=B['girl']; print('crop',round(time.time()-t0,1))
def ov(d): 
    x=A^G.translate(tuple(map(float,d))); v=x.volume(); return v,(np.array(x.bounding_box()).round(1).tolist() if v>1e-4 else None)
if __name__=='__main__':
    for s in (0,.2,.5,1,2,3,4,5): print('41deg out',s,'overlap mm3',ov(np.array([np.sin(np.radians(41.2)),-np.cos(np.radians(41.2)),0])*s)); 
    print(round(time.time()-t0,1))
