"""Ring time minus real pause time: old bridge (dead connection) and new bridge, with the app's own rules (FeedPlan.java)."""
import importlib.util as I, random, bisect, statistics as T, sys
def load(p,n):
    sp=I.spec_from_file_location(n,p); m=I.module_from_spec(sp); sp.loader.exec_module(m); m.log=lambda *_:None; return m
old=load('C:/Users/tejas/website/yourideas3d/tools/u1-bridge/u1_bridge.py','old'); new=load(sys.argv[1],'new')
S0=1_000_000.0
def run(m, mode, rnd):
    N,Z=300,rnd.randint(120,280); sp=rnd.uniform(.93,1.02); d=[rnd.uniform(.6,2.4) for _ in range(N+1)]
    at={};t=0
    for L in range(1,N+1): at[L]=round(t); t+=d[L]
    tot=round(t); real=[S0]; 
    for L in range(1,N+1): real.append(real[-1]+d[L]*60*sp*rnd.uniform(.93,1.07))
    begin={L:real[L-1] for L in range(1,N+1)}; P=begin[Z]; starts=[begin[L] for L in range(1,Z+1)]
    lay=lambda now: max(1,bisect.bisect_right(starts,now))
    now_=[0]
    def get(base,path,timeout=8):
        n=now_[0]; pz=n>=P
        if 'history' in path: return {"jobs":[{"filename":"x_PLA_1h.gcode","job_id":"1","status":"in_progress","start_time":S0}]}
        return {"status":{"print_stats":{"state":"paused" if pz else "printing","filename":"x_PLA_1h.gcode","print_duration":min(n,P)-S0,"info":{"current_layer":lay(n),"total_layer":N}},"pause_resume":{"is_paused":pz}}}
    m.get=get; m.gcode_times=lambda *a:(at,[Z],tot)
    st={"since":0,"done":[],"pending":[]}; feed=[]   # (time, status, layer, pauseAt)
    n=S0+rnd.uniform(0,300); last=None
    while n<P+900:
        now_[0]=n
        for e in m.step('b',st,n):
            if e["event"]=="paused": last=(n,"paused",e["layer"],n)
            elif e["event"]=="progress": last=(n,"printing",e["layer"],(e.get("nextPause") or {}).get("at",0)/1000)
            else: continue
            feed.append(last)
        if mode=='deaf': n+=301
        else:
            nx=n+(m.SOON_TICK if st.get("soon") else m.TICK) if mode=='new' else n+m.TICK
            if n<P<nx: nx=P+2
            if mode=='new' and st.get("soon"):
                i=bisect.bisect_right(starts,n)
                if i<len(starts) and starts[i]<nx: nx=starts[i]+2
            n=nx
    times=[f[0] for f in feed]; ring=None; alarm=None; t=S0+rnd.uniform(60,900)
    while True:
        i=bisect.bisect_right(times,t)-1
        if i>=0:
            _,status,L,a=feed[i]; stale=status=='printing' and t-feed[i][0]>600
            if stale: status,L=None,0
            pa=status=='paused' and abs(L-Z)<=3
            if not pa and L>0 and L<Z-3:
                if a<=t+120: a=t+120
            elif pa or a<=t+5: a=t+5
            alarm=a
        left=(alarm or t+9e9)-t; step_=min(900,max(60,left-600)) if left>600 else 60
        if alarm and alarm<=t+step_: ring=alarm; break
        t+=step_
    return ring-P
for nm,m,mode in(("old, connection dead (as now)",old,'deaf'),("old, connection working",old,'live'),("new",new,'new')):
    r=random.Random(5); x=sorted(run(m,mode,r)/60 for _ in range(400))
    print(f"{nm:32s} middle {T.median(x):+.1f} min | 5 % {x[20]:+.1f} | 95 % {x[380]:+.1f} | worst early {x[0]:+.1f} late {x[-1]:+.1f} | more than 2 min late {sum(v>2 for v in x)/4:.0f} %")
