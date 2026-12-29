"""base_print.py : the base of order 61 for the A1: black block 15 mm high, just under the four shoes, places 1 mm deep for the soles, sloped front like the approved picture with a flat name strip (two white lines 0.6 mm proud, printed lying down) glued into its own place.
Text from base/text_local.txt (never pushed).  -> base/p/block_black, strip_black, strip_white .npz (plate positions), assembled.npz + fit.json"""
import sys, os, json, math; sys.path[:0]=['.','scripts','projects/couple_remote_bag/base']
import numpy as np, manifold3d as M
from PIL import Image, ImageDraw, ImageFont
from skimage import measure
B='projects/couple_remote_bag/base/'; D='projects/couple_remote_bag/heads/w/'; os.makedirs(B+'p',exist_ok=True); CS=M.CrossSection; J=M.JoinType.Round; M.set_circular_segments(96)
H,POCKET,CLEAR,RIM,TS,RAISE,GAP,CAP,LEAN=15.,1.,.35,3.,1.,.6,.12,4.2,1.6
mk=lambda v,f:M.Manifold(M.Mesh(np.asarray(v,np.float32),np.asarray(f,np.uint32))); S=[]; Z=[]
for n in ('w_body_u2.npz','m_body.npz'): z=np.load(D+n); v=z['v'].astype(float); lo=v[:,2].min(); v[:,2]-=lo; S.append(mk(v,z['f'])); Z.append((v,z['f'],z['l']))
sole=S[0].slice(.4)+S[0].slice(1.)+S[1].slice(.4)+S[1].slice(1.); x0,y0,x1,y1=sole.bounds(); print('shoes x %.1f..%.1f y %.1f..%.1f'%(x0,x1,y0,y1),'| bodies x',round(min(v[:,0].min() for v,_,_ in Z),1),round(max(v[:,0].max() for v,_,_ in Z),1))
BACK=5.; DP=y1-y0+2*RIM+BACK; cx,cy=(x0+x1)/2,(y0+y1+BACK)/2; r=2.5      # 5 mm more behind: a wobble head gets flicked, it fell backwards past 10 deg, now 14
def text(s,h):
    f=ImageFont.truetype('segoeuib.ttf',400); _,t,_,b=f.getbbox('HEVK'); xs=[0.]
    for a,c in zip(s,s[1:]+' '): xs.append(xs[-1]+f.getlength(a+c)-f.getlength(c)+30)
    im=Image.new('L',(int(xs[-1])+80,b-t+160),0); d=ImageDraw.Draw(im); [d.text((40+x,80-t),c,font=f,fill=255) for c,x in zip(s,xs)]; a=np.asarray(im)/255.; k=h/(b-t); P=[np.c_[c[:,1]*k,-c[:,0]*k][::3] for c in measure.find_contours(a,.5)]; c=CS(P,M.FillRule.EvenOdd).offset(.05,J); q=c.bounds(); return c.translate((-(q[0]+q[2])/2,(80+(b-t)/2)*k)),q[2]-q[0]
L=[l.strip() for l in open(B+'text_local.txt',encoding='utf8') if l.strip()]; T=[text(s,CAP) for s in L]; gap=1.9; let=T[0][0].translate((0,(CAP+gap)/2))+T[1][0].translate((0,-(CAP+gap)/2)); sw,sh=max(t[1] for t in T)+4.4,2*CAP+gap+2.2; print('lines %.1f and %.1f mm wide, strip %.1f x %.1f'%(T[0][1],T[1][1],sw,sh))
thin=[round(c.offset(-.35,J).area()/c.area(),2) for c,_ in T]; print('letter area that is left when 0.35 mm is taken off every side (stroke 0.7 or more):',thin)
W=max(x1-x0+2*RIM,sw+2*r+.6); print('block %.1f wide, %.1f deep'%(W,DP+LEAN+1.4))
rect=lambda w,d,rr:CS.square((w-2*rr,d-2*rr),True).offset(rr,J)
def slab(c,z,dy=0): return c.extrude(.01).translate((cx,cy+dy,z))
F0=LEAN+1.4                                              # the front foot stands further out than the top: sloped front as in the picture
block=M.Manifold.batch_hull([slab(rect(W-.5,DP+F0-.5,r-.25),0,-F0/2),slab(rect(W,DP+F0,r),.25,-F0/2),slab(rect(W,DP,r),H-.9),slab(rect(W-1.8,DP-1.8,r-.8),H-.01)])
block=block-sole.offset(CLEAR,J).extrude(5).translate((0,0,H-POCKET))
strip=rect(sw,sh,1.6).extrude(TS); letters=let.extrude(RAISE).translate((0,0,TS)); FH=H-.9-.25; ang=math.degrees(math.atan2(F0,FH)); zc=.25+FH/2
place=lambda m,dz=0.:m.translate((0,0,dz-TS)).rotate((90-ang,0,0)).translate((cx,cy-DP/2-F0/2,zc)) if False else m.translate((0,0,dz-TS)).rotate((90-ang,0,0)).translate((cx,cy-DP/2-F0*(1-(zc-.25)/FH),zc))
bed=rect(sw+2*GAP,sh+2*GAP,1.6+GAP).extrude(6).translate((0,0,0)); block=block-place(bed,0.); block=max(block.decompose(),key=lambda m:m.volume())
sa,la=place(strip),place(letters); print('strip in the block: overlap',round((block^sa).volume(),3),'mm3; open edges ok',block.status(),'| left over beside the strip up/down', round(H-.9-(zc+sh/2),1), round(zc-sh/2,1))
def save(n,m): u=m.to_mesh(); np.savez(B+'p/'+n+'.npz',v=np.asarray(u.vert_properties)[:,:3].astype(float),f=np.asarray(u.tri_verts).astype(np.int64),l=np.zeros(len(u.tri_verts),int)); print(n,[round(q,1) for q in m.bounding_box()],round(m.volume()/1000,2),'cm3')
save('block_black',block.translate((-cx,-cy+12,0))); y=-DP/2-F0+12-sh/2-7; save('strip_black',strip.translate((0,y,0))); save('strip_white',letters.translate((0,y,0)))
A=[(block,1),(sa,1),(la,2)]; V,F,Lb,n=[],[],[],0
for m,c in A: u=m.to_mesh(); v=np.asarray(u.vert_properties)[:,:3].astype(float); f=np.asarray(u.tri_verts).astype(np.int64); V.append(v[f].reshape(-1,3)); F.append(np.arange(3*len(f)).reshape(-1,3)+n); Lb.append(np.full(len(f),c)); n+=3*len(f)
for v,f,l in Z: V.append(v+[0,0,H-POCKET]); F.append(f+n); Lb.append(l); n+=len(v)
np.savez(B+'p/assembled.npz',v=np.vstack(V),f=np.vstack(F),l=np.concatenate(Lb)); json.dump(dict(block=[W,DP+F0,H],strip=[sw,sh],lean=ang,shift=[cx,cy],soles=H-POCKET),open(B+'p/fit.json','w'))
