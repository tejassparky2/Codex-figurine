"""rest_lean.py : how far does each head hang to the side by its own weight on the thin spring (balance point beside the spring)?  lean in degrees, and mm at the crown"""
import sys,math; sys.path[:0]=['projects/couple_remote_bag/twist','projects/couple_remote_bag/heads']; sys.argv=['x','none']; import sim3d as S,pins as p,numpy as np
SH=1+p.BASE+1.4
for n in('HIM','HER'):
    (M,cm,J),top,zt=S.H[n]
    for N in(6,7):
        h=S.Head(n,.46e-3,N,p.MOVE*1e-3,7.55e-3,SH,.038,True); K=h.K; W=M*9.81
        for sh in((0,0),(.5,.5),(1,1)):
            o=(np.array(cm[:2])-np.array(top[:2]))*(1-np.array(sh))*1e-3; f=np.array([0,0,0,-o[1]*W,o[0]*W,0]); q=np.linalg.solve(K,f); print(n,N,'moving rings, pin moved',np.round((np.array(cm[:2])-np.array(top[:2]))*np.array(sh),1),'mm -> hangs',round(math.degrees(math.hypot(q[3],q[4])),1),'deg, slides',round(math.hypot(q[0],q[1])*1e3,1),'mm')
