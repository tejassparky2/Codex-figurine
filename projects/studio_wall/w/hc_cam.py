"""Camera of the clean photo with the sign up (w/done_local.jpg, 2026-12-27 17:49) from the film's edges, the socket and the big Y -> w/s/cam5.json + the place of the Y on the wall."""
import json,numpy as np,cv2
from scipy.optimize import least_squares
W0,H0=1500.,2000.; zf=20+max(np.load(f'projects/studio_wall/w/s/stem_{c}.npz')['v'][:,2].max() for c in('gold','brown')); print('front of the Y %.0f mm off the wall'%zf)
P3=np.array([[1317,0],[320,111],[411,111],[411,196],[320,196],[38,354]],float); P2=np.array([[1136,287],[481,139],[559,159],[555,234.5],[483,211],[214,290]]); w=np.array([3,1.5,1.5,1.5,1.5,.5])
Yp=np.array([[-56,-168],[29,-168],[-173,138],[175,168],[-144,168]],float); Yq=np.array([[544,717],[611.7,725.5],[461,449],[712.5,485],[484,430]])
top=np.array([(440,32),(500,53),(560,73),(620,96),(680,119),(740,142),(800,164),(860,187),(920,209),(980,230),(1040,252),(1100,273)],float); right=np.array([(1135,300),(1134,380),(1131,460),(1129,540),(1127,620),(1124,860),(1124,940)],float); left=np.array([(174,20),(171,140),(169,380),(166,980),(162,1220),(159,1340),(157,1460)],float)
def pr(q,X,Y,o=0.): R=cv2.Rodrigues(q[:3])[0]; X,Y=np.broadcast_arrays(np.asarray(X,float),np.asarray(Y,float)); c=R@np.stack([X-650,Y-600,-np.broadcast_to(np.asarray(o,float),X.shape)])+q[3:6,None]; return np.stack([q[6]*c[0]/c[2]+W0/2,q[6]*c[1]/c[2]+H0/2],-1)
def line(q,a,b,P): p=pr(q,[a[0],b[0]],[a[1],b[1]]); d=p[1]-p[0]; d/=np.hypot(*d); return (P[:,0]-p[0,0])*d[1]-(P[:,1]-p[0,1])*d[0]
# q[9] = scale of the older wall measures (they came from a poster taken as 12 inch), q[10] = lean of the Y in degrees; the Y itself is exact
def Yw(q): a=np.radians(q[10]); return q[7]+Yp[:,0]*np.cos(a)+Yp[:,1]*np.sin(a),q[8]-(Yp[:,1]*np.cos(a)-Yp[:,0]*np.sin(a))
def parts(q): k=q[9]; return (pr(q,*(P3.T*k))-P2),(pr(q,*Yw(q),zf)-Yq),np.r_[line(q,(200*k,0),(1300*k,0),top),line(q,(1317*k,50),(1317*k,1100),right),line(q,(0,50),(0,1600),left)]
def res(q): a,b,c=parts(q); return np.r_[(a*w[:,None]).ravel(),(b*1.2).ravel(),c,(q[6]-1250)/150,(q[9]-1)/.05*2,q[10]/1.0]
q=min((least_squares(res,[a,b,.05,0,0,1900,1250,480,620,1,0],x_scale=[.1,.1,.1,300,300,500,300,100,100,.1,2]) for a in(-.3,0,.2) for b in(-.5,-.2,.2,.5)),key=lambda r:r.cost).x
a,b,c=parts(q); print('error px points',np.hypot(*a.T).round(1),'Y',np.hypot(*b.T).round(1),'lines max %.1f'%np.abs(c).max(),'f %.0f, wall scale %.3f (film %.0f mm wide), Y leans %.1f deg'%(q[6],q[9],1317*q[9],q[10]))
print('big Y: middle %.0f mm from the left edge, %.0f under the beam, so top %.0f foot %.0f'%(q[7],q[8],q[8]-170,q[8]+170)); json.dump(dict(q=q.tolist()),open('projects/studio_wall/w/s/cam5.json','w'))
def inv(u,v):
    s=least_squares(lambda p:(pr(q,[p[0]],[p[1]])[0]-(u,v)),[650,600]).x; return s.round().tolist()
if __name__=='__main__': print({k:inv(*p) for k,p in dict(Yours_left=(740,505),Yours_top=(760,500),s_right=(952,595),tag_low=(958,770),spool_top=(445,1003),tubes=(935,965),tubes_right=(1150,965)).items()})
