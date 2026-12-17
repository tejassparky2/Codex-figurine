import sys; sys.path.insert(0,"leak"); from tr import *
M=Mesh("leak/b2.npz"); SK,BK,WH,GO,YE,GR=range(6)
# belt top crease (z along the back, then along his right side), belt = yellow, cloth above = green
zx=lambda X:np.interp(X[:,0],[-16.4,-12.3,-.4,12.7],[32.75,33.1,33.62,34.1]); zy=lambda X:np.interp(X[:,1],[8,15,20,26,29.5],[32.8,32.1,32.2,32.75,33.3])
zc=lambda X:np.where(X[:,0]>-13,zx(X),zy(X)); Zb=lambda X:(X[:,1]>3)&(X[:,0]<12.72)&(X[:,2]>30.5)&(X[:,2]<36)&((X[:,1]>18)|(X[:,0]<-8))
M.field(lambda X:X[:,2]-zc(X),Zb); C=M.C; k=Zb(C)&(np.abs(C[:,2]-zc(C))<2.2); up=C[:,2]>zc(C); A=M.A
m=k&up&(M.L==YE)&((C[:,0]>-13)|(C[:,1]>21)); print("cloth over the belt",A[m].sum().round(1)); M.L[m]=GR; m=k&~up&np.isin(M.L,(GR,SK)); print("belt",A[m].sum().round(1)); M.L[m]=YE
# his left side: roll in front of the stole = yellow; gold crumbs on the stole = green
C=M.C; y=C[:,1]; zl=np.interp(y,[0,14],[34.55,35.25]); m=(C[:,0]>12)&(y>2)&(y<14.6)&(C[:,2]>32.3)&(C[:,2]<zl)&((M.L==GR)|((M.L==SK)&(C[:,0]<20.6))); m&=~((C[:,0]<17.2)&(y<3)); print("left roll",M.A[m].sum().round(1)); M.L[m]=YE
m=(C[:,0]>14.5)&(C[:,0]<17.3)&(y>-1.5)&(y<3.2)&(C[:,2]>31.5)&(C[:,2]<44)&np.isin(M.L,(GO,YE)); print("crumbs on the stole",M.A[m].sum().round(1)); M.L[m]=GR
C=M.C; m=(C[:,0]>17.6)&(C[:,1]>3)&(C[:,1]<17)&(C[:,2]>32.3)&(C[:,2]<34.85)&np.isin(M.L,(GR,SK)); M.L[m]=YE; w=(C[:,0]>15.5)&(C[:,1]>1)&(C[:,1]<16.5)
m=w&(M.L==YE)&(C[:,2]>=34.85)&(C[:,2]<35.45); print("spill to skin",M.A[m].sum().round(2)); M.L[m]=SK; m=w&np.isin(M.L,(YE,GO))&(C[:,2]>=35.45)&(C[:,2]<39.3)&(C[:,0]<23); print("cord to green",M.A[m].sum().round(2)); M.L[m]=GR
# stole on the knee, stole / belt corner at the back
A_=(40,-5,22,-40); e=[(-13,5.4),(-11,4.5),(-9.5,3),(-8.4,1.3),(-7.6,-.5),(-6.9,-2.3),(-6.3,-4.2),(-5.9,-6.2),(-5.5,-8),(-5.1,-10),(-4.7,-12),(-4.5,-13)]
M.poly(A_,e+[(-13,-13)],[GR],YE); M.poly(A_,e+[(x+1.1,z) for x,z in e[::-1]],[YE],GR,dep=.9)
B_=(36,-20,9,-20); e=[(4.7,10.9),(5.1,9),(5.25,7),(5.5,5),(5.6,3),(5.7,1),(5.95,-1),(6.15,-2.5),(6.15,-3.8),(6.5,-4.4),(7.0,-4.9)]
M.poly(B_,e+[(2,-4.9),(2,10.9)],[GR],YE); M.poly(B_,e+[(x+1.,z+.1) for x,z in e[::-1]],[YE],GR,dep=.9)
C_=(18,30,24,180); e=[(4.65,9.6),(4.62,1.6),(3.4,1.35),(1.8,1.0),(0,.4),(-1.8,-.3),(-3.2,-1.0),(-4.5,-2.35),(-6,-4.0),(-7.5,-5.85),(-9,-7.8)]
M.poly(C_,e+[(-5,-9),(9,-9),(9,9.6)],[GR],YE,dep=1.2); M.poly(C_,e+[(-9,-6.2),(-3,0),(0,3),(2.5,9.6)],[YE],GR,dep=1.2)
def belt(v,l,a=.8,b=1.3,up=YE,dn=(GR,SK),to=GR,dep=.8):
    M.poly(v,l+[(x,z-b) for x,z in l[::-1]],list(dn),YE,dep=dep)
    if a: M.poly(v,l+[(x,z+a) for x,z in l[::-1]],[up],to,dep=dep)
belt((-10,25,34,95),[(-6.15,-.25),(-5.8,-.6),(-5,-.95),(-4,-1.1),(-2,-1.2),(0,-1.27),(1.5,-1.3)]); belt((-10,25,34,95),[(1.4,-1.3),(3,-1.31),(7,-1.33)],a=.5,to=SK); belt((-18,15,34,95),[(-5,-1.23),(-3.5,-1.26),(-1,-1.35),(1.5,-1.5),(3,-1.75)],a=.5,b=.9,to=SK)
belt((-10,30,34,180),[(-7,-.86),(-3,-1.05),(0,-1.17),(3,-1.22),(6.3,-1.23)]); belt((8,30,34,180),[(-4.75,-.02),(0,-.22),(3,-.4),(7,-.62)])
belt((21,16,34,-105),[(-1,.83),(3,.76),(5.85,.68)],a=0,b=2.6); belt((20,10,36,-110),[(-6.8,-1.9),(-6.5,-1.5),(-5.5,-1.35),(-3.5,-1.3)],a=0,b=2.9)
M.poly((38,-20,7,-20),[(3.6,5.9),(3.65,4),(3.85,2),(4.1,1),(4.2,0),(4.2,-1),(4.4,-1.8),(4.9,-2.5),(5.1,-2.8),(4.5,-4),(2.5,-3),(2.5,5.9)],[GR],YE,dep=1.8)
C=M.C; m=(M.L==GO)&(C[:,0]>-20)&(C[:,0]<-12)&(C[:,1]>-1)&(C[:,1]<7)&(C[:,2]>34.5)&(C[:,2]<39.1); print("cord gold",M.A[m].sum().round(2)); M.L[m]=GR
body=lambda s:(s.C[:,2]<78)&~np.isin(s.L,(BK,WH))&(s.C[:,2]>.35)
M.specks(1.2,zone=lambda C:C[:,2]<72)
C=M.C; m=(M.L==GR)&(C[:,0]>14)&(C[:,1]>2)&(C[:,1]<16)&(C[:,2]>31.5)&(C[:,2]<36.5); a,b=adj(M.V,M.F); c=comps(len(M.F),a,b,m); ar=np.bincount(c,M.A*m)
for q in np.argsort(-ar)[:5]: print("green left",ar[q].round(2),C[c==q].min(0).round(1),C[c==q].max(0).round(1))
M.smooth(body,.4,.3,tag="body"); M.smooth(body,.28,.15,tag="body2"); M.specks(.5,zone=lambda C:C[:,2]<72); M.save("leak/b3.npz")
