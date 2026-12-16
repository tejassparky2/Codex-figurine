import sys, numpy as np; sys.path[:0]=["../../../../../scripts"]; import fragile_gate as fg
from pathlib import Path
U=Path("m_saint/slice"); z=np.load("m_saint.npz"); V=z["v"].astype(float); F=z["f"]; conv=fg.gcode_to_model(U,V)
P=[]
for t,zc,p in fg.parse_gcode(U/"plate_1.gcode"):
    if t.lower().startswith("support"):
        q=np.array(p[1:])[:,:2]
        for i in range(len(q)-1):
            k=max(2,int(np.hypot(*(q[i+1]-q[i]))/.2)+1); P.append(conv(np.c_[np.linspace(q[i],q[i+1],k),np.full(k,zc)]))
P=np.vstack(P); print("support pts",len(P),P.min(0).round(1),P.max(0).round(1))
b=(P[:,0]>12)&(P[:,0]<42)&(P[:,2]<26); P=P[b]
# densely sampled saint surface -> deepest (max y) material per 0.2 mm column of the x-z view from behind
T=V[F]; m=(T[:,:,0].max(1)>11)&(T[:,:,0].min(1)<43)&(T[:,:,2].min(1)<27); T=T[m]; r=np.random.default_rng(0).random((len(T),40,2)); s=r.sum(2)>1; r[s]=1-r[s]
S=(T[:,None,0]+r[...,:1]*(T[:,None,1]-T[:,None,0])+r[...,1:]*(T[:,None,2]-T[:,None,0])).reshape(-1,3); g=np.full((200,200),-99.); np.maximum.at(g,(((S[:,0]-8)/.2).astype(int).clip(0,199),(S[:,2]/.2).astype(int).clip(0,199)),S[:,1])
mx=g[((P[:,0]-8)/.2).astype(int).clip(0,199),(P[:,2]/.2).astype(int).clip(0,199)]; hid=P[:,1]<mx-.25
print("support points round the hem tip",len(P),"| with saint material behind them (cannot be pulled straight back):",int(hid.sum()))
if hid.any(): q=P[hid]; print(q.min(0).round(1),q.max(0).round(1)); import collections; print(collections.Counter(map(tuple,np.floor(q/3).astype(int)*3)).most_common(8)); print("depth behind",np.percentile((mx-P[:,1])[hid],[50,90,100]).round(2))
