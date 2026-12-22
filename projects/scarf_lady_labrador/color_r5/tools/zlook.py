"""zlook.py MESH OUT.jpg x,y,z,yaw,elev,half u0,u1,v0,v1 [...] : retouch.py look at 2400 px, cropped to grid windows (clay over paint) for tracing outlines."""
import sys, subprocess, cv2, numpy as np, tempfile, os
R="C:/Users/tejas/Documents/figurines"; t=tempfile.mkdtemp()+"/l.png"; v=sys.argv[3]; hw=float(v.split(",")[-1]); px=2400
subprocess.run([sys.executable,R+"/scripts/auto/retouch.py","look",sys.argv[1],t,"--pal","#E6BAA8,#1C1C20,#F4F4F2,#01387B,#FFCC33,#8C979D,#D7CAAB,#F1B3C0","--view","v="+v,"--px",str(px)],check=True)
im=cv2.imread(t); rows=[]
for w in sys.argv[4:]:
    u0,u1,v0,v1=map(float,w.split(",")); i0,i1=int((u0+hw)/(2*hw)*px),int((u1+hw)/(2*hw)*px); j0,j1=int((hw-v1)/(2*hw)*px),int((hw-v0)/(2*hw)*px)
    rows.append(np.hstack([im[j0:j1,i0:i1],im[j0:j1,px+i0:px+i1]]))
h=max(r.shape[1] for r in rows); rows=[np.pad(r,((0,0),(0,h-r.shape[1]),(0,0)),constant_values=255) for r in rows]; cv2.imwrite(sys.argv[2],np.vstack(rows),[1,92])
