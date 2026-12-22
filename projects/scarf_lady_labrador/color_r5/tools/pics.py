"""pics.py OUT.jpg MESH.npz [--fast] [--noclay] [--size WxH] name:yaw:box ... : lit quick_render pictures, grey CLAY beside PAINT for every shot (owner pictures: no --fast)."""
import sys, subprocess, os, cv2, numpy as np, tempfile
R="C:/Users/tejas/Documents/figurines"; P="C:/Users/tejas/.venvs/e3d/Scripts/python.exe"; a=sys.argv[1:]; fast="--fast" in a; nc="--noclay" in a
size="800x800"
if "--size" in a: size=a[a.index("--size")+1]; a.remove("--size"); a.remove(size)
a=[x for x in a if x not in("--fast","--noclay")]; out,mesh,shots=a[0],a[1],a[2:]; t=tempfile.mkdtemp(); rows=[]
for clay in ([] if nc else [1])+[0]:
    c=[P,R+"/scripts/quick_render.py",t+"/"+("c" if clay else "p"),mesh,"--pal",R+"/projects/scarf_lady_labrador/JOB.yaml","--size",size]+sum([["--shot",s] for s in shots],[])+(["--clay"] if clay else [])+(["--fast"] if fast else [])
    subprocess.run(c,check=True,stdout=subprocess.DEVNULL)
ims=[]
for s in shots:
    n=s.split(":")[0]; r=[cv2.imread(t+"/"+k+"_"+n+".png") for k in (("p",) if nc else ("c","p"))]; r=np.hstack(r); cv2.putText(r,n,(8,24),0,.7,(0,0,255),2); ims.append(r)
k=2 if (len(ims)>2 and not nc) or (nc and len(ims)>3) else 1
if nc: k=min(4,len(ims))
while len(ims)%k: ims.append(np.full_like(ims[0],255))
cv2.imwrite(out,np.vstack([np.hstack(ims[i:i+k]) for i in range(0,len(ims),k)]),[1,90]); print(out)
