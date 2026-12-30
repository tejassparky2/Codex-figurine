"""scan9.py w|m UP sx:sy,.. : scan8 with the new screw-pin necks (pins8.py) in place"""
import sys; K=sys.argv[1]; UP=float(sys.argv[2]); sys.argv=['x',K,str(UP),'11',sys.argv[3]]
import pathlib; s=open('projects/couple_remote_bag/twist/scan8.py',encoding='utf-8').read().split('with ThreadPool')[0]; exec(s)
import pins8 as p8
def one2(s):
    global B0; p8.SH[K]=s; q=p8.neck_pin(K).translate((x,y,pl)); base=(B[k]+(r.cutneck(N['w'],x,y,zt) if k=='w' else N[k])+q+B[ot]+N[ot]+HD[ot]).simplify(.06); B1=crop(base); B1.volume(); h=hd.translate((s[0],s[1],UP-.16)); o={}
    pv=np.array([x+p8.OFF[k][0]+s[0],y+p8.OFF[k][1]+s[1],pl+p8.HN[k]+.92+6.5])
    for n,ax in D8.items():
        hit=lambda a:(h.transform((lambda R:np.c_[R,pv-R@pv])(rot(a,ax)))^B1).volume()>.03
        lo,hi=0,20
        while hi-lo>.6: a=(lo+hi)/2; lo,hi=(lo,a) if hit(a) else (a,hi)
        o[n]=round(lo,1)
    return s,o
for s in G: s,o=one2(s); print(K,UP,'head moved',s,'smallest',min(o.values()),o,flush=True)
