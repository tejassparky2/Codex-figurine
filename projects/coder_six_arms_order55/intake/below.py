import sys, numpy as np; sys.path.insert(0,'scripts'); import npz_store, quick_render as Q
from PIL import Image, ImageDraw
z=np.load(sys.argv[1]); V,F=z['v'].astype(np.float32),z['f'].astype(np.int64)
R=np.array([[1,0,0],[0,0,1],[0,-1,0]],np.float32)   # below looks at the camera (front -Y): y'=z, z'=-y
B=V@R.T; S=Q.Studio(B,F,np.zeros(len(F),int),['#C9C9C6'],-1); T=Q.Studio(V,F,np.zeros(len(F),int),['#C9C9C6'],-1)
H=[l.split() for l in open(sys.argv[2])]; o=Image.new('RGB',(4*460,2*460),'white'); d=ImageDraw.Draw(o)
for k,(n,x,y,zz) in enumerate(H[:4]):
    p=R@np.array([float(x),float(y),float(zz)-2],np.float32); h=13; b=[p[0]-h,p[0]+h,p[1]-h,p[1]+h,p[2]-h,p[2]+h]
    im=S.shot(0,b,460,460,margin=-.25,fast=True); o.paste(im,(k*460,0)); d.text((k*460+6,4),n+' from below',fill='red')
for k,(n,ye,p,h) in enumerate((('laptop from above',(0,60),(0,-22,45),30),('laptop from above behind',(180,45),(0,-15,45),30),('left lap hand',(40,50),(-22,-17,42),13),('right lap hand',(-40,50),(22,-17,42),13))):
    b=[p[0]-h,p[0]+h,p[1]-h,p[1]+h,p[2]-h,p[2]+h]; o.paste(T.shot(ye[0],b,460,460,margin=-.25,elev=ye[1],fast=True),(k*460,460)); d.text((k*460+6,464),n,fill='red')
o.save(sys.argv[3],quality=92)
