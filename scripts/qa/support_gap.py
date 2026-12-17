"""real air gap between the support top and the model above it, read from a slice: support_gap.py plate_1.gcode [LAYER_H]
gap = (Z of the first model line above) - layer height - (Z of the support interface line under it)"""
import sys,re,numpy as np
from collections import defaultdict
lh=float(sys.argv[2]) if len(sys.argv)>2 else .16; num=re.compile(r"([XYZE])(-?[\d.]+)"); x=y=h=0.; kind=""; S=defaultdict(set); M=defaultdict(set); g=.2; hs=None; kinds=defaultdict(int)
for q in open(sys.argv[1],errors="ignore"):
    if q.startswith(";TYPE:"): kind=q[6:].strip().lower(); continue
    if q.startswith(";Z:"): h=round(float(q[3:]),3); continue
    if q.startswith(";HEIGHT:"): hs=float(q[8:]); continue
    if q[:3]=="G1 ":
        d=dict(num.findall(q)); X=float(d.get("X",x)); Y=float(d.get("Y",y))
        if float(d.get("E",0))>0 and (X!=x or Y!=y) and "tower" not in kind and kind!="custom":
            n=max(1,int(np.hypot(X-x,Y-y)/.15)); t=S if kind=="support interface" else (None if kind.startswith("support") else M)
            if t is None: x,y=X,Y; continue
            if t is S: kinds[(kind,hs)]+=1
            for k in np.linspace(0,1,n+1): t[(round((x+k*(X-x))/g),round((y+k*(Y-y))/g))].add(h)
        x,y=X,Y
G=defaultdict(int); B=defaultdict(int)
for c,z in S.items():
    m=sorted(M.get(c,()))
    for s in z:
        a=[v for v in m if v>s+.001]
        if a and not any(s<w<a[0] for w in z) and a[0]-s<1.2: G[round(a[0]-lh-s,2)]+=1
        b=[v for v in m if v<s-.001]
        if b and not any(b[-1]<w<s for w in z) and s-b[-1]<1.2: B[round(s-lh-b[-1],2)]+=1
for n,D in (("top gap (under the model)",G),("bottom gap (support standing on the model)",B)): T=sum(D.values()); print(n,{k:f"{100*v/T:.0f}%" for k,v in sorted(D.items()) if v/T>.02})
print("support line heights",dict(sorted(((k[0],k[1]),v) for k,v in kinds.items() if v>50)))
