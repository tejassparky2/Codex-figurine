"""world <-> head frame (x right, -y out of the face, z up, origin between the eyes).  hf.py to|back IN OUT"""
import sys, numpy as np; from common import *
o=np.array([-27.5,-27.7,105.1]); r=np.array([.858,.402,.319]); u=np.array([-.387,.100,.916]); r/=np.linalg.norm(r); u-=u@r*r; u/=np.linalg.norm(u); n=np.cross(r,u); M=np.stack([r,-n,u])
if __name__=="__main__":
    z=np.load(sys.argv[2]); D={k:z[k] for k in z.files}; v=D["v"].astype(float); D["v"]=((v-o)@M.T if sys.argv[1]=="to" else v@M+o).astype(np.float64); np.savez(sys.argv[3],**D)
