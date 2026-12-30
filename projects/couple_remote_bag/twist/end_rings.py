"""end_rings.py : owner 30 Dec ~17:22, spring with both end rings bent closed but slanted -> renders/End-rings.jpg + the swing of HER head if her new head is made deep enough for the whole spring"""
import sys; OUT=sys.argv[1]; sys.path[:0]=['projects/couple_remote_bag/heads','projects/couple_remote_bag/twist']; import runpy,cv2,numpy as np; from PIL import Image,ImageDraw,ImageOps
sys.argv=['x',OUT]; O=runpy.run_path('projects/couple_remote_bag/twist/pull_steps.py',run_name='x'); card,tag,f,G,RED,L=[O[k] for k in('card','tag','f','G','RED','L')]; arr=L['arr']
i=np.array(ImageOps.exif_transpose(Image.open('docs/owner_photos_local_spring_2cm_2026-12-30.jpg')).convert('RGB')); k=i.shape[1]/1500; u,n=np.array([.632,.775]),np.array([.775,-.632]); a=np.array([300,1290.])*k; Le=530*k; W=1200; s=W/Le; H=int(245*k*s)
o=cv2.warpAffine(i,cv2.getAffineTransform(np.float32([a+n*140*k,a+u*Le+n*140*k,a-n*105*k]),np.float32([[0,0],[W,0],[0,H]])),(W,H),flags=cv2.INTER_CUBIC); q=(W/530)/(1500/620); T=lambda x,y:(x*q,(y-30*1500/620)*q+170)
A,d=card(170+H+20,'1','The middle is good. Only the two end rings\nstand slanted: the head would lean'); A.paste(Image.fromarray(o),(0,170))
for x0,y0,x1,y1 in((190,235,480,560),(960,125,1215,465)): d.ellipse((*T(x0,y0),*T(x1,y1)),outline=RED,width=10)
B,d=card(600,'2','Bend both end rings with pliers until the\nspring stands straight on the table'); 
def spr(cx,y0,y1,m,l=0,w=9): [d.ellipse((cx+l*(j/m)-85,y0+(y1-y0)*j/m-15,cx+l*(j/m)+85,y0+(y1-y0)*j/m+15),outline='#30343A',width=w) for j in range(m+1)]
for cx,l,c,t in((330,95,RED,'wrong: leans'),(850,0,G,'right: straight')): d.rectangle((cx-190,490,cx+230,510),fill='#B9BDC4'); spr(cx,474,240,6,l); d.text((cx+20,550),t,font=f(44),fill=c,anchor='mm')
z=Image.new('RGB',(W,A.height+B.height+20),'white'); z.paste(A,(0,0)); z.paste(B,(0,A.height+20)); z.save('projects/couple_remote_bag/renders/End-rings.jpg',quality=90); z.resize((780,int(z.height*.65))).save(OUT)
import twist as t; g=runpy.run_path('projects/couple_remote_bag/heads/softer.py',run_name='x'); Hh,run=g['heads'](),g['run']; se=1+t.SEAT+t.FH+.7+t.LD
print('HER new head 6 mm deeper, whole spring:',[(d0,N,round(float(r[0]),1),bool(r[4])) for d0,N in((.44e-3,6),(.46e-3,6),(.48e-3,6)) for r in[run(*Hh['HER'][0],Hh['HER'][1]-[1.4,0,se-6],Hh['HER'][2],d0,N,.0185,OD=7.55e-3)]])
