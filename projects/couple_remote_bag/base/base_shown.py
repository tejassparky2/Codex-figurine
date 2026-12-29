"""base_shown.py : base of order 61 like the picture the customer saw (owner 2026-12-29 "Make base as same as we showed them"): long base with round ends, sides sloping in to the top, soft top edge, shoes on top, two white lines on the front.
The middle of the front is flat, so the name strip prints lying down (clean letters) and glues flat into its own place; the ends are half ellipses.  Sizes measured in that picture (figures 105 mm wide = 737 px): foot 111, top 102, height 24; then "Make little smaller" (owner 30 Dec): foot 104, top 97, height 20.
Text from base/text_local.txt (never pushed).  -> base/p/block_black, strip_black, strip_white .npz (plate positions), assembled.npz + fit.json"""
import sys, os, json, math; import numpy as np, manifold3d as M
from PIL import Image, ImageDraw, ImageFont
from skimage import measure
B='projects/couple_remote_bag/base/'; D='projects/couple_remote_bag/heads/w/'; os.makedirs(B+'p',exist_ok=True); CS=M.CrossSection; J=M.JoinType.Round; M.set_circular_segments(96)
H,WF,WT,DF,DT,FLAT=20.,104.,97.,40.,33.5,40.4; POCKET,CLEAR,TS,RAISE,GAP,CAP,TRACK=1.,.35,1.,.6,.12,4.4,5
mk=lambda v,f:M.Manifold(M.Mesh(np.asarray(v,np.float32),np.asarray(f,np.uint32))); S=[]; Z=[]
for n in ('w_body_u2.npz','m_body.npz'): z=np.load(D+n); v=z['v'].astype(float); v[:,2]-=v[:,2].min(); S.append(mk(v,z['f'])); Z.append((v,z['f'],z['l']))
sole=S[0].slice(.4)+S[0].slice(1.)+S[1].slice(.4)+S[1].slice(1.); x0,y0,x1,y1=sole.bounds(); cx,cy=(x0+x1)/2,(y0+y1)/2+.4; print('shoes x %.1f..%.1f y %.1f..%.1f'%(x0,x1,y0,y1))
def ring(w,d):                                         # flat front and back, half ellipses at the ends
    rx,ry=w/2-FLAT,d/2; a=np.linspace(-np.pi/2,np.pi/2,97); r=np.c_[FLAT+rx*np.cos(a),ry*np.sin(a)]; return CS([np.vstack([r,-r])],M.FillRule.NonZero)
Z1,RT=.25,2.2; tw=lambda z:(WF+(WT-WF)*(z-Z1)/(H-Z1),DF+(DT-DF)*(z-Z1)/(H-Z1)); lay=lambda w,d,z:ring(w,d).extrude(.004).translate((cx,cy,z))
L=[lay(WF-.5,DF-.5,0),lay(WF,DF,Z1)]
for a in np.linspace(0,np.pi/2,9): z=H-RT+RT*math.sin(a); w,d=tw(H-RT); q=2*RT*(1-math.cos(a)); L.append(lay(w-q-(WF-WT)*(z-H+RT)/H*.5,d-q-(DF-DT)*(z-H+RT)/H*.5,z-.004))
block=M.Manifold.batch_hull(L); low=(sole.offset(CLEAR,J)-ring(WT-2*RT,DT-2*RT).translate((cx,cy))).area(); print('part of the shoe places outside the flat top (must be 0):',round(low,2),'mm2'); block=block-sole.offset(CLEAR,J).extrude(5).translate((0,0,H-POCKET))
def text(s,h):
    f=ImageFont.truetype('segoeuib.ttf',400); _,t,_,b=f.getbbox('HEVK'); xs=[0.]
    for a,c in zip(s,s[1:]+' '): xs.append(xs[-1]+f.getlength(a+c)-f.getlength(c)+TRACK)
    im=Image.new('L',(int(xs[-1])+80,b-t+160),0); d=ImageDraw.Draw(im); [d.text((40+x,80-t),c,font=f,fill=255) for c,x in zip(s,xs)]; a=np.asarray(im)/255.; k=h/(b-t); P=[np.c_[c[:,1]*k,-c[:,0]*k][::3] for c in measure.find_contours(a,.5)]; c=CS(P,M.FillRule.EvenOdd).offset(-.25,J).offset(.28,J); q=c.bounds(); return c.translate((-(q[0]+q[2])/2,(80+(b-t)/2)*k)),q[2]-q[0]
