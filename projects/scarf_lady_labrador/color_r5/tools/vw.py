"""vw.py x,y,z,yaw,elev u,v : world point of grid offset (u,v) in a retouch.py view (to re-centre a look)."""
import sys, numpy as np; sys.path[:0]=["C:/Users/tejas/Documents/figurines","C:/Users/tejas/Documents/figurines/scripts"]
from qa_az import render as RD
x,y,z,yaw,el=map(float,sys.argv[1].split(",")); u,v=map(float,sys.argv[2].split(",")); d=np.array(RD.view_dir(yaw,el),float); d/=np.linalg.norm(d)
up=np.array([0,0,1.]); r=np.cross(d,up); r/=np.linalg.norm(r); w=np.cross(r,d); c=np.array([x,y,z])
for s in (1,-1): print("right sign",s,",".join("%.2f"%t for t in c+s*u*r+v*w))
