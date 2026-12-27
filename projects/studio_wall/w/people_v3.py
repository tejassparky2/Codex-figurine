"""Round 2 (owner 2026-12-28: the couple goes to the swing place, "any good figurine" under the tagline, "the thing you made with my face ... looks like uncle").  Art: sitters/wall_me_v3_local.png, wall_swing_v3_local.png.
-> Wall-v3.jpg, Wall-v3-figures.jpg (local)"""
import re; s_=open('projects/studio_wall/w/hide_plate.py',encoding='utf-8').read(); exec(s_[:s_.index('save=lambda')]); S0=open('projects/studio_wall/w/real_people.py',encoding='utf-8').read(); exec(S0[S0.index('def art('):S0.index('WA,PA=')])
def wall(box,px,mm,at,o): x0,y0,x1,y1=box; return pr([at[0]+(x-px[0])*mm for x in(x0,x1,x1,x0)],[at[1]+(y-px[1])*mm for y in(y0,y0,y1,y1)],o)
def flat(box,px,s,at,kx=1.,tilt=0.): x0,y0,x1,y1=box; return [(at[0]+(x-px[0])*s*kx,at[1]+(y-px[1])*s+(x-px[0])*s*tilt) for x,y in((x0,y0),(x1,y0),(x1,y1),(x0,y1))]
ME,SW=art('wall_me_v3_local'),art('wall_swing_v3_local'); hx,hy=float(q[7]),float(q[8]); L=L2
b=(40,250,500,722); L=paste(L,ME,b,wall(b,(274,690),.222,(hx-103,hy-168),34.),.66)
# swing: the drawn rope goes on up to the beam
A,al=SW; mm,seat=.25,(1262.,455.); x0,x1,y1=45,672,968; up=int((seat[1]-659*mm)/mm); c=np.zeros((up,x1-x0,3),np.float32); m=np.zeros((up,x1-x0),np.float32)
for a_,b_ in((94,130),(594,632)):
    st=A[:260,a_:b_].mean((1,2)); st=st-st.mean(); ac=[(st[:-p]*st[p:]).sum()/(260-p) for p in range(18,90)]; p=18+int(np.argmax(ac)); n=int(np.ceil(up/p)); c[:,a_-x0:b_-x0]=np.tile(A[:p,a_:b_],(n,1,1))[-up:]; m[:,a_-x0:b_-x0]=np.tile(al[:p,a_:b_],(n,1))[-up:]
R2=(np.vstack([c,A[:y1,x0:x1]]),np.vstack([m,al[:y1,x0:x1]])); b=(0,0,x1-x0,y1+up); L=paste(L,R2,b,wall(b,(360-x0,659+up),mm,seat,40.),.66)
b=(795,55,1482,822); L=paste(L,SW,b,wall(b,(1138,440),.29,(738,1040),24.),.7)
b=(510,65,910,982); L=paste(L,ME,b,flat(b,(710,698),.16,(1449,1339),.93,-.07),.8,(4,5,4,.45))
b=(928,248,1522,706); L=paste(L,ME,b,flat(b,(1224,698),.205,(196,1138)),.74,(3,5,4,.4))
P=Image.fromarray(cv2.cvtColor((enc(L).clip(0,1)*255+.5).astype(np.uint8),cv2.COLOR_BGR2RGB)); P.save(R+'Wall-v3.jpg',quality=93)
F=lambda n:ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',n); S=Image.new('RGB',(2300,1560),(236,236,238)); d=ImageDraw.Draw(S)
for A_,b,x,y,h,t in((ME,(40,250,500,722),60,150,440,'1  You, on the Y'),(ME,(510,65,910,982),660,60,740,'2  You, on the U1'),(SW,(45,0,672,968),1130,60,740,'3  On the swing'),(ME,(928,248,1522,706),1660,250,440,'4  You, on the A1'),(SW,(795,55,1482,822),810,890,600,'5  Astronaut, under the tagline')):
    c,m=A_; x0,y0,x1,y1=b; c=(c[y0:y1,x0:x1]*255).clip(0,255).astype(np.uint8)[...,::-1]; m=(m[y0:y1,x0:x1]*255).astype(np.uint8); w=int((x1-x0)*h/(y1-y0)); S.paste(Image.fromarray(c.copy()).resize((w,h),3),(x,y),Image.fromarray(m).resize((w,h),3)); d.text((x+w/2,y+h+32),t,font=F(36),fill=(35,35,38),anchor='mm')
S.save(R+'Wall-v3-figures.jpg',quality=93)
