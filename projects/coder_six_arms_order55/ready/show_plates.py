"""show_plates.py OUT.jpg : every plate from above (true size, 0,0 = plate middle), colours as printed; a quick look before slicing"""
import sys, glob, numpy as np, cv2; sys.path.insert(0,'scripts')
HEX=dict(black='#1b1b1d',white='#ffffff',red='#BB1D11',green='#0F7A4A',blue='#1E8FD8',yellow='#FFCC33',pink='#F1B3C0',jeans='#01387B'); J='projects/coder_six_arms_order55/ready/p/'; S=14; im=[]
for p in 'abcd':
    W=[]; fs=sorted(glob.glob(J+p+'_*.npz')); V=np.vstack([np.load(f)['v'] for f in fs]); lo,hi=V.min(0)-2,V.max(0)+2; s=S if p!='a' else 6; H=np.full((int((hi[1]-lo[1])*s),int((hi[0]-lo[0])*s)),-1.,np.float32); C=np.full(H.shape+(3,),235,np.uint8)
    for f in fs:
        z=np.load(f); v,t=z['v'],z['f']; T=v[t]; n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); T=T[n[:,2]>1e-6]; n=n[n[:,2]>1e-6]; k=n[:,2]/np.linalg.norm(n,axis=1); c=np.array([int(HEX[f.split('_')[-1][:-4]][i:i+2],16) for i in (5,3,1)],float); o=np.argsort(T[:,:,2].mean(1))
        for q,kk in zip(T[o],k[o]):
            P=np.round([(q[:,0]-lo[0])*s,(hi[1]-q[:,1])*s]).T.astype(np.int32); x0,y0=np.maximum(P.min(0),0); x1,y1=P.max(0)+1; m=np.zeros((y1-y0,x1-x0),np.uint8); cv2.fillConvexPoly(m,P-[x0,y0],1); a=slice(y0,y1),slice(x0,x1); h=q[:,2].max(); w=(m>0)&(H[a]<h); H[a][w]=h; C[a][w]=c*(.55+.45*kk)
    im.append(C)
h=max(i.shape[0] for i in im); cv2.imwrite(sys.argv[1],np.hstack([cv2.copyMakeBorder(i,0,h-i.shape[0],0,20,cv2.BORDER_CONSTANT,value=(255,255,255)) for i in im]))
