import sys,io,contextlib,numpy as np,manifold3d as mf; sys.path[:0]=['projects/man_on_white_suv/car']
with contextlib.redirect_stdout(io.StringIO()): import badge2 as b
M=mf.Manifold; S='projects/man_on_white_suv/car/sim/'; r=np.load(S+'rear.npz'); R=M(mf.Mesh(r['v'].astype('f4'),r['f'].astype('u4')))^M.cube((14,8,12)).translate((-7,249,56)); e=np.load(S+'emblem.npz')['v']; cz=(e[:,2].min()+e[:,2].max())/2
T=M.compose([b.B,b.S]).rotate((0,0,180)).rotate((-90,0,0)); out=[]
for dz in np.arange(-.3,.31,.1):
    for dx in (-.05,0,.05):
        q=T.translate((dx,0,cz+dz)); lo,hi=250.,256.
        for _ in range(14): m=(lo+hi)/2; lo,hi=(m,hi) if (q.translate((0,m,0))^R).volume()>.005 else (lo,m)
        # side air: grow the oval until it touches with the back 0.3 mm off the floor
        g=0
        for s in np.arange(.05,.6,.05):
            o=M.extrude(b.o.offset(s,mf.JoinType.Round),.5).translate((0,0,.3)).rotate((0,0,180)).rotate((-90,0,0)).translate((dx,hi+.0,cz+dz))
            if (o^R).volume()>.01: break
            g=s
        out.append((round(float(g),2),round(hi,2),round(float(dz),1),dx))
print(sorted(out,reverse=True)[:4],'| surface of the car at the badge y about 253.8 to 253.2')
