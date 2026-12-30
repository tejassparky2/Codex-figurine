"""size_sheet.py : the three ways to 18 cm side by side, ONE scale (measured on the base: 130 mm wide, 242.7 mm long in all three) -> renders/Size-choices.jpg"""
import cv2,numpy as np; from PIL import Image,ImageDraw,ImageFont
W='projects/man_on_white_suv/car/w/op_'; O=[('now','1  Now','Man 12.3 cm','Base 23 mm, big name','18.0',180.),('man9','2  Man 9 % bigger','Man 13.4 cm','Base 15 mm, smaller name','18.0',180.),('man25','3  Man 24 % bigger','Man 15.3 cm','Base 15 mm, smaller name','19.4',194.)]
fn=lambda s,b=1:ImageFont.truetype('C:/Windows/Fonts/'+('segoeuib.ttf' if b else 'segoeui.ttf'),s); cw=900; PF,PS=4.3,2.95; HF,HS=1040,1700; S=Image.new('RGB',(cw*3,1960),'white')
def load(n,sh,mm,px):
    i=cv2.imread(W+n+sh+'.png'); lo=int(i.shape[0]*.55); g=i.astype(int); fig=(g.max(2)<75); rows=np.array([np.ptp(np.flatnonzero(r)) if r.sum()>40 else 0 for r in fig]); r=np.convolve(rows,np.ones(9)/9,'same'); bot=max(np.flatnonzero(rows>.55*rows[lo:].max())); wid=np.percentile(rows[bot-45:bot],90); s=px*mm/wid; c=np.flatnonzero(fig[bot-25]).mean(); col=np.flatnonzero((g.min(2)<200).any(0)); top=np.flatnonzero(((g.max(2)<75).sum(1)>8))[0]
    return cv2.resize(i,None,fx=s,fy=s,interpolation=cv2.INTER_AREA),int(bot*s),int(c*s),int(top*s)
A=np.array(S)
info=[]
for k,(n,a,b,c,e,H) in enumerate(O):
    for sh,mm,px,y0 in (('_f',130.,PF,HF),('_s',242.7,PS,HS)):
        i,bot,cx,top=load(n,sh,mm,px); x=k*cw+cw//2+(20 if sh=='_s' else -10); print(n,sh,i.shape,'height in the picture %.0f mm'%((bot-top)/px)); info.append((k,sh,x,y0,top-bot,cx))
        up=min(bot,y0-90 if sh=='_f' else 620); dn=min(i.shape[0]-bot,36); l=min(cx,cw//2-6+ (x-(k*cw+cw//2))); r=min(i.shape[1]-cx,cw//2-6-(x-(k*cw+cw//2))); q=i[bot-up:bot+dn,cx-l:cx+r].astype(float); h,w=q.shape[:2]; X=np.minimum(np.arange(w),np.arange(w)[::-1])/40; Y=np.minimum(np.arange(h)[::-1]/30,1); m=np.clip(np.minimum(X[None],Y[:,None]),0,1); f=((q.max(2)-q.min(2)>14)|(q.max(2)<150)); m=np.maximum(m,cv2.GaussianBlur(f.astype(np.float32),(0,0),2))[...,None]; q=255+(q-255)*np.clip(m,0,1); t=A[y0-up:y0+dn,x-l:x+r]; A[y0-up:y0+dn,x-l:x+r]=np.minimum(t,q[:,:,::-1].astype(np.uint8))
S=Image.fromarray(A); d=ImageDraw.Draw(S)
for k,(n,a,b,c,e,H) in enumerate(O):
    x=k*cw; col=(11,122,62) if k==1 else (40,40,40); d.text((x+cw/2,56),a,font=fn(52),fill=col,anchor='mm'); I=[q for q in info if q[0]==k and q[1]=='_f'][0]; xx=x+66; y1=I[3]; y0=y1+I[4]; d.line((xx,y0,xx,y1),fill=col,width=5)
    for yy in (y0,y1): d.line((xx-18,yy,xx+18,yy),fill=col,width=5)
    d.text((xx+16,y0+70),e+' cm',font=fn(40),fill=col,anchor='lm')
    for t,(txt,bold) in enumerate(((b,1),(c,0),(e+' cm with the base',1))): d.text((x+cw/2,1790+t*56),txt,font=fn(42,bold),fill=col if bold else (90,90,90),anchor='mm')
    if k: d.line((x,40,x,1930),fill=(215,215,215),width=3)
S.save('projects/man_on_white_suv/renders/Size-choices.jpg',quality=92); print(S.size)
