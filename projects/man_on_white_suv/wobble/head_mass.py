"""head_mass.py : weight and balance point of the car man's head above a cut height, 3 walls (1.26 mm) + 10 % infill, on 0.5 mm cells.  Usage: head_mass.py [cut z ...]"""
import sys,numpy as np,trimesh
from scipy import ndimage as nd
d=np.load('projects/man_on_white_suv/ready/man/a0.npz'); v,f=d['v'],d['f']; h=.5
k=np.unique(f[(v[f][:,:,2].max(1)>78)].ravel()); 
t=trimesh.Trimesh(v,f,process=False); lo=np.array([-29,-18,78.]); n=((np.array([29,30,136.])-lo)/h).astype(int); S=np.zeros(n,bool)
xs=lo[0]+h*(np.arange(n[0])+.5); ys=lo[1]+h*(np.arange(n[1])+.5)
import cv2
for i in range(n[2]):
    z=lo[2]+h*(i+.5); s=t.section(plane_origin=[0,0,z],plane_normal=[0,0,1])
    if s is None: continue
    im=np.zeros((n[0],n[1]),np.uint8); P=[np.round(((e[:,[1,0]]-lo[[1,0]])/h-.5)*16).astype(np.int32).reshape(-1,1,2) for e in s.discrete]; cv2.fillPoly(im,P,1,shift=4); S[:,:,i]=im>0
np.savez_compressed('projects/man_on_white_suv/wobble/w/vox.npz',S=S,lo=lo,h=h)
E=nd.distance_transform_edt(S)*h; rho=np.where(S,np.where(E<=1.26,1.,.1),0)
for zc in [float(a) for a in sys.argv[1:]] or [84.5]:
    r=rho.copy(); r[:,:,:int((zc-lo[2])/h)]=0; YY=lo[1]+h*(np.arange(r.shape[1])+.5); ZZ=lo[2]+h*(np.arange(r.shape[2])+.5); r*=((ZZ[None,None,:]>np.interp(YY,[-5.2,-5.19,5,40],[82.6,85.6,92.5,92.5])[None,:,None])); m=r*h**3*1.24e-3; M=m.sum(); I=np.indices(r.shape); c=[(m*(lo[a]+h*(I[a]+.5))).sum()/M for a in range(3)]
    J=[(m*(((lo[b]+h*(I[b]+.5))-c[b])**2+((lo[e]+h*(I[e]+.5))-c[e])**2)).sum() for b,e in((1,2),(0,2),(0,1))]
    print('slanted cut, z over',zc,'head weight %.1f g'%M,'balance x %.2f y %.2f z %.2f'%tuple(c),'inertia g mm2',np.round(J))
