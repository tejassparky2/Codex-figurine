"""cut-out renders -> customer pictures on pure white; brightness set so the lit skin equals the measured spool colour, floor shadow soft and faded out."""
import numpy as np; from PIL import Image, ImageDraw, ImageFont
T=np.array([0x46,0x97,0xBE])/255; lin=lambda c: np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4); enc=lambda l: np.where(l<=.0031308,l*12.92,1.055*np.clip(l,0,1)**(1/2.4)-.055)
R={n:np.array(Image.open(f'renders/{n}.png').convert('RGBA')).astype(float)/255 for n in ('c_front','c_right','c_back','c_left','o_front')}
obj=lambda a:(a[...,3]>.99)&((a[...,2]-a[...,0])>.12)
med=np.median(np.concatenate([lin(R[n][obj(R[n])][:,:3]) for n in R if n[0]=='c']),0); k=float(np.mean(lin(T)[1:]/med[1:])); print('gain',round(k,3))
out={}
for n,a in R.items():
    h,w=a.shape[:2]; yy,xx=np.mgrid[0:h,0:w]; sh=(a[...,3]<.99)&((a[...,2]-a[...,0])<.08); ss=lambda t: np.clip(t,0,1)**2*(3-2*np.clip(t,0,1))
    al=a[...,3].copy(); al[sh]*=(.45*ss((h-1-yy)/(.10*h))*ss(xx/(.12*w))*ss((w-1-xx)/(.12*w)))[sh]
    rgb=enc(lin(a[...,:3])*k); out[n]=Image.fromarray(np.uint8(np.round(255*(rgb*al[...,None]+1-al[...,None]))))
    q=np.array(out[n])[obj(a)]; print(n,'median #%02X%02X%02X'%tuple(int(v) for v in np.median(q,0)))
f=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',40); W,H=900,1125; s=Image.new('RGB',(2*W,2*(H+80)),'white'); d=ImageDraw.Draw(s)
for i,(n,t) in enumerate((('c_front','Front'),('c_right','Right side'),('c_back','Back'),('c_left','Left side'))):
    x,y=i%2*W,i//2*(H+80); s.paste(out[n].resize((W,H),3),(x,y)); d.text((x+W/2,y+H+30),t,font=f,fill=(70,70,70),anchor='mm')
s.save('renders/head_4sides_spoolblue.jpg',quality=93); out['o_front'].save('renders/head_open_spoolblue.jpg',quality=93)
p=Image.open('C:/Users/tejas/.claude/uploads/5fae27c3-ba11-4497-b57c-ccb48bc875c2/fd704e40-image.jpg').crop((340,1015,555,1115)).resize((860,400),3)   # spool only, no chat text
t=Image.new('RGB',(1960,1125),'white'); t.paste(out['c_front'].resize((900,1125),3),(0,0)); t.paste(p,(1000,360)); ImageDraw.Draw(t).text((1430,810),'spool in the photo',font=f,fill=(70,70,70),anchor='mm'); t.save('renders/_compare.jpg')
