"""which people can stay in one piece?  Every connected group x turn x tilt -> fewest stops with 4 heads (pause_plan).
usage: s2_groups.py IN.npz P.npy [merge from=to ...]   e.g. blue=black"""
import sys; sys.path.insert(0,"scripts")
import numpy as np, pause_plan as pp, itertools
z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); l=z["l"].astype(int).copy(); P=np.load(sys.argv[2])
N=["skin","black","white","brown","orange","red","blue","beige","denim","grey","pink"]
for m in sys.argv[3:]: a,b=m.split("="); l[l==N.index(a)]=N.index(b)
PN="BDMG"; G=["BDMG","BDM","DMG","BD","DM","MG","B","D","M","G"]
fz=V[F]; A=pp.face_area(V,F)
def ranges(m,R):
    """height range per colour with gaps, specks under .02 % dropped like slot_ranges' core? no: full range, crumbs < .15 mm2 ignored"""
    h=(fz[m]@R); h-=h.min(); lo,hi=h.min(1),h.max(1); out={}
    for k in np.unique(l[m]):
        s=l[m]==k
        if A[m][s].sum()<.5: continue
        o=np.argsort(lo[s]); a,b=lo[s][o],np.maximum.accumulate(hi[s][o]); g=np.flatnonzero(a[1:]>b[:-1]+1.); out[int(k)]=dict(z=[a[0],b[-1]],gaps=[[b[i],a[i+1]] for i in g])
    return out
T=[0]+[-t for t in (15,25,35,45,55)]; Y=range(-180,180,15)
for g in G:
    m=np.isin(P,[PN.index(q) for q in g]); best=[]; low=99
    for t in T:
        for yw in (Y if t else [0]):
            a,b=np.radians(yw),np.radians(t); u=np.array([0,np.sin(b),np.cos(b)]); Rz=np.array([[np.cos(a),np.sin(a),0],[-np.sin(a),np.cos(a),0],[0,0,1]]); d=Rz@u   # height direction: v@Rz turned, then tilted
            r=ranges(m,d); seg=pp.segments_of(r,1.0); ev=sorted({s[0] for s in seg}); n=max(len({k for lo,hi,k in seg if lo-.3<=q<=hi+.3}) for q in ev); low=min(low,n)
            p=pp.assign_heads_min_pauses(r,4,.3,1.0,node_cap=20000)
            if p is not None: best.append((pp.count_stops(p)[0],abs(t-0),yw,t))
    best.sort(); print("%-5s fewest colours at the worst height %d | plans %d | best (stops, turn, tilt): %s"%(g,low,len(best),[(s,y,t) for s,_,y,t in best[:6]]),"| upright:",[s for s,_,y,t in best if t==0],"| -45 turn 0:",[s for s,_,y,t in best if t==-45 and y==0],flush=True)
