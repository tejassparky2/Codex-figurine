"""ease.py SRC DST [AIR=.30] : more side air for the parts that are still to print (owner 2 Jan 2027 "from next time give little more gap to push"): the father is on the printer and stays as he is.
mother loses what the father would touch when he is moved AIR mm left / right / up / down / diagonally, the small boy the same against the mother.  Front-back (flat glue faces) is not touched."""
import sys,time,numpy as np,manifold3d as m3; from scipy.spatial import cKDTree; from pathlib import Path
S,D=Path(sys.argv[1]),Path(sys.argv[2]); A=float(sys.argv[3]) if len(sys.argv)>3 else .30; D.mkdir(exist_ok=True,parents=True); t0=time.time()
Z={k:dict(np.load(S/f'{k}.npz')) for k in('father','mother','small')}; M={k:m3.Manifold(m3.Mesh(z['v'].astype(np.float32),z['f'].astype(np.uint32))) for k,z in Z.items()}; d=A/2**.5
SH=[(A,0,0),(-A,0,0),(0,0,A),(0,0,-A),(d,0,d),(d,0,-d),(-d,0,d),(-d,0,-d)]
def near(a,b):                                                   # only the part of b that lies round a
    q=a.bounding_box(); return b^m3.Manifold.cube([q[i+3]-q[i]+4 for i in range(3)]).translate([q[i]-2 for i in range(3)])
def ease(k,o):
    a=M[k]; b=near(a,M[o]); r=a
    for s in SH: r=r-b.translate(s)
    P=sorted(r.decompose(),key=lambda m:-m.volume()); print(k,'against',o,'volume %.1f -> %.1f mm3, pieces'%(a.volume(),P[0].volume()),[round(p.volume(),3) for p in P[1:6]],'%.0f s'%(time.time()-t0),flush=True); r=P[0]; u=r.to_mesh(); v,f=np.asarray(u.vert_properties)[:,:3],np.asarray(u.tri_verts); z=Z[k]; l=z['l'][cKDTree(z['v'][z['f']].mean(1)).query(v[f].mean(1),workers=-1)[1]]; np.savez(D/f'{k}.npz',v=v.astype(np.float32),f=f.astype(np.int32),l=l)
np.savez(D/'father.npz',**Z['father']); ease('mother','father'); ease('small','mother')
