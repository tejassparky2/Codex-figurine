"""raise_it.py : what gives her head more room: straight spring, and the spring pulled 1-4 mm longer (head higher)?  Also: where it touches first (places on the body), and can the spring be seen then?"""
import sys,math; sys.path[:0]=['projects/couple_remote_bag/heads']; import numpy as np,manifold3d as mf,touch_where_lib as T

for k,n in (('w','HER'),('m','HIM')):
    for up in (0,2,3,4):
        out=[]
        for d,ax in T.DIR.items():
            hit=None
            for a in range(2,19):
                h=T.put(k,a,ax,down=.7-up); q=h^T.N[k]; r=h^T.B[k]
                if q.volume()>.05 or r.volume()>.05: x=q if q.volume()>r.volume() else r; b=x.bounding_box(); hit=(a,'neck' if q.volume()>r.volume() else 'body',[round((b[j]+b[j+3])/2) for j in range(3)]); break
            out.append(f"{d} {hit[0]} ({hit[1]} at {hit[2]})" if hit else f"{d} 18+")
        print(n,'head %d mm higher |'%up,', '.join(out),flush=True)
