"""sheet.py : one sheet for the owner: whole base, books and mug close, letters as the printer lays them"""
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
O='projects/coder_six_arms_order55/ready/v11/w/'; f=cv2.imread(O+'s_front.png')[190:700]; b,m,p=[cv2.imread(O+n) for n in ('c_b.png','c_m.png','p_all.png')]; W=1600; k=lambda x,w:cv2.resize(x,(w,int(x.shape[0]*w/x.shape[1])),interpolation=cv2.INTER_AREA)
def bar(t): im=Image.new('RGB',(W,58),(255,255,255)); ImageDraw.Draw(im).text((20,8),t,fill=(20,20,20),font=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',34)); return np.array(im)
q=p.copy(); q[(np.abs(p.astype(int)-200).max(2)<3)]=255
out=np.vstack([bar('New base: all letters are bigger, bolder and stand out'),f,np.hstack([k(b,800),k(m,800)]),bar('How the printer lays the letters, line by line (from the print files)'),q]); cv2.imwrite(O+'look.jpg',out,[cv2.IMWRITE_JPEG_QUALITY,92]); print(out.shape)
