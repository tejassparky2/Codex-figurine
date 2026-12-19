"""raised hand from 8 sides.  hv.py mesh.npz out.jpg"""
import sys,numpy as np
R="C:/Users/tejas/Documents/figurines"; sys.path[:0]=[R+"/projects/saint_serpent_throne/color_v3/work/tools",R+"/projects/saint_serpent_throne/color_v3/work"]
import rv
z=np.load(sys.argv[1]); v=z["v"].astype(float); f=z["f"].astype(np.int64); c=v[f].mean(1); k=(c[:,2]>100)&(abs(c[:,0]-6)<22)&(c[:,0]>-9); f=f[k]
L=rv.Look(v,f,np.zeros(len(f),int),["#C8C8C8"]); C=np.array([6,4,124.]) if len(sys.argv)<4 else np.array(eval(sys.argv[3]),float)
o=[rv.label(L.shot(C,17,y,e,620,mode="lit")[0],"yaw %d el %d"%(y,e)) for y,e in ((90,0),(135,0),(160,0),(180,0),(200,0),(225,0),(270,0),(180,60))]
rv.grid(o,4).convert("RGB").save(sys.argv[2],quality=90)
