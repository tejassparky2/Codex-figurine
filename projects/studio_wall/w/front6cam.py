"""Camera of photo6 (sharp, nearly frontal).  Wall places are taken from hc_cam.py's fit (same wall): Y middle 484 / 669, scale 1.076."""
import json,numpy as np,cv2
from scipy.optimize import least_squares
import sys; sys.path.insert(0,'projects/studio_wall/w'); k=1.076; YX,YY,LE=484.,669.,np.radians(.5); Yp=np.array([[-56,-168],[29,-168],[-173,138],[175,168],[-144,168]],float); Yq=np.array([[413.8,949.4],[487.7,949.7],[313.2,689.1],[597.6,689.1],[336.3,667.8]])
P3=np.array([[1317,14],[320,111],[411,111],[411,196],[320,196]],float)*k; P2=np.array([[1111,404],[333.7,375],[421.8,380],[421,458],[337,448]]); top=np.array([(120,252),(210,263),(300,278),(390,291),(480,305),(570,320),(660,334),(750,349),(840,362),(930,376)],float); right=np.array([(1114,490),(1116,560),(1119,700),(1121,770),(1123,840),(1126,910),(1128,980),(1131,1050),(1134,1120),(1140,1260),(1143,1330)],float); left=np.array([(11,910),(13,1040),(14,1170),(14,1690)],float)
def pr(q,X,Y,o=0.): R=cv2.Rodrigues(q[:3])[0]; X,Y=np.broadcast_arrays(np.asarray(X,float),np.asarray(Y,float)); c=R@np.stack([X-650,Y-600,-np.broadcast_to(np.asarray(o,float),X.shape)])+q[3:6,None]; return np.stack([q[6]*c[0]/c[2]+750,q[6]*c[1]/c[2]+1000],-1)
def line(q,a,b,P): p=pr(q,[a[0],b[0]],[a[1],b[1]]); d=p[1]-p[0]; d/=np.hypot(*d); return (P[:,0]-p[0,0])*d[1]-(P[:,1]-p[0,1])*d[0]
Yw=lambda q:(q[7]+Yp[:,0]*np.cos(LE)+Yp[:,1]*np.sin(LE),q[8]-(Yp[:,1]*np.cos(LE)-Yp[:,0]*np.sin(LE)))
W=1317*k; parts=lambda q:(pr(q,*P3.T)-P2,pr(q,*Yw(q),32.)-Yq,np.r_[line(q,(200,0),(W,0),top),line(q,(W,50),(W,1200),right),line(q,(0,300),(0,1600),left)])
def res(q): a,b,c=parts(q); return np.r_[a.ravel(),b.ravel()*1.5,c,(q[6]-1100)/80,(q[7]-YX)/12,(q[8]-YY)/12]
def fit():
    best=None
    for f in(1000,1200):
        X=np.r_[np.c_[P3-[650,600],np.zeros(5)],np.c_[YX+Yp[:,0]-650,YY-Yp[:,1]-600,np.full(5,-32.)]].astype(np.float64); U=np.r_[P2,Yq].astype(np.float64); ok,r,t=cv2.solvePnP(X,U,np.array([[f,0,750],[0,f,1000],[0,0,1.]]),None)
        s=least_squares(res,np.r_[r.ravel(),t.ravel(),f,YX,YY],x_scale=[.1,.1,.1,300,300,500,300,20,20]); best=s if best is None or s.cost<best.cost else best
    return best.x
q=fit()
if __name__=='__main__': a,b,c=parts(q); print('error px',np.hypot(*a.T).round(1),'Y',np.hypot(*b.T).round(1),'lines max %.1f'%np.abs(c).max(),'f %.0f'%q[6],'Y at',q[7:].round(),'turn',np.degrees(q[:3]).round(1))
