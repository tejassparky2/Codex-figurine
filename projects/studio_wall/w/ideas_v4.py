"""Round 4 (owner 2026-12-28: astronaut and clock "not looking good nor matching give some 3-4 ideas ... use chatgpt"; printers: "rather then figurine do something else proffessional and creative").
Art on green: sitters/ideas_tag_local.png, ideas_plate_b_local.png, ideas_printer_local.png.  -> Wall-ideas-A.jpg (under the tagline), Wall-ideas-B.jpg (over the old plate), Wall-ideas-C.jpg (printers); all local"""
s_=open('projects/studio_wall/w/people_v3.py',encoding='utf-8').read(); s_=s_.replace('L=L2','L=C0.copy()'); i=s_.index("b=(795,55,1482,822)"); exec(s_[:i])
BASE=L.copy(); T4,P4,Q4=art('ideas_tag_local'),art('ideas_plate_b_local'),art('ideas_printer_local')
img=lambda L:Image.fromarray(cv2.cvtColor((enc(L).clip(0,1)*255+.5).astype(np.uint8),cv2.COLOR_BGR2RGB)); F=lambda n:ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',n)
def on(L,A,b,at,h,o,lum=.68,sh=(8,13,8,.65)): return paste(L,A,b,wall(b,((b[0]+b[2])/2,(b[1]+b[3])/2),h/(b[3]-b[1]),at,o),lum,sh)
def sheet(V,cut,name,w=1000):
    h=int(w*(cut[3]-cut[1])/(cut[2]-cut[0])); S=Image.new('RGB',(2*w+30,2*(h+80)+20),'white'); d=ImageDraw.Draw(S)
    for i,(L_,t) in enumerate(V): x,y=(i%2)*(w+30),(i//2)*(h+100); S.paste(img(L_).crop(cut).resize((w,h),3),(x,y+78)); d.text((x+w/2,y+40),t,font=F(38),fill=(25,25,28),anchor='mm')
    S.save(R+name,quality=93)
A=[(((176,16,610,486)),215,(745,1035),'A1  Photo becomes figurine'),((928,6,1372,480),200,(745,1035),'A2  Mini printer with your Y'),((50,528,756,1002),215,(745,1035),'A3  Family drawn in gold filament'),((968,503,1340,1012),235,(745,1045),'A4  Half printed, half finished')]
sheet([(on(BASE,T4,b,at,h,30.),t) for b,h,at,t in A],(430,330,1330,1130),'Wall-ideas-A.jpg')
B_=[((186,28,604,478),165,'B1  Layer cube, same style as the Y'),((868,24,1342,484),180,'B2  Studio badge'),((156,500,638,976),215,'B3  Honeycomb'),((868,508,1342,984),190,'B4  Display box with light')]
sheet([(on(BASE,P4,b,(396,166),h,34.),t) for b,h,t in B_],(180,0,1330,1000),'Wall-ideas-B.jpg')
L=BASE.copy(); cap=(116,44,648,580)
def disc(c,a,b_,s): x0,y0,x1,y1=cap; return [(c[0]+a*u,c[1]+s*a*u+b_*v) for u,v in((-1,-1),(1,-1),(1,1),(-1,1))]
for c,a,b_,s in(((1053,1446),53,86,.3),((1130,1659),63,94,.4)): L=paste(L,Q4,cap,disc(c,a,b_,s),.72,(3,5,4,.5))
keep=((im.min(2)>92)&(np.arange(W)[None]<464)&~((np.arange(W)[None]>418)&(np.arange(H)[:,None]>1262))).astype(np.float32); keep[:1085]=0; keep[1340:]=0; keep=cv2.GaussianBlur(cv2.dilate(keep,np.ones((3,3))),(0,0),.8)[...,None]
L_=paste(L,Q4,cap,disc((497,1231),103,105,0.),.62,(3,5,4,.5)); L=L*keep+L_*(1-keep)
quad=lambda xl,xr,yl,yr,hl,hr:[(xl,yl-hl/2),(xr,yr-hr/2),(xr,yr+hr/2),(xl,yl+hl/2)]
L=paste(L,Q4,(760,222,1482,411),quad(1362,1500,1417,1399,39,37),.8,(2,3,2.5,.45)); L=paste(L,Q4,(43,700,714,876),quad(228,372,2074,2032,40,36),.72,(2,3,2.5,.45))
tr=(748,726,1508,852); L=paste(L,Q4,tr,quad(399,490,1376,1369,17,16),.7,(1,2,2,.4)); L=paste(L,Q4,tr,quad(196,287,1396,1388,17,17),.7,(1,2,2,.4))
I=img(L); w=1000; U=I.crop((980,1270,1600,1830)); V=I.crop((60,1060,680,1460)); X=I.crop((100,1780,660,2140)); S=Image.new('RGB',(2050,1560),'white'); d=ImageDraw.Draw(S); S.paste(U.resize((1010,912),3),(0,80)); S.paste(V.resize((1010,652),3),(1040,80)); S.paste(X.resize((1010,649),3),(1040,752))
d.text((505,40),'Snapmaker U1',font=F(40),fill=(25,25,28),anchor='mm'); d.text((1545,40),'Bambu A1',font=F(40),fill=(25,25,28),anchor='mm')
c,m=Q4; b=cap; art_=Image.fromarray((c[b[1]:b[3],b[0]:b[2]]*255).clip(0,255).astype(np.uint8)[...,::-1].copy()); ma=Image.fromarray((m[b[1]:b[3],b[0]:b[2]]*255).astype(np.uint8)); S.paste(art_.resize((390,393),3),(60,1040),ma.resize((390,393),3)); d.text((255,1470),'C1  Spool cap',font=F(34),fill=(25,25,28),anchor='mm')
for b,y,t in(((760,222,1482,411),1050,'C2  Name plate'),(tr,1330,'C3  Gold trim')): a_=Image.fromarray((c[b[1]:b[3],b[0]:b[2]]*255).clip(0,255).astype(np.uint8)[...,::-1].copy()); ma=Image.fromarray((m[b[1]:b[3],b[0]:b[2]]*255).astype(np.uint8)); w_=460; h_=int(w_*(b[3]-b[1])/(b[2]-b[0])); S.paste(a_.resize((w_,h_),3),(520,y),ma.resize((w_,h_),3)); d.text((750,y+h_+36),t,font=F(34),fill=(25,25,28),anchor='mm')
S.crop((0,0,2050,1510)).save(R+'Wall-ideas-C.jpg',quality=93); I.save(R+'Wall-ideas-C-room.jpg',quality=92)
