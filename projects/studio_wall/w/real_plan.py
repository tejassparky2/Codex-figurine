"""Measures drawn on his own wall photo (real.py's camera): A and B only, the third spacer is taped (screw C would sit straight under the socket)."""
import sys,json,numpy as np,cv2; sys.path.insert(0,'projects/studio_wall/w'); import real as R, film as M
from PIL import Image,ImageDraw,ImageFont
XA,YA=270.,480.; z=2; im=M.srgb('projects/studio_wall/w/photo3_local.jpg')[...,::-1]; K=im.shape[1]/1500; a=Image.fromarray(im).resize((im.shape[1]*z,im.shape[0]*z),3); d=ImageDraw.Draw(a); k=K*z
J=json.load(open('projects/studio_wall/w/s/sign.json')); Q=json.load(open('projects/studio_wall/w/s/side_mid.json')); X=lambda x:XA+x+113; Y=lambda y:YA+104-y; P=lambda x,y:[tuple(q) for q in (R.pr(np.atleast_1d(x),np.atleast_1d(y))*k)]
F=lambda s:ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',s); G=(240,196,60); W=(255,255,255); C=(90,200,255)
b=np.array(J['back'][0]); d.line(P(X(b[:,0]),Y(b[:,1]))+P(X(b[:1,0]),Y(b[:1,1])),fill=G,width=5)
for g in J['letters']+[q for w in J['tagline']['words'] for q in w['outline']]:
    for h in g: h=np.array(h+[h[0]]); d.line(P(X(h[:,0]+Q['dx']),Y(h[:,1]+Q['dy'])),fill=G,width=3)
def lab(p,t,c=C,s=44,an='mm'): b=d.textbbox(p,t,font=F(s),anchor=an); d.rectangle((b[0]-8,b[1]-5,b[2]+8,b[3]+5),fill=(15,15,18)); d.text(p,t,font=F(s),fill=c,anchor=an)
def dim(x0,y0,x1,y1,t,off=(0,0),an='mm'):
    p,q=P(x0,y0)[0],P(x1,y1)[0]; d.line([p,q],fill=C,width=5); v=np.subtract(q,p); v=v/np.hypot(*v); n=np.array([-v[1],v[0]])
    for e,s in((p,1),(q,-1)): d.line([tuple(np.add(e,s*v*22+n*13)),e,tuple(np.add(e,s*v*22-n*13))],fill=C,width=5)
    lab(tuple(np.add(np.add(p,q)/2,off)),t,an=an)
w0=J['pieces']['letter0']['bounds'][0]+Q['dx']; base=Y(J['pieces']['letter0']['bounds'][1]+Q['dy']); tb=Y(J['tagline']['base']+Q['dy']); xw=X(w0); xe=xw+500
dim(0,YA,XA,YA,'27 cm',(0,-42)); dim(XA,YA-62,XA+200,YA-62,'20 cm',(0,-40)); dim(XA,0,XA,YA,'48 cm',(0,-60)); dim(0,base+225,xw,base+225,'60.5 cm',(0,44)); d.line(P([xw,xw],[base-5,base+240]),fill=C,width=3)
dim(xe+40,0,xe+40,base,'59 cm'); dim(xe+120,0,xe+120,tb,'65.5 cm',(0,130)); d.line(P([xw,xe+50],[base,base]),fill=C,width=3); d.line(P([xw,xe+130],[tb,tb]),fill=C,width=3)
for n,x in(('A',XA),('B',XA+200)): p=P(x,YA)[0]; d.ellipse((p[0]-30,p[1]-30,p[0]+30,p[1]+30),fill=(215,50,40),outline=W,width=4); d.text(p,n,font=F(40),fill=W,anchor='mm')
p=P(X(-13),Y(-118))[0]; d.ellipse((p[0]-28,p[1]-28,p[0]+28,p[1]+28),outline=W,width=5); lab((p[0]+45,p[1]+6),'no screw: tape spacer here',W,34,'lm')
s0,s1=P([313,418],[104,203]); d.rectangle((s0,s1),outline=(255,70,60),width=6); lab((s1[0]+20,(s0[1]+s1[1])/2),'socket: no drilling above or below it',(255,120,110),36,'lm')
a=a.crop([int(v*k) for v in(150,410,1150,1160)]); a.save('projects/studio_wall/Wall-real-plan.jpg',quality=92); print(a.size,'word starts',xw,'base',base,'tagline',tb,'end',xe)
