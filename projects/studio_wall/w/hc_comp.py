"""Shelf render on the clean wall photo: all places -> Wall-honeycomb-3.jpg, only the lower one -> Wall-honeycomb-1.jpg (local: his room)."""
import sys,numpy as np,cv2; sys.path.insert(0,'projects/studio_wall/w'); import film as M
im=M.srgb('projects/studio_wall/w/done_local.jpg').astype(np.float32)/255; r=cv2.imread('projects/studio_wall/hc/r3.png',-1).astype(np.float32)/65535; lin=lambda a:np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4); enc=lambda o:np.where(o<=.0031308,o*12.92,1.055*np.clip(o,1e-6,None)**(1/2.4)-.055)
r=cv2.resize(r,im.shape[1::-1]); a=r[...,3:]; c=lin(r[...,:3]); L=lin(im); H=im.shape[0]
for n,y0 in(('3',0),('1',int(H*780/2000))):
    m=a.copy(); m[:y0]=0; o=c*m+L*(1-m); cv2.imwrite(f'projects/studio_wall/Wall-honeycomb-{n}.jpg',(enc(o).clip(0,1)*255+.5).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,93])
