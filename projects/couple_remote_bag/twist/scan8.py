"""scan8.py w|m UP TOPD : which place of the head over the neck gives the most room all round?  (head shift grid, one height, neck rim top TOPD wide; near parts only, 0.06 mm detail)"""
import sys; K=sys.argv[1]; UP=float(sys.argv[2]); TD=float(sys.argv[3]); G=[tuple(float(v) for v in q.split(':')) for q in sys.argv[4].split(',')]; sys.argv=['x','w','1']
src=open('projects/couple_remote_bag/twist/room8.py',encoding='utf-8').read().split("if __name__")[0].replace("k=sys.argv[1]",f"k='{K}'"); exec(src)
hd=HD[k].simplify(.06); bb=hd.bounding_box(); crop=lambda m:m^M8.cube((bb[3]-bb[0]+24,bb[4]-bb[1]+24,bb[5]-bb[2]+24)).translate((bb[0]-12,bb[1]-12,bb[2]-14)); M8=mf.Manifold
nk=r.cutneck(N['w'],x,y,zt)+(r.cyl(13.4,2.-.22,.22)+r.cyl(13.4,RT0+UP-2.,2.,TD)-r.cyl(9.4,30,0)).translate((x,y,pl)) if k=='w' else N[k]
B0=crop((B[k]+nk+B[ot]+N[ot]+HD[ot]).simplify(.06)); B0.volume(); pv=np.array([x,y,pl+2+.9+6.5+UP/2])
def one(s):
    h=hd.translate((s[0],s[1],UP-.16)); o={}
    for n,ax in D8.items():
        hit=lambda a:(h.transform((lambda R:np.c_[R,pv-R@pv])(rot(a,ax)))^B0).volume()>.03
        lo,hi=0,18
        while hi-lo>.6: a=(lo+hi)/2; lo,hi=(lo,a) if hit(a) else (a,hi)
        o[n]=round(lo,1)
    return s,o
with ThreadPoolExecutor(3) as ex:
    for s,o in ex.map(one,G): print(K,UP,TD,'shift',s,'smallest',min(o.values()),list(o.values()),flush=True)
