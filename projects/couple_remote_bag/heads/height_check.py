"""height_check.py PHOTO.png OUT.jpg yaw elev roll : does his head stand as high as planned?  The model with the head 0 / 2 / 4 / 6 mm lower beside a frame of the owner's video."""
import sys; sys.path[:0]=['scripts','projects/couple_remote_bag/heads']; import numpy as np,quick_render as Q,pics,seat,cv2; from PIL import Image,ImageDraw,ImageFont
k,ph,out,yaw,elev=sys.argv[1],sys.argv[2],sys.argv[3],float(sys.argv[4]),float(sys.argv[5]); pal=['#E6BAA8','#141416','#F4F4F2','#14408C','#BB1E10','#B9BDC4']; x,y,zt,_=seat.SEATS[k]; f=ImageFont.truetype('arialbd.ttf',34); I=[]
for d in (0,2,4,6):
    M=pics.join([pics.L(k+'_body'),pics.L(k+'_neck'),(lambda h:(h[0]-[0,0,d],h[1],h[2]))(pics.L(k+'_head'))]); im=Q.Studio(M[0].astype('f4'),M[1],M[2],pal,-1).shot(yaw,[x-24,x+24,y-18,y+18,zt-14,zt+50],520,760,elev=elev,margin=.02,fast=True); ImageDraw.Draw(im).text((14,10),f'{d} mm lower' if d else 'planned',font=f,fill='black'); I.append(im)
p=Image.open(ph).convert('RGB'); p=p.resize((int(p.width*760/p.height),760)); o=Image.new('RGB',(p.width+4*525,760),'white'); o.paste(p,(0,0)); [o.paste(i,(p.width+5+n*525,0)) for n,i in enumerate(I)]; o.save(out,quality=90); print(o.size)
