"""stops per piece, turn x tilt.  s5_plan.py DIR"""
import sys; sys.path.insert(0,"scripts"); import numpy as np, pause_plan as pp
N=["skin","black","white","brown","orange","red","blue","beige","denim","grey","pink"]
def plan(V,F,l,yw,t):
    c,s=np.cos(np.radians(yw)),np.sin(np.radians(yw)); q=pp.tilt(V@np.array([[c,s,0],[-s,c,0],[0,0,1]]),t); r,_,_=pp.slot_ranges(q,F,l); p=pp.assign_heads_min_pauses(r,4,.3,1.0,node_cap=40000); return p,r
for n in ("boy","dad","mom","girl"):
    z=np.load(f"{sys.argv[1]}/{n}.npz"); V=z["v"].astype(float); F=z["f"].astype(np.int64); l=z["l"].astype(int)
    for yw,t in [(0,0),(0,-45),(0,-30),(0,-15),(-20,-45),(20,-45),(-45,-45),(45,-45)]:
        p,r=plan(V,F,l,yw,t)
        if p is None: print(n,"turn",yw,"tilt",t,"no plan"); continue
        k,st=pp.count_stops(p); print(n,"turn",yw,"tilt",t,"stops",k,[(round(a,1),round(b,1)) for a,b,_ in st],"|"," ; ".join(" > ".join(f"{N[q[2]]} {q[0]:.0f}-{q[1]:.0f}" for q in h) for h in p) if t in(0,-45) and yw==0 else "",flush=True)
