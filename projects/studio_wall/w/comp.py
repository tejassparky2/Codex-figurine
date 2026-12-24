import sys,os
os.environ['OPENCV_IO_ENABLE_OPENEXR']='1'
import cv2,numpy as np
D='projects/studio_wall/w/'; mode=sys.argv[1]; dim=float(sys.argv[2]) if len(sys.argv)>2 else 1
f=cv2.imread(D+'clean.png').astype(np.float32)/255; L=np.where(f<=.04045,f/12.92,((f+.055)/1.055)**2.4); a=cv2.imread(D+'r_empty.png',-1)[...,:3].astype(np.float32)/16384; b=cv2.imread(D+f'r_{mode}.png',-1)[...,:3].astype(np.float32)/16384
H,W=f.shape[:2]; ra=np.where(a>1e-4,b/np.maximum(a,1e-4),1)
m=np.zeros((H,W),np.uint8); cv2.fillPoly(m,[np.array([(330,0),(W,0),(W,960),(1690,935),(1690,700),(1560,660),(1400,668),(1300,690),(1290,1000),(850,1000),(800,860),(640,820),(570,720),(430,705)],np.int32)],1)
near=cv2.GaussianBlur(m.astype(np.float32),(0,0),14)*(m>0); k=(near.clip(0,1)*1.0)[...,None]; k=np.clip((k-.5)*2,0,1); k[:560]=(m[:560]>0)[...,None]      # soft lower edge: the glow fades out there
o=L*dim*(1-k)+L*(dim+(ra-1)*1.0 if dim==1 else 1)*k if dim==1 else None
if dim==1: o=L*(1+(ra-1)*k)
o=o.clip(0,None); o=np.where(o>.8,.8+.2*(1-np.exp(-(o-.8)/.2)),o); s=np.where(o<=.0031308,o*12.92,1.055*o**(1/2.4)-.055)
cv2.imwrite(D+f'out_{mode}.png',(s.clip(0,1)*255+.5).astype(np.uint8)); cv2.imwrite(D+f'out_{mode}_s.jpg',cv2.resize((s.clip(0,1)*255).astype(np.uint8),(1475,1106),interpolation=cv2.INTER_AREA))
