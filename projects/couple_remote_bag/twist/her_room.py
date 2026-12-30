"""her_room.py : can HER OLD head swing like the video?  Balance point beside the spring -> pin moved under it (like EHIM); then how far she leans in 8 directions for heights UP over the first plan, old rim replaced by the new ring (neck_ring.py)"""
import sys,math; sys.path[:0]=['projects/couple_remote_bag/twist','projects/couple_remote_bag/heads']; sys.argv=['x','none']; import runpy,numpy as np; from concurrent.futures import ThreadPoolExecutor
g=runpy.run_path('projects/couple_remote_bag/heads/softer.py',run_name='x'); H=g['heads']()
for n in('HIM','HER'): (Ma,cm,J),top,zt=H[n]; print(n,'weight g',round(Ma*1000,1),'balance point beside the spring axis mm',np.round(np.array(cm[:2])-np.array(top[:2]),2),'over the spring top',round(cm[2]-top[2],1))
from touch_where_lib import *; import pins as p,neck_ring as r
x,y,zt,_=seat.SEATS['w']; pl=zt+1; (Ma,cm,J),top,_z=H['HER']; E=np.array([cm[0]-x,cm[1]-y]); nk=r.cutneck(N['w'],x,y,zt); D8={'front':(1,0,0),'back':(-1,0,0),'left':(0,-1,0),'right':(0,1,0),'front left':(.7,-.7,0),'front right':(.7,.7,0),'back left':(-.7,-.7,0),'back right':(-.7,.7,0)}
def room(hd,up,sh,rim):
    rr=(r.cyl(r.OD0,rim-r.LIFT,r.LIFT,r.OD1)-r.cyl(r.IN,20,0)).translate((x,y,pl)); b=(B['w']+nk+rr).simplify(.05); pv=np.array([x,y,pl+p.BASE+p.GRIP+p.MOVE/2]); h=hd.simplify(.05); b.volume(); h.volume()
    def f(q):
        n,ax=q; R0=lambda a:trimesh.transformations.rotation_matrix(math.radians(a),ax)[:3,:3]; return n,next((a-1 for a in range(4,24,1) if (h.transform((lambda R:np.c_[R,pv-R@pv+R@np.array([-sh[0],-sh[1],up])])(R0(a)))^b).volume()>.05),23)
    with ThreadPoolExecutor(6) as ex: return dict(ex.map(f,D8.items()))
print('shift',E.round(2))
for up,sh,rim in((1.5,(0,0),5.5),(1.5,E,5.5),(2.5,E,6.),(3.5,E,6.5)): o=room(HD['w'],up,sh,rim); print(f'old head, {up} mm up, moved {np.round(sh,1)}: smallest {min(o.values())}',o,flush=True)
