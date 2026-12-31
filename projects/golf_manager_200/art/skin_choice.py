"""skin_choice.py : the approved front in three real skin spools side by side (only the skin changes, trousers follow so that the two stay apart), with the colour distance to the customer's picture"""
import numpy as np,cv2; from skimage.color import rgb2lab,lab2rgb,deltaE_ciede2000 as dE; from scipy import ndimage as nd; from PIL import Image,ImageDraw,ImageFont
J='projects/golf_manager_200/'; a=np.asarray(Image.open(J+'art/golf_man_front_C_logo.png').convert('RGB').resize((1024,1600),3)).astype(float)/255; L=rgb2lab(a); H=lambda h:np.array([int(h[i:i+2],16) for i in(1,3,5)])/255; lab=lambda h:rgb2lab(H(h)[None,None])[0,0]
sk=(L[...,1]>13)&(L[...,0]>24)&(L[...,2]>18)&(L[...,2]<58); sk=nd.binary_opening(sk,iterations=1); n,k=nd.label(sk)[0],0; sz=np.bincount(n.ravel()); sz[0]=0; sk=np.isin(n,np.flatnonzero(sz>250)); sk[:, :]&=True; Y=np.arange(1600)[:,None]; sk&=(Y<1010); belt=(Y>770)&(Y<830); xs=np.arange(1024)[None]; sk&=~(belt&(xs>330)&(xs<655))
tr=(L[...,0]>45)&(L[...,2]>15)&(L[...,1]<=13)&(Y>790)&(Y<1500); ms=np.median(L[sk],axis=0); mt=np.median(L[tr],axis=0); print('skin in the picture',ms.round(1),'trousers',mt.round(1))
soft=lambda m:cv2.GaussianBlur(m.astype(np.float32),(0,0),.8)[...,None]
def re(I,m,med,h,g=.75): t=lab(h); N=I.copy(); N[...,0]=t[0]+(I[...,0]-med[0])*g; N[...,1]=t[1]+(I[...,1]-med[1])*.25; N[...,2]=t[2]+(I[...,2]-med[2])*.25; w=soft(m); return I*(1-w)+N*w
O=[('Apricot','#E6BAA8','Light Beige','#D7CAAB'),('Matte Beige','#C1A084','Light Beige','#D7CAAB')]
F=lambda n:ImageFont.truetype('arialbd.ttf',n); W=760; S=Image.new('RGB',(3*W,1400),'white'); D=ImageDraw.Draw(S)
for i,o in enumerate([None]+O):
    if o is None: im=a; t=('Picture','')
    else: im=np.clip(lab2rgb(re(re(L,sk,ms,o[1]),tr,mt,o[3])),0,1); t=('Skin '+o[0],'trousers '+o[2]); print(o[0],'distance to the picture %.1f'%dE(ms[None],lab(o[1])[None])[0],'| from the trousers %.1f'%dE(lab(o[1])[None],lab(o[3])[None])[0])
    c=Image.fromarray((im*255).astype(np.uint8)).crop((200,40,800,1040)); c=c.resize((W-20,int((W-20)*1000/600)),3); S.paste(c,(i*W+10,150)); D.text((i*W+W//2,50),t[0],font=F(52),fill='black',anchor='mm'); D.text((i*W+W//2,112),t[1],font=F(34),fill='#555555',anchor='mm'); D.rectangle((i*W+3,3,(i+1)*W-3,1397),outline='#BBBBBB',width=3)
S.save(J+'renders/Golf-skin-choice.jpg',quality=92)
