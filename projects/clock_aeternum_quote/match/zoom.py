import numpy as np,cv2,json,sys
p=np.array(json.load(open('cam0.json'))); A=cv2.imread('ref.jpg')
def proj(X,p=p):
    R=cv2.Rodrigues(p[:3])[0]; Y=X@R.T+p[3:6]; return np.c_[p[6]*Y[:,0]/Y[:,2]+375,p[6]*Y[:,1]/Y[:,2]+281.5]
x0,x1,y0,y1=map(float,sys.argv[1:5]); st=float(sys.argv[5]); out=sys.argv[6]; s=1700/(x1-x0); n=int((y1-y0)*s)
X,Y=np.meshgrid(np.linspace(x0,x1,1700),np.linspace(y1,y0,n)); m=proj(np.c_[X.ravel(),Y.ravel(),0*X.ravel()]).astype(np.float32).reshape(n,1700,2)
o=cv2.remap(A,m[...,0],m[...,1],cv2.INTER_CUBIC)
for v in np.arange(np.ceil(x0/st)*st,x1,st):
    i=int((v-x0)*s); o[:,i]=o[:,i]*.55+np.array([200,90,0])*.45; cv2.putText(o,'%.2f'%v,(i+2,12),0,.42,(0,120,0),1)
for v in np.arange(np.ceil(y0/st)*st,y1,st):
    i=min(n-1,int((y1-v)*s)); o[i]=o[i]*.55+np.array([200,90,0])*.45; cv2.putText(o,'%.2f'%v,(2,i-2),0,.42,(0,120,0),1)
cv2.imwrite(out,o)
