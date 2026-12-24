import numpy as np, cv2, json
from scipy.optimize import least_squares
W,H=2212,1659
p1=np.array([(662,283),(1000.5,292.8),(1043,768),(727,803)],float); p2=np.array([(1003,305),(1281,308),(1307.5,740),(1047,771)],float); cl=np.array([(1589,200),(1615,900)],float)
# unknown: f, camera pose (rvec,tvec), poster height h (width 305 fixed), poster2 offset + tilt, corner x
def proj(X,q):
    R,_=cv2.Rodrigues(q[1:4]); Y=(R@X.T).T+q[4:7]; return np.c_[q[0]*Y[:,0]/Y[:,2]+W/2,q[0]*Y[:,1]/Y[:,2]+H/2]
def pts(q):
    h=q[7]; A=np.array([(0,0,0),(305,0,0),(305,h,0),(0,h,0)],float); a=q[10]; c,s=np.cos(a),np.sin(a)
    B=np.array([(0,0),(305,0),(305,h),(0,h)],float)@np.array([[c,s],[-s,c]])+q[8:10]; return A,np.c_[B,np.zeros(4)]
def res(q):
    A,B=pts(q); C=np.array([(q[11],-100,0),(q[11],700,0)],float); c=proj(C,q); d=c[1]-c[0]; n=np.array([-d[1],d[0]])/np.hypot(*d)
    return np.r_[(proj(A,q)-p1).ravel(),(proj(B,q)-p2).ravel(),(cl-c[0])@n,(q[7]-440)*.02,(q[0]-1700)*.002]
best=None
for f in (1300,1700,2200):
    for ry in (-.4,-.1,.2,.5):
        r=least_squares(res,np.r_[f,-.1,ry,0,-400,-300,f/1.1,440,310,10,0,830],x_scale=np.r_[500,.1,.1,.1,100,100,500,20,20,20,.05,50],max_nfev=400)
        if best is None or r.cost<best.cost: best=r
q=best.x; print('cost',best.cost,'px err',np.abs(res(q)[:18]).max().round(1)); print('f',q[0].round(),'h',q[7].round(),'poster2',q[8:11].round(2),'corner x mm',q[11].round(),'t',q[4:7].round()); 
R,_=cv2.Rodrigues(q[1:4]); print('camera at',(-R.T@q[4:7]).round())
for u,v in ((380,0),(380,680),(1589,0),(700,0),(1100,0)):
    d=R.T@np.array([(u-W/2)/q[0],(v-H/2)/q[0],1]); o=-R.T@q[4:7]; k=-o[2]/d[2]; print((u,v),'-> wall mm',(o+k*d)[:2].round())
json.dump(dict(f=q[0],R=R.tolist(),t=q[4:7].tolist(),W=W,H=H,corner=q[11]),open('projects/studio_wall/w/cam.json','w'))
