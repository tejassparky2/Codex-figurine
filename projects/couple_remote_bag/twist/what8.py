"""what8.py w|m UP SX,SY : what does the head touch at rest and when it leans, and where"""
import sys; K=sys.argv[1]; UP=float(sys.argv[2]); S=[float(q) for q in sys.argv[3].split(',')]; A=[float(q) for q in sys.argv[4].split(',')]; sys.argv=['x','w','1']
src=open('projects/couple_remote_bag/twist/room8.py',encoding='utf-8').read().split("if __name__")[0].replace("k=sys.argv[1]",f"k='{K}'"); exec(src)
ot='m' if k=='w' else 'w'; nk=r.cutneck(N['w'],x,y,zt) if k=='w' else N[k]; ring=(r.cyl(13.4,RT0+UP-.22,.22,12.6)-r.cyl(10.6,30,0)).translate((x,y,pl)); PT={'own body':B[k],'neck':nk,'partner body':B[ot],'partner neck':N[ot],'partner head':HD[ot]}
if k=='w': PT['new ring']=ring
h=HD[k].translate((S[0],S[1],UP-.16)); pv=np.array([x,y,pl+2+.9+6.5+UP/2]); print(K,'up',UP,'shift',S)
for a in A:
    for n,ax in D8.items():
        if a==0 and n!='front': continue
        q=h.transform((lambda R:np.c_[R,pv-R@pv])(rot(a,ax)))
        for m,b in PT.items():
            c=q^b
            if c.volume()>.03: bb=c.bounding_box(); print('  lean',a,n,'touches',m,round(c.volume(),2),'mm3 at x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f'%(bb[0]-x,bb[3]-x,bb[1]-y,bb[4]-y,bb[2]-pl,bb[5]-pl))