T=[text(l.strip(),CAP) for l in open(B+'text_local.txt',encoding='utf8') if l.strip()]; gap=2.1; let=T[0][0].translate((0,(CAP+gap)/2))+T[1][0].translate((0,-(CAP+gap)/2)); sw,sh=max(t[1] for t in T)+2.8,2*CAP+gap+2.6; print('lines %.1f and %.1f mm wide, strip %.1f x %.1f, flat part of the front %.1f'%(T[0][1],T[1][1],sw,sh,2*FLAT))
print('letter area left when 0.35 mm is taken off every side:',[round(c.offset(-.35,J).area()/c.area(),2) for c,_ in T],'| pieces of white, and when they grow 0.2 mm (same = no letters run together):',[(len(c.decompose()),len(c.offset(.2,J).decompose())) for c,_ in T])
s=(DF-DT)/2/(H-Z1); ang=math.degrees(math.atan(s)); zc=(Z1+H-RT)/2+.2; yf=cy-DF/2+s*(zc-Z1); rect=lambda w,d,rr:CS.square((w-2*rr,d-2*rr),True).offset(rr,J); place=lambda m:m.translate((0,0,-TS)).rotate((90-ang,0,0)).translate((cx,yf,zc))
strip=rect(sw,sh,1.6).extrude(TS); letters=let.extrude(RAISE).translate((0,0,TS)); block=block-place(rect(sw+2*GAP,sh+2*GAP,1.6+GAP).extrude(6)); block=max(block.decompose(),key=lambda m:m.volume()); sa,la=place(strip),place(letters)
c=np.asarray(sa.to_mesh().vert_properties)[:,:3]; q=np.asarray(M.Manifold.batch_hull(L).to_mesh().vert_properties)[:,:3]; print('strip in its place: overlap',round((block^sa).volume(),3),'mm3, stands proud of the front',round((sa-M.Manifold.batch_hull(L)).volume()/(sw*sh),3),'mm; block',block.status())
def save(n,m): u=m.to_mesh(); np.savez(B+'p/'+n+'.npz',v=np.asarray(u.vert_properties)[:,:3].astype(float),f=np.asarray(u.tri_verts).astype(np.int64),l=np.zeros(len(u.tri_verts),int)); print(n,[round(q,1) for q in m.bounding_box()],round(m.volume()/1000,2),'cm3')
save('block_black',block.translate((-cx,-cy+14,0))); y=14-DF/2-sh/2-7; save('strip_black',strip.translate((0,y,0))); save('strip_white',letters.translate((0,y,0)))
V,F,Lb,n=[],[],[],0
for m,c in ((block,1),(sa,1),(la,2)): u=m.to_mesh(); v=np.asarray(u.vert_properties)[:,:3].astype(float); f=np.asarray(u.tri_verts).astype(np.int64); V.append(v[f].reshape(-1,3)); F.append(np.arange(3*len(f)).reshape(-1,3)+n); Lb.append(np.full(len(f),c)); n+=3*len(f)
for k,n0 in (('w','w_body_u2.npz'),('m','m_body.npz')):
    lo=np.load(D+n0)['v'][:,2].min()
    for nm in (n0,k+'_neck.npz',k+'_head_u1.npz'): z=np.load(D+nm); V.append(z['v']+[0,0,H-POCKET-lo]); F.append(z['f'].astype(np.int64)+n); Lb.append(z['l'].astype(int)); n+=len(z['v'])
np.savez(B+'p/assembled.npz',v=np.vstack(V),f=np.vstack(F),l=np.concatenate(Lb)); json.dump(dict(block=[WF,DF,H],strip=[sw,sh],lean=ang,shift=[cx,cy],soles=H-POCKET),open(B+'p/fit.json','w'))
