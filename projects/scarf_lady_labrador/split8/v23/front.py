"""front.py OUT.png MESH x0,x1,z0,z1 [ppm] : exact front view (yaw 0, no perspective) of clay | paint with a mm ruler; also saves face id + 3D point per pixel (OUT.npz)"""
import sys, numpy as np, cv2; sys.path[:0]=['.','scripts']; from qa_az import render as RD
PAL=np.array([[230,186,168],[48,48,54],[255,255,255],[1,56,155],[255,204,51],[140,151,157],[215,202,171],[241,179,192]],float)
out,m,b=sys.argv[1:4]; ppm=int(sys.argv[4]) if len(sys.argv)>4 else 60; x0,x1,z0,z1=map(float,b.split(','))
z=np.load(m); V,F,L=z['v'].astype(float),z['f'],z['l']; R=RD.EmbreeIds(V,F); N=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); N/=np.linalg.norm(N,axis=1)[:,None]+1e-12
w,h=int((x1-x0)*ppm),int((z1-z0)*ppm); X,Z=np.meshgrid(x0+(np.arange(w)+.5)/ppm,z1-(np.arange(h)+.5)/ppm); o=np.stack([X,np.full_like(X,-200),Z],-1); d=np.array([0,1.,0])
i,t=R.cast(o.reshape(-1,3),np.broadcast_to(d,(w*h,3)).copy()); i=i.reshape(h,w); t=np.asarray(t).reshape(h,w); ok=i>=0; t=np.where(ok,t,0); P=o+t[...,None]*d
sh=np.clip(-N[i]@d,0,1)*.55+.45; pt=np.full((h,w,3),255.); pt[ok]=(PAL[L[i]]*sh[...,None])[ok]
lt=np.array([-.45,-.6,.66]); cl=np.full((h,w,3),255.); cl[ok]=(230*(np.clip(N[i]@lt,0,1)*.8+.15)[...,None]*np.ones(3))[ok]
ims=[]
for im in (cl,pt):
    im=np.clip(im,0,255).astype('u1')[...,::-1].copy()
    for q in range(int(np.ceil(x0)),int(x1)+1): c=int((q-x0)*ppm); cv2.line(im,(c,0),(c,14 if q%5==0 else 7),(0,0,255),2); cv2.putText(im,str(q),(c+3,26),0,.45,(0,0,255),1)
    for q in range(int(np.ceil(z0)),int(z1)+1): c=int((z1-q)*ppm); cv2.line(im,(0,c),(14 if q%5==0 else 7,c),(0,0,255),2); cv2.putText(im,str(q),(16,c+5),0,.45,(0,0,255),1)
    ims.append(im)
cv2.imwrite(out,np.hstack(ims)); np.savez(out+'.npz',P=P.astype('f4'),i=i.astype('i4'),b=np.array([x0,x1,z0,z1,ppm]))
