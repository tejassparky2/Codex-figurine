"""Owner 2026-12-28: "For that spool thing it's not possible to always keep putting it when I put different color" -> a small cap that stays on the printer's own holder, smaller than the spool hole.  -> Wall-ideas-C2.jpg (local)"""
src4=open('projects/studio_wall/w/ideas_v4.py',encoding='utf-8').read(); exec(src4[:src4.index("A=[(((176")]); t=src4[src4.index("quad=lambda"):src4.index("I=img(L); w=1000")]
c,m=Q4; cx_,cy_,r_=385,310,96; y0,x0=cy_-100,cx_-100; hub=c[y0:y0+200,x0:x0+200].copy(); yy2,xx2=np.mgrid[0:200,0:200]; rd=np.hypot(xx2-100,yy2-100); al=np.clip(r_-rd+.5,0,1).astype(np.float32); ringm=np.clip(1-abs(rd-(r_-7))/7*1.0,0,1)**.35*(abs(rd-(r_-7))<7); hz=.78+.5*np.clip(((100-yy2)*.75+(100-xx2)*.5)/r_,-.6,.8); gold=np.array([.13,.66,.88]); dark=np.array([.13,.13,.13]); out=(rd>80)&(rd<=r_-13); hub[out]=dark
hub=np.where(ringm[...,None]>0,np.clip(gold*(hz*ringm)[...,None],0,1),hub).astype(np.float32); HB=(hub,al); bx_=(0,0,200,200)
def disc(c,a,b_,s): return [(c[0]+a*u,c[1]+s*a*u+b_*v) for u,v in((-1,-1),(1,-1),(1,1),(-1,1))]
L=BASE.copy()
for c_,a,b_,s in(((1050,1444),18,24,.3),((1128,1648),20,26,.35)): L=paste(L,HB,bx_,disc(c_,a,b_,s),.8,(2,3,2,.4))
for c_,r in(((509,1243),20),((176,1249),23)): L=paste(L,HB,bx_,disc(c_,r,r,0),.72,(2,3,2,.4))
exec(t); I=img(L); U=I.crop((980,1270,1600,1830)).resize((1010,912),3); V=I.crop((60,1060,680,1460)).resize((1010,652),3); S=Image.new('RGB',(2050,1000),'white'); d=ImageDraw.Draw(S); S.paste(U,(0,80)); S.paste(V,(1040,80))
d.text((505,40),'Snapmaker U1',font=F(40),fill=(25,25,28),anchor='mm'); d.text((1545,40),'Bambu A1',font=F(40),fill=(25,25,28),anchor='mm'); S.paste(Image.fromarray((hub*255).clip(0,255).astype(np.uint8)[...,::-1].copy()).resize((230,230),3),(1090,750),Image.fromarray((al*255).astype(np.uint8)).resize((230,230),3))
d.multiline_text((1360,865),'Small Y cap on the holder itself.\nIt stays on, the spool slides over it.',font=F(34),fill=(25,25,28),anchor='lm',spacing=12); S.save(R+'Wall-ideas-C2.jpg',quality=93)
