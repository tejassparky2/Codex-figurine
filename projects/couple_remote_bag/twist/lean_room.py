import sys,math; sys.path[:0]=['projects/couple_remote_bag/heads','projects/couple_remote_bag/twist']; import numpy as np; from touch_where_lib import *; import twist as t
x,y,zt,_=seat.SEATS['m']; pv=np.array([x,y,zt+12.]); BD=(B['m']+N['m']).simplify(.05); h=HD['m'].translate((-t.EHIM[0],t.EHIM[1],t.UP)).simplify(.05); o={}
for n,ax in(('front',(1,0,0)),('back',(-1,0,0)),('left',(0,-1,0)),('right',(0,1,0))):
    o[n]=next((a for a in range(4,24,2) if (h.transform((lambda R:np.c_[R,pv-R@pv])(rot(a,ax)))^BD).volume()>.05),24)
print('HIM with the lock leans before he touches (deg):',o)
