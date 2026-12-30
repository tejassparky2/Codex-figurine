"""slow.py : owner 30 Dec "How to act as that youtube video" (clay bobbleheads: 2.7 swings a second, measured) -> new heads: spring deeper in the head (more rings), head printed solid (heavier), spring under the balance point (no lean).  Calculated."""
import sys,runpy; sys.path[:0]=['projects/couple_remote_bag/heads','projects/couple_remote_bag/twist']; sys.argv=['x']; import numpy as np,twist as t,seat; g=runpy.run_path('projects/couple_remote_bag/heads/softer.py',run_name='x'); run=g['run']; T,P,Q,body=g['T'],g['P'],g['Q'],g['body']; B=body.__globals__
s=1+t.SEAT+t.FH+.7+t.LD
for n,k in(('HIM','m'),('HER','w')):
    x,y,zt,_=seat.SEATS[k]; h=T(Q+f'heads/w/{k}_head.npz'); top=np.array([x,y,zt+seat.FREE]); print(n,'top of the head over the old holder seat %.1f mm'%(h.bounds[1][2]-top[2]))
    for fi in(.10,.5,1.):
        B['FILL']=fi; b=body([h,P(x,y,zt)]); e=b[1]-top; print(f'  infill {fi*100:.0f} %: {b[0]*1e3:.0f} g, balance {e[0]:+.1f} right {e[1]:+.1f} back {e[2]:+.1f} up')
        for deep in(0,6):
            o=[]
            for d,N in((.66e-3,14),(.70e-3,14)) if deep==0 else((.66e-3,20),(.70e-3,20),(.73e-3,20)):
                L=t.FREE+deep; tp=top-[0,0,s-deep]; tp[0]=b[1][0]; r=run(*b,tp,h.bounds[1][2],d,N,L*1e-3,OD=8e-3); o.append(f'wire {d*1e3:.2f} {N} rings: {r[0]:.1f}/s, {r[1]:.0f} mm{"" if r[4] else " FALLS"}')
            print(f'     spring {deep} mm deeper:',' | '.join(o))
print('with steel M8 nuts (5.2 g, 13 wide, 6.5 high) in a pocket over the lock:')
for n,k,nuts in(('HIM','m',2),('HIM','m',1),('HER','w',0),('HER','w',1)):
    x,y,zt,_=seat.SEATS[k]; h=T(Q+f'heads/w/{k}_head.npz'); top=np.array([x,y,zt+seat.FREE]); B['FILL']=1.; M,cm,J=body([h,P(x,y,zt)]); m=nuts*(5.2e-3-1.24e-6*950)
    p=top+[0,0,1.5+3.25*max(nuts,1)]; c=(M*cm+m*p)/(M+m); I=lambda v:np.eye(3)*(v@v)-np.outer(v,v); J2=J+M*I(cm-c)+m*I(p-c)+np.eye(3)*m*(6.5*nuts)**2/12
    for deep in(0,): print(f'  {n} solid + {nuts} nuts: {(M+m)*1e3:.0f} g, balance {(c-top)[2]:+.1f} up, {(c-top)[0]:+.1f} right {(c-top)[1]:+.1f} back |',' | '.join((lambda r:f'wire {d*1e3:.2f} {N} rings {r[0]:.1f}/s {r[1]:.0f} mm{"" if r[4] else " FALLS"}')(run(M+m,c,J2,np.array([c[0],top[1],top[2]-s+deep]),h.bounds[1][2],d,N,t.FREE*1e-3,OD=8e-3)) for d,N in((.66e-3,12),(.66e-3,14),(.70e-3,12),(.70e-3,14),(.73e-3,14))))
