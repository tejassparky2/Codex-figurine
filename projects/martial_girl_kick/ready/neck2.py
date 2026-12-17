"""smallest cut through each limb, the search held near its axis (necks.py drifted off the neck into the chin). neck2.py NPZ"""
import sys,json; A=sys.argv; src=open(A[0].replace("neck2","necks")).read().split("def small(")[0]; sys.argv=["x",A[1]]; exec(src)
def walk(name,p,ax,rng,cone=30,drift=9):
    ax=np.array(ax,float)/np.linalg.norm(ax); p=np.array(p,float); best=None; rg=np.random.default_rng(0)
    N=[ax]+[v/np.linalg.norm(v) for v in ax+rg.normal(size=(60,3))*.35]; N=[n for n in N if n@ax>np.cos(np.radians(cone))]
    for t in np.arange(*rng,1.5):
        r=sec(p+ax*t,ax); 
        if not r or np.linalg.norm(r[3]-(p+ax*t))>drift: continue
        for n in N:
            q=sec(r[3],n)
            if q and np.linalg.norm(q[3]-(p+ax*t))<drift and (best is None or q[0]<best[0]): best=(*q,t,n)
    if not best: print(name,"none"); return
    print(f"{name}: {best[0]:.0f} mm2, {best[1]:.1f} x {best[2]:.1f} mm at {best[3].round(1).tolist()} t {best[4]:.1f} axis {best[5].round(2).tolist()}"); return best
V=z["v"]; L=z["l"]; C=V[z["f"]].mean(1); k=C[(L==0)&(np.abs(C-[-15,-12,78]).max(1)<14)]
print("skin near the neck: from",k.min(0).round(1),"to",k.max(0).round(1))
for r in range(-18,16,3):
    ax=np.array([-.388,.1,.916]); p=np.array([-20.97,-17.3,82.95])+ax*r; q=sec(p,ax); print(r,p.round(1),None if not q else (round(q[0]),round(q[1],1),round(q[2],1),q[3].round(1).tolist()))
walk("floor wrist",[-36,2.4,22],[0,0,1],(-8,14)); walk("raised wrist",[5.6,9.5,126],[.2,0,1],(-12,8)); walk("raised ankle",[78,8,136],[.58,-.2,.7],(-8,10)); walk("standing ankle",[66,14,16],[.1,0,1],(-4,10))
