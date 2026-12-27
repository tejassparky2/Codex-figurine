"""Owner 2026-12-28: "Na those are better with numbers any other": number caps on the spool holders + roof letters, tool holder, scrap bin (art sitters/ideas_printer2_local.png).  -> Wall-ideas-D.jpg (local)"""
import sys; sys.path.insert(0,'projects/studio_wall/w'); from number_caps import numcaps
src5=open('projects/studio_wall/w/hub_cap.py',encoding='utf-8').read(); src5=src5[src5.index('src4='):]; exec(src5[:src5.index("c,m=Q4; cx_")]); exec("def disc(c,a,b_,s): return [(c[0]+a*u,c[1]+s*a*u+b_*v) for u,v in((-1,-1),(1,-1),(1,1),(-1,1))]")
NC=numcaps(); N5=art('ideas_printer2_local'); nb=(0,0,400,400); L=BASE.copy()
for k,(c_,a,b_,s) in enumerate(((( 1050,1444),20,26,.3),((1128,1648),22,29,.35))): L=paste(L,NC[k],nb,disc(c_,a,b_,s),.8,(2,3,2,.4))
for k,(c_,r) in enumerate((((176,1249),25),((509,1243),23))): L=paste(L,NC[k],nb,disc(c_,r,r,0),.74,(2,3,2,.4))
exec(t)
ro=(50,184,766,392); L=paste(L,N5,ro,[(1366,1290),(1548,1276),(1550,1331),(1366,1349)],.8,(2,3,3,.35))
bi=(178,506,634,988); L=paste(L,N5,bi,[(560,1868),(790,1868),(790,2111),(560,2111)],.62,(10,6,9,.6)); to=(846,10,1476,454); L=paste(L,N5,to,[(860,1812),(1190,1812),(1190,2045),(860,2045)],.62,(10,6,9,.6))
I=img(L); S=Image.new('RGB',(2050,2010),'white'); d=ImageDraw.Draw(S); f=F(38)
def ph(cut,x,y,w): h=int(w*(cut[3]-cut[1])/(cut[2]-cut[0])); S.paste(I.crop(cut).resize((w,h),3),(x,y)); return h
ph((980,1230,1620,1790),0,80,1010); ph((60,1060,680,1460),1040,80,1010); ph((480,1690,1260,2170),1040,830,1010)
for x,y,t_ in((505,40,'Snapmaker U1'),(1545,40,'Bambu A1'),(1545,790,'On the table')): d.text((x,y),t_,font=f,fill=(25,25,28),anchor='mm')
for k in range(4): a_=Image.fromarray((NC[k][0]*255).astype(np.uint8)[...,::-1].copy()).resize((190,190),3); S.paste(a_,(80+k*220,1050),Image.fromarray((NC[k][1]*255).astype(np.uint8)).resize((190,190),3))
d.text((505,1275),'D1  Numbers on the spool holders',font=F(34),fill=(25,25,28),anchor='mm')
c,m=N5
for b,x,y,w,t_ in((ro,150,1370,700,'D2  Yours3D letters on top of the U1'),(to,1040,1500,520,'D3  Tool holder'),(bi,1660,1500,350,'D4  Bin for filament scraps')):
    a_=Image.fromarray((c[b[1]:b[3],b[0]:b[2]]*255).clip(0,255).astype(np.uint8)[...,::-1].copy()); ma=Image.fromarray((m[b[1]:b[3],b[0]:b[2]]*255).astype(np.uint8)); h=int(w*(b[3]-b[1])/(b[2]-b[0])); S.paste(a_.resize((w,h),3),(x,y),ma.resize((w,h),3)); d.text((x+w/2,(1625 if b is ro else 1925)),t_,font=F(34),fill=(25,25,28),anchor='mm')
S.save(R+'Wall-ideas-D.jpg',quality=93)
