import sys,time; sys.path.insert(0,'projects/family_four_heart/base/fit_chk'); from hit import *
from collections import defaultdict
c=np.array([37.,-7,55]); u=np.array([.743,-.669,0]); side=np.array([.669,.743,0]); t0=time.time(); Z=defaultdict(float); N=defaultdict(int)
def body(z,x): 
    z-=14; return 'shoes' if z<12 else 'legs' if z<32 else 'shorts / shirt' if z<48 else 'hand on the bag / chest' if z<62 else 'head against mom' if z<88 else "mom's arm at the shoulder"
def go(name,s,rot=(0,0,0),sh=0,up=0):
    g=G.translate(tuple(-c)).rotate(rot).translate(tuple(c+u*s+side*sh+[0,0,up])); x=A^g; v=x.volume()
    out=[]
    if v>.02:
        for p in x.decompose():
            if p.volume()>.01: b=np.array(p.bounding_box()).reshape(2,3).mean(0); k=body(b[2],b[0]); Z[k]+=p.volume(); N[k]+=1; out.append((k,round(p.volume(),2),b.round(0).tolist()))
    print(f'{name:28s} {s} mm out: {v:.2f} mm3',sorted(out,key=lambda q:-q[1])[:3])
for s in (3.5,4.1,5):
    go('straight',s)
for s in (4.1,2.5):
    for n,r in (('turned +2',(0,0,2)),('turned -2',(0,0,-2)),('leans +2 x',(2,0,0)),('leans -2 x',(-2,0,0)),('leans +2 y',(0,2,0)),('leans -2 y',(0,-2,0))): go(n,s,r)
    go('0.6 to the back',s,sh=.6); go('0.6 to the front',s,sh=-.6); go('0.6 up',s,up=.6); go('0.6 down',s,up=-.6)
print({k:(N[k],round(v,1)) for k,v in Z.items()},round(time.time()-t0,1),'s')
