from lash import *
M=Mesh("eyes/mom_b.npz"); W=View(M,(15.2,-16,117.5,8),12.,50); lab=np.where(W.ids>=0,M.L[np.clip(W.ids,0,None)],-1); r=np.radians(-4.6); c0=np.array([-.45,-5.3]); R=np.array([[np.cos(r),-np.sin(r)],[np.sin(r),np.cos(r)]])
for u in np.arange(2,11.6,.4):
    o=[]
    for s in (-1,1):
        w=np.arange(3,10,.02); p=c0+np.c_[np.full_like(w,s*u),w]@R.T; b=ndi.map_coordinates((lab==1).astype(float),[(W.hw-p[:,1])*W.ppm,(p[:,0]+W.hw)*W.ppm],order=0)>0; d=ndi.map_coordinates(W.d,[(W.hw-p[:,1])*W.ppm,(p[:,0]+W.hw)*W.ppm],order=1); b[w>9]=0; l,n=ndi.label(b); o.append([(round(w[l==k][0],2),round(w[l==k][-1],2),round(float(np.median(d[l==k])),1)) for k in range(1,n+1) if (l==k).sum()>4][:2])
    print(round(u,1),"L",o[0],"R",o[1])
