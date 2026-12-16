"""SAM 2.1 vs SAM 3 on the SAME views, in 2D, against the accepted labels seen through the face-id buffer.
oracle naming = every mask takes its majority accepted colour (best case for unnamed masks); smallest mask wins per pixel."""
import numpy as np, sys, json
W="C:/Users/tejas/Documents/figurines/projects/_partmap/"+sys.argv[1]+"/"; views=sys.argv[2].split(","); tags=sys.argv[3].split(",")
t=np.load(W+"truth.npz"); truth=t["truth"].astype(int); ok=t["ok"]
tot={}
for v in views:
    ids=np.load(W+f"views/{v}_ids.npy")[::2,::2]; fg=ids>=0; T=np.where(fg,truth[np.maximum(ids,0)],-1); fg&=ok[np.maximum(ids,0)]
    for tag in tags:
        z=np.load(W+f"views/{v}_{tag}.npz"); sh=tuple(z["shape"]); M=np.unpackbits(z["bits"],axis=1)[:,:sh[0]*sh[1]].reshape(-1,*sh).astype(bool)
        order=np.argsort(-M.sum((1,2)))                                  # big first, small painted over
        for mode in ("oracle","names"):
            if mode=="names" and (z["label"]<0).all(): continue
            P=np.full(T.shape,-1)
            for i in order:
                m=M[i]&fg
                if not m.any(): continue
                lab=int(np.bincount(T[m],minlength=8).argmax()) if mode=="oracle" else int(z["label"][i])
                P[M[i]]=lab
            cov=(P>=0)&fg; d=tot.setdefault((tag,mode),[0,0,0,0]); d[0]+=fg.sum(); d[1]+=cov.sum(); d[2]+=((P==T)&cov).sum(); d[3]+=len(M)
for (tag,mode),d in tot.items():
    print(f"{tag:6s} {mode:6s}: masks/view {d[3]/len(views):.0f}, covered {100*d[1]/d[0]:.1f} % of the figure pixels, right where covered {100*d[2]/max(d[1],1):.1f} %, right of all figure pixels {100*d[2]/d[0]:.1f} %")
