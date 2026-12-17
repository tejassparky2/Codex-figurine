"""camera of the reference picture from the hour marks: dial = plane z 0, unit = dial tick radius (mid of the hour marks)"""
import numpy as np, cv2, json; from scipy.optimize import least_squares
S=750/2212.
P={12:(978,200),1:(1299,265),2:(1565,520),3:(1656,879),4:(1578,1248),5:(1322,1537),7:(683,1521),8:(447,1240),9:(369,906),10:(448,574),11:(676,312)}
a=np.array([np.radians(90-30*h) for h in P]); W=np.c_[np.cos(a),np.sin(a),np.zeros(len(a))]; I=np.array(list(P.values()),float)*S
def proj(p,X):
    R=cv2.Rodrigues(p[:3])[0]; Y=X@R.T+[p[3],p[4],p[5]]; return np.c_[p[6]*Y[:,0]/Y[:,2]+375,p[6]*Y[:,1]/Y[:,2]+281.5]
best=None
for f in (600,1000,1500,2500,5000):
    g=lambda q:(proj(np.r_[q,f],W)-I).ravel(); r=least_squares(g,[np.pi,.2,0,-.2,.1,f/220.]); print(f,np.sqrt(np.mean(r.fun**2)).round(3),r.x.round(3))
    R=cv2.Rodrigues(r.x[:3])[0]; print('  normal in camera',R[:,2].round(3),'up',R[:,1].round(3)); 
    if best is None or r.cost<best[0]-1e-3: best=(r.cost,np.r_[r.x,f])
json.dump(best[1].tolist(),open('cam0.json','w')); print(best[1][-1]); p=best[1]
A=cv2.imread('ref.jpg'); 
def rect(z,h,n,out):
    g=np.linspace(-h,h,n); X,Y=np.meshgrid(g,-g); m=proj(p,np.c_[X.ravel(),Y.ravel(),np.full(X.size,z)]).astype(np.float32).reshape(n,n,2)
    o=cv2.remap(A,m[...,0],m[...,1],cv2.INTER_CUBIC,borderValue=(90,90,90))
    for k in np.arange(-int(h*10)/10,h,.1):
        i=int((k+h)/(2*h)*n); c=(0,160,0) if abs(round(k*10)%5) else (255,0,0); o[:,i]=o[:,i]*.6+np.array(c)*.4; j=int((h-k)/(2*h)*n); o[j]=o[j]*.6+np.array(c)*.4
    cv2.imwrite(out,o)
rect(0,1.15,1800,'dial.png'); rect(0,1.75,1800,'bez0.png')
