"""The sign on the REAL film wall (owner photo 2026-12-27 17:06, w/photo3_local.jpg): camera from known wall points, then the side-by-side render of side.py / film.py on it.
  python projects/studio_wall/w/real.py XA YA      XA = screw A, mm from the left edge of the film; YA = mm under the beam     -> Wall-real-side-by-side.jpg (local: his room)"""
import sys,json,numpy as np,cv2; sys.path.insert(0,'projects/studio_wall/w'); import film as M
from scipy.optimize import least_squares
D='projects/studio_wall/w/'; W0,H0=1500.,2000.
# wall mm: X from the left edge of the film (= window frame), Y down from the beam.  Old photo: frame -603, corner 714, socket -283..-192 / 844..929, beam 1040, curtain rod foot -565 / 686
P3=np.array([[0,0],[1317,0],[320,111],[411,111],[411,196],[320,196],[38,354]],float); P2=np.array([[220.5,450],[1085,498],[451,531],[517,530],[517,589],[454,589],[255,686]]); w=np.array([3,3,1.5,1.5,1.5,1.5,.6])
lines=((0,((221,450),(232,1250))),(1317,((1085,499),(1112,1250))))                     # the two upright edges
def cam(q):
    R=cv2.Rodrigues(q[:3])[0]; f=q[6]
    def pr(X,Y,Z=0.): c=R@np.stack([np.asarray(X,float)-650,np.asarray(Y,float)-600,np.broadcast_to(np.asarray(Z,float),np.shape(X))])+q[3:6,None]; return np.stack([f*c[0]/c[2]+W0/2,f*c[1]/c[2]+H0/2],-1)
    return pr
def res(q):
    pr=cam(q); r=[((pr(P3[:,0],P3[:,1])-P2)*w[:,None]).ravel()]
    for X,((u0,v0),(u1,v1)) in lines: p=pr(np.full(6,X),np.linspace(100,1150,6)); d=np.array([u1-u0,v1-v0],float); d/=np.hypot(*d); r.append(2*((p[:,0]-u0)*d[1]-(p[:,1]-v0)*d[0]))
    return np.r_[np.concatenate(r),(q[6]-1400)/60]                                      # f: phone main camera, 23-24 mm
q=min((least_squares(res,[a,b,.0,0,-100,2100,1400],x_scale=[.1,.1,.1,300,300,500,300]) for a in(-.2,.1) for b in(-.2,.2)),key=lambda r:r.cost); pr=cam(q.x)
if __name__=='__main__':
    e=pr(P3[:,0],P3[:,1])-P2; print('fit error px',np.round(np.hypot(*e.T),1),'f',round(q.x[6]),'cost',round(q.cost,1)); print('film bottom at the left spool, mm under the beam:',[(y,pr([90],[y]).round()[0].tolist()) for y in (1600,1750,1900)])
    XA,YA=float(sys.argv[1]),float(sys.argv[2]); Q=json.load(open(D+'s/side_mid.json')); B=Q['board']; X=lambda x:XA+x+113; Y=lambda y:YA+104-y
    im=M.srgb(D+'photo3_local.jpg'); K=im.shape[1]/W0; lin=lambda a:np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4); L=lin(im.astype(np.float32)/255); H,WW=im.shape[:2]
    r1,r0=[cv2.imread(D+f's/r_{n}_front.png').astype(np.float32)/255 for n in('side_mid','board')]; g0=cv2.cvtColor((r0*255).astype(np.uint8),cv2.COLOR_BGR2GRAY); cn=max(cv2.findContours((g0<110).astype(np.uint8)*255,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],key=cv2.contourArea); p=cv2.approxPolyDP(cn,.02*cv2.arcLength(cn,True),True).reshape(-1,2).astype(np.float32); p=p[np.argsort(p[:,1])]; tl,tr=p[:2][np.argsort(p[:2,0])]; bl,br=p[2:][np.argsort(p[2:,0])]
    c=pr([X(B[0]),X(B[2]),X(B[2]),X(B[0])],[Y(B[3]),Y(B[3]),Y(B[1]),Y(B[1])]).astype(np.float32)*K; T=cv2.getPerspectiveTransform(np.array([tl,tr,br,bl],np.float32),c)
    hc=cv2.cvtColor((r1*255).astype(np.uint8),cv2.COLOR_BGR2HSV); hh,ss,vv=[hc[...,i].astype(int) for i in range(3)]; col=lambda h:lin(np.array([int(h[i:i+2],16) for i in(5,3,1)])/255.); lum=lin(r1).mean(2)
    big=np.arange(r1.shape[1])[None]+0*hh<tl[0]+(tr[0]-tl[0])*(Q['split_x']-B[0])/(B[2]-B[0]); gold=(ss>120)&(vv>90)&(hh>12)&(hh<35); inside=np.zeros(r1.shape[:2],np.uint8); cv2.fillPoly(inside,[np.int32([tl,tr,br,bl])],1); inside=cv2.erode(inside,np.ones((41,41)))
    obj=np.zeros_like(r1); mk=np.zeros(r1.shape[:2],np.float32)
    for k,h in((gold&big,'#EFC13A'),(gold&~big,'#EDBF22'),((ss<40)&(vv>150),'#F1F1EE'),((ss>40)&(vv<=110)&(vv>40)&((hh<14)|(hh>165)),'#533A33')): k=k&(inside>0); obj[k]=(np.clip(lum/np.median(lum[k]),.25,1.35)[...,None]*col(h))[k]; mk[k]=1
    ed=cv2.GaussianBlur(inside.astype(np.float32),(0,0),8)[...,None]; ra=1+((lin(r1)+1e-4)/(lin(r0)+1e-4)-1)*ed; obj,mk=[cv2.GaussianBlur(a,(0,0),.9) for a in(obj,mk)]; wp=lambda a,b=0:cv2.warpPerspective(a.astype(np.float32),T,(WW,H),flags=cv2.INTER_AREA,borderMode=cv2.BORDER_CONSTANT,borderValue=(b,b,b))
    # light on this wall: the white wall in the photo is about 0.75; brighter near the window on the left
    xx=np.mgrid[0:H,0:WW][1]/K; ill=np.interp(xx,[230,600,1100],[1.0,.86,.78]); mv=wp(mk)[...,None]; o=L*np.minimum(wp(ra,1),1)*(1-mv)+wp(obj)*ill[...,None]
    s=np.where(o<=.0031308,o*12.92,1.055*np.clip(o,1e-6,None)**(1/2.4)-.055); out=(s.clip(0,1)*255+.5).astype(np.uint8); cv2.imwrite('projects/studio_wall/Wall-real-side-by-side.jpg',out,[cv2.IMWRITE_JPEG_QUALITY,93])
    ends=[X(Q['Y'][0]),X(Q['W'][2]+Q['dx'])]; print('sign from %.0f to %.0f mm of 1317: free left %.0f, right %.0f'%(ends[0],ends[1],ends[0],1317-ends[1]),'| top %.0f, foot %.0f mm under the beam'%(Y(170),Y(-170)))
    for n,(x,y) in dict(A=(-113,104),B=(87,104),C=(-13,-118)).items(): print(n,'%.0f mm from the left edge, %.0f mm under the beam'%(X(x),Y(y)),'px',pr([X(x)],[Y(y)]).round()[0].tolist(),'| socket column 320-411: %s'%('IN IT' if 300<X(x)<431 else 'clear by %.0f mm'%min(abs(X(x)-320),abs(X(x)-411))))
