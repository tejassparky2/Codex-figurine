"""room8.py w|m UP,UP.. [SX,SY] : how far each printed head can lean from rest in 8 directions before it touches ANYTHING (own body, partner, his head, phone, neck rim), when it stands UP mm higher than first planned and the pin is right under its true balance point (rest8.py).  Pivot = middle of the spring."""
import sys,math; k=sys.argv[1]; UPS=[float(q) for q in sys.argv[2].split(',')]; SH=[float(q) for q in sys.argv[3].split(',')] if len(sys.argv)>3 else None
sys.path[:0]=['projects/couple_remote_bag/twist','projects/couple_remote_bag/heads']; sys.argv=['x','none']; import rest8 as r8,neck_ring as r; from touch_where_lib import *; from concurrent.futures import ThreadPoolExecutor
x,y,zt,sink=seat.SEATS[k]; pl=zt+1; o=r8.head(k)[1][:2]-[x,y]; S=-o if SH is None else np.array(SH); ot='m' if k=='w' else 'w'; RT0=4.
D8={'front':(1,0,0),'back':(-1,0,0),'left':(0,-1,0),'right':(0,1,0),'front left':(.7,-.7,0),'front right':(.7,.7,0),'back left':(-.7,-.7,0),'back right':(-.7,.7,0)}
def body(up):
    nk=r.cutneck(N['w'],x,y,zt)+(r.cyl(13.4,RT0+up-.22,.22,12.6)-r.cyl(10.6,30,0)).translate((x,y,pl)) if k=='w' else N[k]; return (B[k]+nk+B[ot]+N[ot]+HD[ot]).simplify(.04)
def lean(up,B0):
    h=HD[k].translate((S[0],S[1],up-.16)); h.volume(); pv=np.array([x,y,pl+2+.9+6.5+up/2])
    def f(q):
        hit=lambda a:(h.transform((lambda R:np.c_[R,pv-R@pv])(rot(a,q[1])))^B0).volume()>.03
        if hit(0): return q[0],0
        lo,hi=0,26
        while hi-lo>.5: a=(lo+hi)/2; lo,hi=(lo,a) if hit(a) else (a,hi)
        return q[0],round(lo,1)
    with ThreadPoolExecutor(3) as ex: return dict(ex.map(f,D8.items()))
if __name__=='__main__':
    print(k,'head moved',S.round(2))
    for up in UPS: B0=body(up); B0.volume(); print('  up',up,lean(up,B0),flush=True)
