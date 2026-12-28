"""name_plates.py : two printer name plates (owner 2026-12-29 "give numbers together with name plate for both printers nameplate be Sparky's U1 for A1 same with A1") in the style of the number discs, on one plate with two sets of the four big discs.
Plate 116 x 28 mm, corners 6, 1.2 mm thick: black 0.6, gold letters (Lora bold) + thin gold line 0.6 proud = ONE colour change for everything.  -> black_set.npz, gold_set.npz"""
import sys,numpy as np,cv2,trimesh,manifold3d as mf; from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,'projects/holder_numbers'); from discs import disc,T,B,G; D='projects/holder_numbers/'; W,Hh,R=116.,28.,6.
def line(t,cap,wmax):                                    # letters cap mm high (capital S), centred on the plate
    f=ImageFont.truetype('projects/packaging/fonts/Lora_wght.ttf',900); f.set_variation_by_axes([700]); i=Image.new('L',(8000,1600)); d=ImageDraw.Draw(i); x=300.
    for a in t: d.text((x,300),a,font=f,fill=255); x+=f.getlength(a)+900*.03                  # a little more air between the letters: gaps must stay open
    m=(np.array(i)>127).astype(np.uint8); u=ImageDraw.Draw(Image.new('L',(10,10))).textbbox((0,300),'U',font=f); k=min(cap/(u[3]-u[1]),wmax/(np.ptp(np.where(m.any(0))[0])+1)); xs=np.where(m.any(0))[0]; cx,cy=(xs[0]+xs[-1])/2,(u[1]+u[3])/2+1.6/k      # 1.6 mm up: p and y reach down
    cs,_=cv2.findContours(m,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE); P=[]
    for q in cs: q=cv2.approxPolyDP(q,1.,True)[:,0].astype(float); P.append(np.c_[(q[:,0]-cx)*k,-(q[:,1]-cy)*k]) if len(q)>3 else None
    return mf.CrossSection(P,mf.FillRule.EvenOdd)
def rr(w,h,r): return mf.CrossSection.square((w-2*r,h-2*r),True).offset(r,mf.JoinType.Round,2,96)
def plate(t):
    b=rr(W,Hh,R).extrude(B); q=line(t,13.,97.); ring=rr(W-1.4,Hh-1.4,R-.7)-rr(W-3.6,Hh-3.6,R-1.8); s=[w for w in np.arange(.3,1.6,.05) if q.offset(-w/2,mf.JoinType.Round,2,32).offset(w/2,mf.JoinType.Round,2,32).area()>.97*q.area()]; c=q.offset(.2,mf.JoinType.Round,2,32)
    bb=q.bounds(); print(t,'letters %.1f x %.1f mm'%(bb[2]-bb[0],bb[3]-bb[1]),'thinnest stroke about %.2f mm'%max(s,default=0),'to the gold line %.1f mm at the ends, %.1f below'%((W-3.6)/2-bb[2],(Hh-3.6)/2+bb[1]),'letters apart by 0.4 mm:',len(c.decompose())==len(q.decompose())); return b,(q+ring).extrude(G).translate((0,0,B))
K,A=[],[]
for row in range(2):                                     # one set of numbers + one name plate for each printer
    y=32-row*62.
    for n in range(4): b,g=disc('1234'[n],26.,14.5); s=((n-1.5)*30,y,0); K.append(b.translate(s)); A.append(g.translate(s))
    b,g=plate(('Sparky\u2019s U1','Sparky\u2019s A1')[row]); K.append(b.translate((0,y-30,0))); A.append(g.translate((0,y-30,0)))
for n,L in (('black_set',K),('gold_set',A)): L=[T(x) for x in L]; m=trimesh.util.concatenate(L); print(n,'closed',all(x.is_watertight for x in L),'cm3 %.2f'%(m.volume/1000),m.bounds.round(1).tolist()); np.savez(D+n+'.npz',v=m.vertices.astype(np.float64),f=m.faces.astype(np.int64),l=np.zeros(len(m.faces),int))
