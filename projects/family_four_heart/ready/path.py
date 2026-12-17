"""full assembly path: overlap of the moving part at each distance.  path.py DIR"""
import sys, json, numpy as np, manifold3d as m3
D=sys.argv[1]+"/"; J=json.load(open(sys.argv[2])); M={n:m3.Manifold(m3.Mesh(np.asarray(z["v"],np.float32,order="C"),np.asarray(z["f"],np.uint32,order="C"))) for n,z in ((n,np.load(D+n+".npz")) for n in ("boy","dad","mom","girl"))}
def run(a,b,d): return [round(abs((a^b.translate((np.array(d)*s).tolist())).volume()),2) for s in (.3,.7,1.2,2,3,5,8,12,18,26)]
rng=np.random.default_rng(1)
for k in ("boy|dad","dad|mom","mom|girl"):
    a,b=k.split("|"); d0=np.array(J[k]["slide_best_dir"]); best=(max(run(M[a],M[b],d0)),d0)
    for t in range(24):
        d=d0+rng.normal(0,.45,3); d/=np.linalg.norm(d); r=max(run(M[a],M[b],d))
        if r<best[0]: best=(r,d)
        if best[0]<.3: break
    print(k,"move",b,"along",best[1].round(2),"overlap on the way",run(M[a],M[b],best[1]),flush=True)
