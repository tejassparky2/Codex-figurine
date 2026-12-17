"""head frame from the texture: eye whites+irises as seen from the front -> eye centres, mouth -> up, normal; look at the face straight"""
import numpy as np, json; from common import *; import cv2
from qa_az import render as RD
z=np.load(W+"b1.npz"); V=z["v"].astype(float); F=z["f"].astype(np.int64); c=V[F].mean(1); rgb=z["frgb"].astype(float); l=z["l"]
A=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2
def cen(m): return (c[m]*A[m][:,None]).sum(0)/A[m].sum()
dark=rgb.max(1)<95
e1=(np.linalg.norm(c-[-38.4,-32.6,102],axis=1)<5)&dark&(l!=0)|(np.linalg.norm(c-[-38.4,-32.6,102],axis=1)<4.2)&dark; e2=(np.linalg.norm(c-[-17.9,-22.9,109],axis=1)<3.6)&dark
p1,p2=cen(e1),cen(e2); m=(l==2)&(np.linalg.norm(c-[-17.4,-28.8,86.1],axis=1)<12); pm=cen(m); print("iris",p1.round(1),p2.round(1),"mouth",pm.round(1))
r=p2-p1; r/=np.linalg.norm(r); mid=(p1+p2)/2; u=mid-pm; u-=u@r*r; u/=np.linalg.norm(u); n=np.cross(r,u); print("right",r.round(3),"up",u.round(3),"out",n.round(3))
yaw=np.degrees(np.arctan2(n[0],-n[1])); el=np.degrees(np.arcsin(n[2])); print("yaw",yaw.round(1),"el",el.round(1))
