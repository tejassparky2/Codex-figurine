"""zlist.py bare.json MESH OUT.jpg FIRST N : one zoom panel (paint|clay) per bare_edge finding, seen along the clay's own outward direction there."""
import json, subprocess, sys; import numpy as np
j=json.load(open(sys.argv[1])); fs=j.get('findings') or j.get('strips') or j; fs=fs if isinstance(fs,list) else j['list']; a,n=int(sys.argv[4]),int(sys.argv[5]); z=np.load(sys.argv[2]); V,F=z['v'].astype(float),z['f']; T=V[F]; N=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); C=T.mean(1); out=[]
for i,f in enumerate(fs[a:a+n],a):
    p=np.array(f.get('at') or f['centre'],float); q=np.linalg.norm(C-p,axis=1)<1.2; d=N[q].sum(0); d/=np.linalg.norm(d)+1e-9; yaw=np.degrees(np.arctan2(d[0],-d[1])); el=np.degrees(np.arcsin(np.clip(d[2],-1,1))); print(i,f.get('kind'),[f.get(k) for k in ('have','should','from','to','x','y') if k in f],p.round(1).tolist(),'yaw %.0f el %.0f'%(yaw,el)); out.append(f'n{i}:{-yaw*-1:.0f},{np.clip(el,-60,60):.0f}:{p[0]:.2f},{p[1]:.2f},{p[2]:.2f}:3')
subprocess.run([sys.executable,'projects/scarf_lady_labrador/split8/zoom.py',sys.argv[3],sys.argv[2],*out],stderr=subprocess.DEVNULL)
