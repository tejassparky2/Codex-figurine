"""lean2.py w|m : both peg ways in, free lean in 8 directions, folds against neck and head while bent; the head sits where its weight is over the spring"""
import sys; sys.path[:0]=['projects/couple_remote_bag/wob2']; import numpy as np,manifold3d as mf,math,wob2 as q
k=sys.argv[1]; M=mf.Manifold; ld=lambda f:(lambda z:M(mf.Mesh(z['v'].astype(np.float32),z['f'].astype(np.uint32))))(np.load(f)); x,y=q.AX[k]; ZN=q.ZNK[k]
hd=ld(q.O+k+'_head.npz').simplify(.03).translate((-q.HO[k][0],-q.HO[k][1],0)); nk=ld(q.O+k+'_neck.npz'); bo=(ld(q.D+('w_body_u2' if k=='w' else 'm_body')+'.npz').trim_by_plane((0,0,1),ZN-40)).simplify(.03); fix=bo+nk; pv=(x,y,ZN-q.DW+q.LF/2)
def turned(m,t,ph,p): return m.translate((-p[0],-p[1],-p[2])).rotate((0,0,-ph)).rotate((0,t,0)).rotate((0,0,ph)).translate(p)
r=[]
for ph in range(0,360,45):
    a,z=0,22
    while z-a>.5:
        g=(a+z)/2
        if (turned(hd,g,ph,pv)^fix).volume()>.02: z=g
        else: a=g
    c=sorted((turned(hd,a+2,ph,pv)^fix).decompose(),key=lambda u:-u.volume()); r.append((ph,round(a,1),[round(v) for v in c[0].bounding_box()] if c else ''))
print(k,'at rest: touch %.3f mm3, air %.2f mm'%((hd^fix).volume(),hd.min_gap(fix,6.)),'| free lean (0 = image right, 90 = back):',[(a,b) for a,b,_ in r]); print('   first touch 2 deg later',[(a,c) for a,_,c in r])
for n,s in q.SPR.items():
    m,d=q.spring(*s,notch=int(n)); g=q.stand(m,k); y0=(q.LF-d['zig'])/2; z00=ZN-q.DW+y0-.5; o=[]
    for th in(8,12):
        w=0
        for ph in range(0,360,45):
            H=turned(hd,th,ph,pv)
            for i in range(10):
                z0,z1=z00+(d['zig']+1)*i/10,z00+(d['zig']+1)*(i+1)/10; f=(i+.5)/10; sl=g.trim_by_plane((0,0,1),z0).trim_by_plane((0,0,-1),-z1); dx=math.radians(th)*d['zig']*f*f/2; w=max(w,(turned(sl,th*f,ph,(x,y,(z0+z1)/2)).translate((dx*math.cos(math.radians(ph)),dx*math.sin(math.radians(ph)),0))^(H+nk)).volume())
        o.append((th,round(w,2)))
    print('  spring',n,'pieces',len(m.decompose()),'in the neck %.3f, in the head %.3f mm3 overlap'%((g^nk).volume(),(g^hd).volume()),'| pushed in from above',[round((g.translate((0,0,u))^nk).volume(),3) for u in(1,4)],'| head down on it',[round((hd.translate((0,0,u))^g).volume(),3) for u in(1,4)],'| bent folds touch',o)
print('   air left at 12 deg lean, mm',[(ph,round(turned(hd,(12 if k=='m' else 9),ph,pv).min_gap(fix,5.),2)) for ph in range(0,360,45)])
