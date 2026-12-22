"""r5_bare.py IN OUT [passes=2] [extra bare_edge args]: PROVEN B1c scripts/qa/bare_edge.py --fix on the WHOLE model (every strip between a paint edge and the clay fold
gets its colour, cut along the fold), then the protected faces (designed eyes / brows / teeth: HANDOFF lesson 'never apply its labels blindly on eyes') get their old colour back."""
import sys, subprocess, numpy as np; from c5 import *
src,dst=sys.argv[1:3]; n=int(sys.argv[3]) if len(sys.argv)>3 else 2; ex=sys.argv[4:]; tmp=W5+"_bare_tmp.npz"; cur=src
for i in range(n):
    D=load(cur); D["l0"]=D["l"].copy(); save(tmp,D)
    r=subprocess.run([sys.executable,R+"/scripts/qa/bare_edge.py",tmp,W5+"_bare_tmp.json","--names",",".join(N),"--fix",dst]+ex,capture_output=True,text=True)
    print("pass",i,r.stdout.splitlines()[0][:120]," | ",[l for l in r.stdout.splitlines() if "repaired" in l or "nothing" in l])
    try: D=load(dst)
    except Exception: save(dst,{k:v for k,v in D.items() if k!="l0"}); break
    back=D["protect"]&(D["l"]!=D["l0"]); A=area(D["v"],D["f"]); ch=D["l"]!=D["l0"]; print("   changed %.2f mm2, given back on protect %.2f mm2"%(A[ch].sum(),A[back].sum())); D["l"][back]=D["l0"][back]; del D["l0"]; save(dst,D); cur=dst
print("open/nonmanifold",edges(D["f"]),"faces",len(D["f"]))
