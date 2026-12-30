"""plate7.py : everything both heads need for the slow swing on ONE A1 plate under 80 x 80 mm: neck pins, his head pins, her tilted head pins, her neck rings, his twist lock.  Packs circles by random tries, saves w/plate7.npz + w/plate7_map.json (what lies where)"""
import sys,json,math; sys.path[:0]=['projects/couple_remote_bag/twist','projects/couple_remote_bag/heads']; sys.argv=['x']; import numpy as np,manifold3d as mf,twist as t,pins as p,neck_ring as r,her_pin as h
b,tp=t.jig(); IT=[('stand',b),('stand top',tp)]+[('neck lock',t.socket(11.3))]+[('his head lock',t.socket(13.,True,.1*i,t.EHIM)) for i in(0,1)]+[(f'spring holder {q}',t.holder(t.SPR[q][1],q,t.SPR[q][2])) for q in(1,2,2,3)]+[('lock disc',t.lock())]*4
IT+=[(f'neck pin {i}',p.pin(p.WID[i],i)) for i in(1,2,3)]+[(f'his head pin {i}',p.pin(p.WID[i],i,t.EHIM)) for i in(1,2,3)]+[(f'her head pin {i}',h.her(6.7,i,h.WED[i])[0]) for i in(1,2,2,3)]+[('her neck ring',r.ring().rotate((180,0,0)).translate((0,0,r.TOP)))]*2
def cen(m): c=m.project().to_polygons(); q=np.vstack(c); o=(q.min(0)+q.max(0))/2; return o,np.linalg.norm(q-o,axis=1).max()
C=[cen(m) for _,m in IT]; R=np.array([q[1] for q in C[2:]]); W,H,G=77.,79.,1.3; best=None; rng=np.random.default_rng(3); rect=[(0,0,40,16),(0,17.4,40,16)]
import numba
@numba.njit
def pack(R,o,seed,W,H,G,rx,ry):
    np.random.seed(seed); n=len(R); X=np.zeros((n,2)); done=0
    for k in o:
        bx=1e9; bp=(0.,0.)
        for _ in range(9000):
            x=R[k]+np.random.random()*(W-2*R[k]); y=R[k]+np.random.random()*(H-2*R[k]); dx=max(0.,x-rx); dy=max(0.,y-ry)
            if dx*dx+dy*dy<(R[k]+G)**2: continue
            ok=True
            for j in o[:done]:
                if (X[j,0]-x)**2+(X[j,1]-y)**2<(R[j]+R[k]+G)**2: ok=False; break
            if ok and x+1.05*y<bx: bx=x+1.05*y; bp=(x,y)
        if bx>1e8: return done,X
        X[k,0],X[k,1]=bp; done+=1
    return done,X
if __name__=='__main__':
    for s in range(400):
        o=np.argsort(-R+rng.normal(0,1.2,len(R))); n,X=pack(R,o,s,W,H,G,40.,33.4)
        if best is None or n>best[0]: best=(n,X,o)
        if n==len(R): break
    n,X,o=best; print('placed',n,'of',len(R),'after',s+1,'tries')
    if n==len(R):
        P=[]; J=[]
        for i,(nm,m) in enumerate(IT):
            q=np.array([20.,8.+17.4*i]) if i<2 else X[i-2]; q=q-[W/2,H/2]; P.append(m.translate((q[0]-C[i][0][0],q[1]-C[i][0][1],-m.bounding_box()[2]))); J.append([nm,*q.round(1).tolist(),round(C[i][1],1)])
        a=t.M.compose(P); print('pieces',len(a.decompose()),'box',[round(v,1) for v in a.bounding_box()],'cm3',round(a.volume()/1000,2)); print('smallest gap',round(min(P[i].min_gap(P[j],2.) for i in range(len(P)) for j in range(i)),2)); t.save('plate7',a); json.dump(J,open('projects/couple_remote_bag/twist/w/plate7_map.json','w'))
