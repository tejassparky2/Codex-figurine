"""assembly_sim.py NAME=part.npz ... --step "girl>mom:0,48" --step "boy>dad" ... [--play .1] : simulate gluing a split model by hand, step by step, with the REAL order and everything already glued standing in the way.
A step "a+b>c+d:el,az" moves parts a and b (already glued together) out of c and d along the way out el,az (0 = to the viewer, 90 = +x, 180 = back).  Without a direction every way of a coarse fan is tried and the best is kept.
At every point of the way the true overlap is measured, also pushed --play mm to 4 sides (print error).  PASS = no bite thicker than .05 mm (a layer is .16 mm, support marks and glue room are judged by glue_room.py)."""
import argparse,sys,time,itertools,numpy as np,manifold3d as m3
from pathlib import Path
sys.path[:0]=[str(Path(__file__).parent),str(Path(__file__).resolve().parents[2])]
from joint_path import vec
p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('parts',nargs='+'); p.add_argument('--step',action='append',required=True); p.add_argument('--play',type=float,default=.1); p.add_argument('--limit',type=float,default=.05); a=p.parse_args()
M={}
for s in a.parts:
    n,f=s.split('=',1); z=np.load(f); M[n]=m3.Manifold(m3.Mesh(z['v'].astype('f4'),z['f'].astype('u4'))); print(n,M[n].status(),round(M[n].volume()/1000,1),'cm3')
bb={n:np.array(m.bounding_box()).reshape(2,3) for n,m in M.items()}
def crop(n,o,pad):                       # only the part of n that can ever meet o on its way
    lo=np.maximum(bb[n][0],bb[o][0]-pad)-.01; hi=np.minimum(bb[n][1],bb[o][1]+pad)+.01
    return M[n]^m3.Manifold.cube((hi-lo).tolist()).translate(lo.tolist()) if (hi>lo).all() else None
def bite(G,B,t):
    X=G^B.translate(t.tolist()); return max([2*q.volume()/q.surface_area() for q in X.decompose() if q.volume()>.003] or [0]) if X.volume()>.003 else 0.
def way(mv,st,d,S,plays):
    d=d/np.linalg.norm(d); u=np.cross(d,[0,0,1.]); u=u/np.linalg.norm(u) if np.linalg.norm(u)>1e-6 else np.array([1.,0,0]); w=np.cross(d,u); r=(0.,'','',0.)
    for G,B,n in pairs:
        for s in S:
            for k,o in (('true',0*u),('+u',u),('-u',-u),('+w',w),('-w',-w))[:5 if plays else 1]:
                b=bite(G,B,d*s+o*a.play)
                if b>r[0]: r=(b,n,k,s)
    return r
FAR=(0,.1,.25,.5,1,1.5,2,3,4,6,8,11,15,20,28,40); bad=0
for st in a.step:
    t=time.time(); q,_,d=st.partition(':'); mv,_,fx=q.partition('>'); mv,fx=mv.split('+'),fx.split('+'); pairs=[]
    for x,y in itertools.product(fx,mv):
        pad=np.full(3,45.); G=crop(x,y,pad); B=crop(y,x,pad)
        if G is not None and B is not None: pairs.append((G,B,x+'|'+y))
    if not d:
        c=sorted((way(mv,fx,vec(e,z),(0,.25,.5,1,2,4,8,15),False)[0],e,z) for e in (-15,0,15) for z in range(0,360,24)); d='%d,%d'%c[0][1:]; print('  best ways (bite mm, el, az)',[(round(x[0],3),*x[1:]) for x in c[:5]])
    r=way(mv,fx,vec(*map(float,d.split(','))),FAR,True); ok=r[0]<=a.limit; bad+=not ok
    print('%s  %s  way out %s: worst touch %.3f mm thick (%s, %s, %.2f mm out)  %.0f s'%('PASS' if ok else 'FAIL',q,d,r[0],r[1],r[2],r[3],time.time()-t),flush=True)
print('ASSEMBLY','PASS' if not bad else 'FAIL'); sys.exit(bool(bad))
