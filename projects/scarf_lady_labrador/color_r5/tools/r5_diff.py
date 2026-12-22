"""r5_diff.py BEFORE.npz AFTER.npz OUT.jpg [top=24] [cell=4] [--fast]: where did the paint change?  Biggest changed spots, each drawn clay | before | after
(camera on the spot's own normal) so every automatic change is LOOKED at before it is kept."""
import sys, subprocess, tempfile, cv2, numpy as np; from c5 import *; from scipy.spatial import cKDTree
a=[x for x in sys.argv[1:] if x!="--fast"]; fast="--fast" in sys.argv; A0=load(a[0]); B=load(a[1]); top=int(a[3]) if len(a)>3 else 24; cell=float(a[4]) if len(a)>4 else 4.
C0=A0["v"][A0["f"]].mean(1); C=B["v"][B["f"]].mean(1); _,i=cKDTree(C0).query(C,workers=-1); ch=A0["l"][i]!=B["l"]; A=area(B["v"],B["f"]); print("changed %.1f mm2"%A[ch].sum())
Nn=np.cross(B["v"][B["f"][:,1]]-B["v"][B["f"][:,0]],B["v"][B["f"][:,2]]-B["v"][B["f"][:,0]])
key=np.floor(C[ch]/cell).astype(int); u,inv=np.unique(key,axis=0,return_inverse=True); inv=inv.ravel(); ar=np.bincount(inv,A[ch]); order=np.argsort(ar)[::-1][:top]; shots=[]
for r,k in enumerate(order):
    m=inv==k; c=(C[ch][m]*A[ch][m,None]).sum(0)/A[ch][m].sum(); n=Nn[ch][m].sum(0); yaw=np.degrees(np.arctan2(n[0],-n[1])); h=cell*.9
    shots.append("s%02d_%.1fmm2_at_%.0f_%.0f_%.0f:%.0f:%.1f,%.1f,%.1f,%.1f,%.1f,%.1f"%(r,ar[k],c[0],c[1],c[2],yaw,c[0]-h,c[0]+h,c[1]-h,c[1]+h,c[2]-h,c[2]+h))
t=tempfile.mkdtemp(); P=sys.executable; base=[P,R+"/scripts/quick_render.py"]; tail=["--pal",J+"/JOB.yaml","--size","420x420"]+sum([["--shot",s] for s in shots],[])+(["--fast"] if fast else [])
subprocess.run(base+[t+"/c",a[1]]+tail+["--clay"],check=True,stdout=subprocess.DEVNULL); subprocess.run(base+[t+"/a",a[0]]+tail,check=True,stdout=subprocess.DEVNULL); subprocess.run(base+[t+"/b",a[1]]+tail,check=True,stdout=subprocess.DEVNULL)
rows=[]
for s in shots:
    n=s.split(":")[0]; r=np.hstack([cv2.imread(t+"/%s_%s.png"%(k,n)) for k in "cab"]); cv2.putText(r,n,(6,16),0,.45,(0,0,255),1); rows.append(r)
while len(rows)%2: rows.append(np.full_like(rows[0],255))
cv2.imwrite(a[2],np.vstack([np.hstack(rows[i:i+2]) for i in range(0,len(rows),2)]),[1,88]); print(a[2])
