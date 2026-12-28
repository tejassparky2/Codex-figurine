"""compare4.py : the four sides, no perspective: real photo | ChatGPT sheet car/ref/view4.png | our model at the same height | the sheet's edges in red over our model (length stretched to the same length)."""
import sys,cv2,numpy as np,os; sys.path.insert(0,'scripts'); import quick_render as Q
from PIL import Image,ImageDraw,ImageFont
J='projects/man_on_white_suv/'; W=J+'car/w/'; z=np.load(W+'r.npz'); V=z['v'].astype(float); lo,hi=V.min(0),V.max(0); PAL=['#EDEDEB','#141416','#A9ADB2','#F28A1E','#C8241C']; S=Q.Studio(V,z['f'],z['l'],PAL,6); mid=(lo+hi)/2
def view(look,H=900):
    look=np.array(look,float); up=np.array([0,0,1.]); r=np.cross(look,up); w=abs(r@(hi-lo)); h=hi[2]-lo[2]; Wd=int(round(H*w/h)); half=h/2; A=np.array([r/(half*Wd/H),up/half,look/2000.])
    def cam(c): M=np.eye(4); M[:3,:3]=A; M[:3,3]=A@(np.asarray(c,float)-mid); return M,mid-np.asarray(c,float)-look*1500
    im,k=S.shot(0,None,Wd,H,cam=cam); im=np.asarray(im).copy()[:,:,::-1]; k=np.asarray(Image.fromarray(k).resize((Wd,H),0)); im[k<.5]=255; return im
s=cv2.imread(J+'car/ref/view4.png'); B={'Front':((168,21,597,417),(0,1,0),31),'Left side':((197,437,1108,801),(-1,0,0),3),'Back':((715,21,1140,417),(0,-1,0),22),'Right side':((199,813,1115,1179),(1,0,0),36)}
F=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',30); rows=[]
for n,((x0,y0,x1,y1),lk,ph) in B.items():
    H=520; c=s[y0:y1,x0:x1]; m=view(lk); mh=cv2.resize(m,(int(m.shape[1]*H/m.shape[0]),H),interpolation=cv2.INTER_AREA); ch=cv2.resize(c,(int(c.shape[1]*H/c.shape[0]),H),interpolation=cv2.INTER_CUBIC)
    o=mh.copy(); g=cv2.resize(c,(mh.shape[1],H),interpolation=cv2.INTER_CUBIC); e=cv2.Canny(cv2.GaussianBlur(g,(0,0),1.2),40,110); o=(o*.75+60).clip(0,255).astype(np.uint8); o[cv2.dilate(e,np.ones((2,2)))>0]=(0,0,255); cv2.imwrite(W+'ov_'+n.split()[0]+'.png',o)
    p=cv2.imread(J+f'car/ref/real_{ph}.jpg'); p=cv2.resize(p,(int(p.shape[1]*H*.9/p.shape[0]),int(H*.9))) if p is not None else np.full((H,300,3),255,np.uint8); rows.append((n,[p,ch,mh]))
CW=[max(r[1][i].shape[1] for r in rows) for i in range(3)]; T=np.full((60+len(rows)*(520+56),sum(CW)+40*2,3),255,np.uint8); im=Image.fromarray(T); d=ImageDraw.Draw(im)
X=[0,CW[0]+40,CW[0]+CW[1]+80]
for i,t in enumerate(('Real car','ChatGPT','Our 3D model')): d.text((X[i]+CW[i]//2,30),t,font=F,fill=(20,20,20),anchor='mm')
for k,(n,q) in enumerate(rows):
    y=60+k*576; d.text((X[1]+CW[1]//2,y+18),n,font=F,fill=(150,30,20),anchor='mm')
    for i,a in enumerate(q): im.paste(Image.fromarray(a[:,:,::-1]),(X[i]+(CW[i]-a.shape[1])//2,y+42+(520-a.shape[0])//2))
im.save(J+'renders/Car-4-sides.jpg',quality=91); print(im.size)
