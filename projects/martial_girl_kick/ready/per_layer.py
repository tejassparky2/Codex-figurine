"""grams + minutes per plate height from an Orca G-code, by kind. per_layer.py plate.gcode"""
import sys,re,collections
z=0;E=collections.defaultdict(lambda:collections.Counter());T={};typ="";x=y=0;f=1;e=0;tm=collections.Counter()
for L in open(sys.argv[1],errors="ignore"):
    if L.startswith(";"):
        if L.startswith(";Z:"): z=float(L[3:])
        elif L.startswith(";TYPE:"): typ=L[6:].strip()
        continue
    if L[:3] in("G1 ","G0 ","G2 ","G3 "):
        d={w[0]:w[1:] for w in L.split(";")[0].split()[1:]}; 
        try:
            nx,ny=float(d.get("X",x)),float(d.get("Y",y)); f=float(d.get("F",f*60))/60; q=float(d.get("E",0))
        except ValueError: continue
        s=((nx-x)**2+(ny-y)**2)**.5; x,y=nx,ny; b=int(z//10)*10
        if q>0 and s>0: E[b][typ]+=q*2.405*1.24/1000
        tm[b]+=s/max(f,1)/60
ks=["Sparse infill","Internal solid infill","Inner wall","Outer wall","Support","Support interface","Prime tower"]
print("z   g_all  min | "+" | ".join(ks))
for b in sorted(E): print(b,round(sum(E[b].values()),1),round(tm[b]),"|"," | ".join(str(round(E[b][k],1)) for k in ks))
t=collections.Counter(); [t.update(c) for c in E.values()]; print({k:round(v) for k,v in t.items()}, round(sum(t.values())))
