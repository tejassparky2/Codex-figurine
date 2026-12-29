"""eyes_sheet.py MESH OUT : her and his eyes beside the approved picture, same scale (order 61)."""
import sys, subprocess, cv2, numpy as np
S='projects/couple_remote_bag/color_r1/'; A=cv2.imread('projects/couple_remote_bag/approved/couple_front.png'); subprocess.run([sys.executable,'scripts/quick_render.py',S+'ey',sys.argv[1],'--pal','#E6BAA8,#0E0E10,#FFFFFF,#01387B,#BB1D11','--shot','W:0:-34.5,-13.5,-30,0,91,100.5','--shot','M:0:15.5,36.5,-30,0,109.5,119','--size','1680x760','--shine','.35'],stdout=subprocess.DEVNULL)
rows=[]
for n,(x0,x1,y0,y1) in (('W',(400,798,1030,1200)),('M',(1405,1803,670,830))):
    a=A[y0:y1,x0:x1]; a=cv2.resize(a,(1680,int(a.shape[0]*1680/a.shape[1])),interpolation=cv2.INTER_CUBIC); r=cv2.imread(S+f'ey_{n}.png'); rows+=[a,np.full((10,1680,3),255,np.uint8),r,np.full((10,1680,3),255,np.uint8)]
cv2.imwrite(sys.argv[2],np.vstack(rows)); print(np.vstack(rows).shape)
