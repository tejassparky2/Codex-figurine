import numpy as np, sys
tag=sys.argv[1]; tot=[]
for j in ["birthday_dad_three_men","family_four_heart","martial_girl_kick","beach_couple_wave"]:
    try: z=np.load(f"projects/_partmap/orders/exp/{j}_{tag}_diff.npz")
    except Exception as e: print(j,"missing"); continue
    V,F=z["v"],z["f"].astype(np.int64); p,t=z["pred"].astype(int),z["truth"].astype(int)
    if j=="martial_girl_kick": p=np.where(p==3,1,p); t=np.where(t==3,1,t)
    A=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2; C=V[F].mean(1); H=V[:,2].max()
    bad=(p!=t)&(t>=0); body=C[:,2]<0.70*H
    r=(100*A[bad].sum()/A[t>=0].sum(), A[bad].sum(), A[bad&body].sum(), A[bad&~body].sum()); tot.append(r)
    print(f"{tag:12s} {j:24s} differs {r[0]:5.2f} %  {r[1]:6.0f} mm2  (body {r[2]:5.0f}, head zone {r[3]:5.0f})")
print(f"{tag:12s} MEAN differs {np.mean([x[0] for x in tot]):.2f} %   body total {sum(x[2] for x in tot):.0f} mm2   head-zone total {sum(x[3] for x in tot):.0f} mm2")
