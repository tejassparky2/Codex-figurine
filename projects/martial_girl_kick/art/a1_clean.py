"""Local clean-up of the order art (no AI, the face stays pixel for pixel): base -> background, nose pin + moles -> skin, ear stud kept, loose hairs at the hairline -> skin / background."""
import cv2,numpy as np,os
from scipy import ndimage as nd
D=os.path.dirname(os.path.abspath(__file__)); A=cv2.imread(D+'/../input/art_owner.jpg'); H=cv2.cvtColor(A,cv2.COLOR_BGR2HSV).astype(int); h,s,v=[H[...,i] for i in range(3)]
yy,xx=np.mgrid[:A.shape[0],:A.shape[1]]
fig=((s>70)&(v>60)&((h<25)|(h>170)))|((v>165)&(yy<1060)&(xx<480)&(xx>330)&(yy>950)&(s<30))|((yy<1015)&(xx>680)&(v>120)&(s<60)&(yy>900)&(xx<1040))
low=yy>905
# figure parts near the base: skin (warm) + white cuff / trouser; everything else below 1005 = base or floor
skin=(s>75)&(v>55)&((h<22)|(h>172)); 
np.save(D+'/hsv.npy',H.astype(np.int16))
out=np.vstack([np.hstack([A[930:1130,200:500],cv2.cvtColor((skin[930:1130,200:500]*255).astype(np.uint8),8)]),np.hstack([A[930:1130,860:1160],cv2.cvtColor((skin[930:1130,860:1160]*255).astype(np.uint8),8)])])
cv2.imwrite(D+'/dbg.png',cv2.resize(out,None,fx=2.6,fy=2.6,interpolation=2))
f=np.vstack([np.hstack([A[130:330,200:500],A[130:330,400:600].repeat(1,1)[:, :200],np.zeros((200,0,3),np.uint8)])]) 
cv2.imwrite(D+'/dbg2.png',cv2.resize(A[130:620,160:640],None,fx=3,fy=3,interpolation=3))
