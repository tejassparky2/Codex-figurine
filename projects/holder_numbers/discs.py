"""Number discs 1-4 for the ends of the spool holders (owner 2026-12-28: "it should fit and should not made hard to put or remove filament it should only fit in that space inside and should not disturb outside holders and no layers number normal").
Sizes measured from his photos (measure.py, w/fit2.py; ruler = the spool's 200 mm rim + its hole): A1 grey face 30.0 mm, U1 recess floor 24.6 mm (its edge about 28).
A1 disc 26.0 mm = 2 mm free all round (the three claws swing outside the face), U1 disc 23.4 mm = 0.6 free.  1.2 mm thick: black 0.6, plain gold number + thin gold ring 0.6 proud.  Back: 9 mm wide, 0.2 deep hollow over the small moulding pip.
-> black.npz, gold.npz (one plate, 8 discs), art.png"""
import numpy as np, cv2, trimesh, manifold3d as mf; from PIL import Image,ImageDraw,ImageFont
D='projects/holder_numbers/'; B,G=.6,.6
def digit(c,h):                                                     # outline of the sign's own letter (Lora bold), h mm high, centred
    f=ImageFont.truetype('projects/packaging/fonts/Lora_wght.ttf',1600); f.set_variation_by_axes([700]); i=Image.new('L',(2000,2400)); ImageDraw.Draw(i).text((300,200),c,font=f,fill=255); m=(np.array(i)>127).astype(np.uint8); ys,xs=np.where(m); k=h/(ys.max()-ys.min()+1); cx,cy=(xs.min()+xs.max())/2,(ys.min()+ys.max())/2
    cs,_=cv2.findContours(m,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE); P=[]
    for q in cs: q=cv2.approxPolyDP(q,1.2,True)[:,0].astype(float); P.append(np.c_[(q[:,0]-cx)*k,-(q[:,1]-cy)*k]) if len(q)>3 else None
    return mf.CrossSection(P,mf.FillRule.EvenOdd)
C=lambda r:mf.CrossSection.circle(r,180)
def disc(c,d,h):
    r=d/2; b=C(r).extrude(B)-C(4.5).extrude(.2); b=b^mf.Manifold.cylinder(B+1,r-.25,r+B+.75,180); g=(digit(c,h)+(C(r-.5)-C(r-1.6))).extrude(G).translate((0,0,B)); return b,g
def T(m): u=m.to_mesh(); return trimesh.Trimesh(u.vert_properties[:,:3],u.tri_verts,process=True)
if __name__=='__main__':
    import sys; big='--big' in sys.argv      # --big: only the four 26 mm discs (owner 2026-12-29: the big ones look good on the U1 too)
    K,A=[],[]
    for row,(d,h) in enumerate(((26.,14.5),) if big else ((26.,14.5),(23.4,12.8))):
        for n in range(4): b,g=disc('1234'[n],d,h); k=row*4+n; t=((k%2-.5)*29,(.5-k//2)*29,0) if big else ((k%3-1)*27,(1-k//3)*27,0); K.append(T(b.translate(t))); A.append(T(g.translate(t)))
    for n,L in(('black',K),('gold',A)): m=trimesh.util.concatenate(L); print(n,'closed',all(x.is_watertight for x in L),'bodies',sum(x.body_count for x in L),'cm3 %.2f'%(m.volume/1000),m.bounds.round(2).tolist()); np.savez(D+n+('_big' if big else '')+'.npz',v=m.vertices.astype(np.float64),f=m.faces.astype(np.int64),l=np.zeros(len(m.faces),int))
    for c in '1234': q=digit(c,12.8); w=[t for t in np.arange(.3,1.6,.05) if q.offset(-t/2,mf.JoinType.Round,2,32).area()>0 and q.offset(-t/2,mf.JoinType.Round,2,32).offset(t/2,mf.JoinType.Round,2,32).area()>.97*q.area()]; print('digit',c,'thinnest stroke about %.2f mm'%max(w,default=0))
