"""part_woman.py : inside the one solid Tripo body, which part is HER BODY and which is HER HAIR (hidden, nobody modelled it).  For every height the dress | hair border left and right is read off the paint and closed behind with an arc
(back of the dress), then the voxels are split.  -> heads/w/woman_vox.npz  (B body, W all, origin, step)"""
import numpy as np, trimesh, cv2
from scipy.ndimage import label, gaussian_filter1d, median_filter
J='projects/couple_remote_bag/'; z=np.load(J+'heads/w/woman.npz'); v,f,l=z['v'],z['f'],z['l']; m=trimesh.Trimesh(v,f,process=False); R=.25; lo=np.array([-56.,-25.,40.]); hi=np.array([6.,23.,96.]); N=np.ceil((hi-lo)/R).astype(int); zs=lo[2]+R*(np.arange(N[2])+.5); sub=4
W=np.zeros((N[2],N[1],N[0]),bool); jun=np.full((N[2],4),np.nan); segs=[]
S=trimesh.intersections.mesh_plane
c=v[f].mean(1); hairf=(l==1)&(c[:,1]>-6)&(c[:,0]>-43)      # black that is hair (not phone)
def px(p): return ((p-lo[:2])/R*sub).round().astype(np.int32)
for i,h in enumerate(zs):
    seg,fi=S(m,[0,0,1.],[0,0,h],return_faces=True); im=np.zeros((N[1]*sub,N[0]*sub),np.uint8); s=seg[:,:,:2]
    # closed outlines from the segments: even-odd fill by horizontal crossings
    a,b=s[:,0],s[:,1]; ys=(np.arange(N[1])+.5)*R+lo[1]; cross=[[] for _ in ys]; y0,y1=np.minimum(a[:,1],b[:,1]),np.maximum(a[:,1],b[:,1]); k0=np.ceil((y0-lo[1])/R-.5).astype(int); k1=np.floor((y1-lo[1])/R-.5).astype(int)
    for q in np.flatnonzero(k1>=k0):
        for k in range(max(k0[q],0),min(k1[q],N[1]-1)+1):
            t=(ys[k]-a[q,1])/(b[q,1]-a[q,1]+1e-12); cross[k].append(a[q,0]+t*(b[q,0]-a[q,0]))
    for k,xx in enumerate(cross):
        xx=np.sort(xx)
        for u in range(0,len(xx)-1,2): W[i,k,int(np.ceil((xx[u]-lo[0])/R-.5)):int(np.floor((xx[u+1]-lo[0])/R-.5))+1]=True
    H=hairf[fi]; ends=np.round(s.reshape(-1,2),4); u,inv=np.unique(ends,axis=0,return_inverse=True); inv=inv.reshape(-1,2); hv=np.zeros(len(u),bool); bv=np.zeros(len(u),bool); hv[inv[H].ravel()]=1; bv[inv[~H].ravel()]=1; p=u[hv&bv]; p=p[(p[:,0]>-44)&(p[:,1]>-6)]
    if len(p)>1: jun[i]=[*p[p[:,0].argmin()],*p[p[:,0].argmax()]]
np.savez_compressed(J+'heads/w/woman_vox.npz',W=W,lo=lo,R=R,zs=zs,jun=jun); print('voxels',W.sum()*R**3/1000,'cm3')
for i in range(0,len(zs),8): print(zs[i].round(1),jun[i].round(1))
