"""head_pose.py : how is her glued head turned against her body in the owner's photos?  Same points marked by hand in the photo and in a front render of the model -> two camera poses -> turn / side lean / nod of the head against the plan."""
import sys,math; sys.path[:0]=['scripts','projects/couple_remote_bag/heads']; import numpy as np,cv2,pics,seat,trimesh
c=np.array([-25.503496,-1.9114351,.30000305]); t,tgt=.04313724,np.array([-.23352097,0,58.01006378]); W,H=1100,1700; eye=tgt-np.array([0,1,0])*1400+c
ME={'h':pics.L('w_head'),'b':pics.join([pics.L('w_body'),pics.L('w_neck')])}
def p3(k,u,v):                                             # render pixel -> nearest front point of that part
    d=np.array([(2*u/W-1)*t*W/H,1,(1-2*v/H)*t]); d/=np.linalg.norm(d); V=ME[k][0]; m=trimesh.Trimesh(V,ME[k][1],process=False); l,_,_=m.ray.intersects_location(eye[None],d[None]); 
    if len(l): return l[np.argmin(l[:,1])]
    q=V-eye; s=q@d; r=np.linalg.norm(q-s[:,None]*d,axis=1); g=r<r.min()+.25; return V[g][np.argmin(V[g][:,1])]
MOD={'h':dict(peak=(533,154),brRi=(578,278),brRo=(683,276),brLi=(509,295),brLo=(429,324),irR=(635,317),irL=(486,349),moR=(663,450),moL=(523,479),ear=(765,430),lip=(588,514),col=(735,553)),
 'b':dict(phBR=(350,738),slL=(422,712),slR=(850,680),nkR=(711,616),nkB=(625,659),hanT=(725,732),knob=(580,912),haL=(681,898),haR=(767,896),elb=(884,745),skL=(339,1255),skR=(894,1250),toL=(382,1635),toR=(828,1640),bagR=(926,1050),phL=(168,545),phT=(255,518),slLi=(505,786))}
D=lambda x,y:(575+(x-64)/2.925,75+(y-26)/2.925); E=lambda x,y:(500+x/2,760+y/2)
PH={'base photo':((2212,1659),{'h':dict(peak=D(447,283),brRi=D(532,490),brRo=D(726,457),brLi=D(452,545),brLo=D(372,585),irR=D(657,537),irL=D(455,630),moR=D(790,765),moL=D(583,820),ear=D(965,695),lip=D(667,885),col=D(985,895)),
  'b':dict(phBR=D(373,1262),slL=D(570,1185),slR=D(1222,1185),nkR=D(1015,1030),nkB=D(880,1138),hanT=D(970,1325),knob=D(750,1590),haL=D(935,1590),haR=D(1037,1583),elb=D(1245,1345),skL=D(485,1940),skR=D(1290,1890),toL=D(585,2380),toR=D(1190,2400),bagR=D(1303,1760),phL=D(52,960),phT=D(170,925))}),
 'hand photo':((1659,2212),{'h':dict(peak=E(447,485),brRi=E(685,680),brRo=E(832,508),brLi=E(582,785),brLo=E(427,878),irR=E(812,655),irL=E(580,870),moR=E(968,820),moL=E(835,980)),
  'b':dict(slR=E(1312,890),slL=E(690,1300),slLi=E(870,1315),phBR=E(775,1590),phL=E(352,1480),haL=E(1325,1470),haR=E(1448,1430),elb=E(1515,1120),hanT=E(1330,1130))})}
def fit(size,k,pts):
    X=np.array([p3(k,*MOD[k][n]) for n in pts]); x=np.array(list(pts.values()),float); f=26/43.27*math.hypot(*size); K=np.array([[f,0,size[0]/2],[0,f,size[1]/2],[0,0,1]]); keep=np.arange(len(X))
    for _ in range(3):
        ok,r,tr=cv2.solvePnP(X[keep],x[keep],K,None,flags=cv2.SOLVEPNP_SQPNP); r,tr=cv2.solvePnPRefineLM(X[keep],x[keep],K,None,r,tr); e=np.linalg.norm(cv2.projectPoints(X,r,tr,K,None)[0][:,0]-x,axis=1); n=np.nonzero(e<max(2.2*np.median(e),6))[0]
        if len(n)<6 or len(n)==len(keep): break
        keep=n
    return cv2.Rodrigues(r)[0],tr[:,0],e,keep,list(pts),X,x,K
if __name__=='__main__':
    x0,y0,zt,sk=seat.SEATS['w']; piv=np.array([x0,y0,zt+seat.FREE])
    for n,(size,q) in PH.items():
        F={k:fit(size,k,q[k]) for k in 'hb'}
        for k in 'hb': print(n,k,'error px',np.round(F[k][2],1),'used',len(F[k][3]),'of',len(F[k][2]),'distance mm',round(float((F[k][0]@piv+F[k][1])[2]),0))
        R=F['b'][0].T@F['h'][0]; T=F['b'][0].T@(F['h'][1]-F['b'][1]); s=R@piv+T-piv; turn=math.degrees(math.atan2(R[1,0],R[0,0])); up=R[:,2]; print(f'   turn {turn:+.0f} deg (+ = her face to the viewer right), top leans {math.degrees(math.asin(up[0])):+.0f} deg to the viewer right, {math.degrees(math.asin(-up[1])):+.0f} deg forward; holder moved',np.round(s,1),'mm (right, back, up)')
        np.savez(sys.argv[1]+'/pose_'+n.split()[0]+'.npz',R=R,T=T,Rb=F['b'][0],tb=F['b'][1],Rh=F['h'][0],th=F['h'][1],K=F['b'][7],size=size)
