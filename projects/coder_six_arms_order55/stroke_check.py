"""stroke_check.py PICTURE: how thick the lines of every logo / text come out at 150 mm (hair top to shoe sole = 150 mm). 0.4 mm nozzle: a line needs >= 0.42 mm, better 0.6."""
import sys, numpy as np
from PIL import Image
from scipy import ndimage as N
from skimage.morphology import skeletonize
im=np.asarray(Image.open(sys.argv[1]).convert('RGB')).astype(int); top,sole=float(sys.argv[2]),float(sys.argv[3]); mm=150/(sole-top); print('mm per pixel',round(mm,4))
white=im.min(2)>190; black=im.max(2)<90; yel=(im[...,0]>200)&(im[...,1]>170)&(im[...,2]<110); blu=(im[...,2]>190)&(im[...,0]<110)
B={'console logo':(white,(215,300,300,400)),'console buttons':(black,(140,285,185,435)),'tablet </>':(blu,(85,515,175,565)),'tile knot':(white,(895,295,1025,415)),"Lay's":(white,(955,540,1080,602)),'Classic':(yel,(935,618,1075,668)),
 'laptop </>':(white,(515,815,715,945)),'AI Tools':(white,(140,935,275,975)),'System Design':(white,(132,988,322,1026)),'Data Science':(white,(132,1036,322,1074)),'BIM & Construction':(white,(128,1086,350,1122)),'Build Better':(black,(915,970,1042,1060)),'smile':(black,(950,1060,1010,1110)),'base text':(white,(220,1185,950,1245))}
for k,(m,(x0,y0,x1,y1)) in B.items():
    s=np.kron(m[y0:y1,x0:x1],np.ones((6,6),bool)); s=N.binary_opening(s,iterations=2); d=N.distance_transform_edt(s); w=2*d[skeletonize(s)]/6*mm
    g=N.distance_transform_edt(~s); ys,xs=np.nonzero(s)
    if len(w): print(f"{k:20s} line middle {np.median(w):.2f} mm, thin 10 % {np.percentile(w,10):.2f} | size {np.ptp(xs)/6*mm:.1f} x {np.ptp(ys)/6*mm:.1f} mm")
