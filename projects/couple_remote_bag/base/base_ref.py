"""base_ref.py : black base with the two raised white lines on its sloped front, like the approved picture (for the reference render; the text is read from base/text_local.txt, never pushed) -> base/w/base_black.npz, base_white.npz"""
import os, math, numpy as np, manifold3d as mf
from PIL import Image, ImageDraw, ImageFont
from skimage import measure
B='projects/couple_remote_bag/base/'; os.makedirs(B+'w',exist_ok=True); M=mf.Manifold; CS=mf.CrossSection; mf.set_circular_segments(128)
CX,CY,TW,TD,BW,BD,H=5.5,2.,96.,40.,108.,48.,24.
RC=6.
pill=lambda w,d,z: M.extrude(CS.batch_hull([CS.circle(RC).translate((sx*(w/2-RC),sy*(d/2-RC))) for sx in (-1,1) for sy in (-1,1)]),.01).translate((0,0,z))
rim=lambda w,d,z: pill(w,d,z)
b=M.batch_hull([rim(BW-2,BD-2,0),rim(BW,BD,1.2),rim(TW,TD,H-1.6),rim(TW-1.2,TD-1.2,H-.6),rim(TW-3.2,TD-3.2,H-.01)])
def text(s,h):                                         # letters as outlines, corners rounded
    f=ImageFont.truetype('segoeuib.ttf',400); _,y0,_,y1=f.getbbox(s); xs=[0.]
    for a,b in zip(s,s[1:]+' '): xs.append(xs[-1]+f.getlength(a+b)-f.getlength(b)+30)
    im=Image.new('L',(int(xs[-1])+80,y1-y0+80),0); dr=ImageDraw.Draw(im); [dr.text((40+x,40-y0),c,font=f,fill=255) for c,x in zip(s,xs)]; a=np.asarray(im).astype(float)/255; k=h/(y1-y0); C=[]
    for c in measure.find_contours(a,.5): C.append(np.c_[(c[:,1]-40)*k,(y1-y0+40-c[:,0])*k][::3])
    cs=CS(C,mf.FillRule.EvenOdd); r=.22; cs=cs.offset(-r,mf.JoinType.Round).offset(r+.03,mf.JoinType.Round); q=cs.bounds(); return cs.translate((-(q[0]+q[2])/2,-(q[1]+q[3])/2)),q[2]-q[0]
L=[l.strip() for l in open(B+'text_local.txt',encoding='utf8') if l.strip()]; tilt=math.degrees(math.atan2((BD-TD)/2,H-2.8)); W=[]
for s,z in zip(L,(15.2,7.4)):
    t,w=text(s,4.5); y=-(BD/2-(z-1.2)*(BD-TD)/2/(H-2.8)); m=M.extrude(t,2.2).translate((0,0,-1.1)).rotate((90-tilt,0,0)).translate((0,y,z)); W.append(m); print(len(s),'letters, line',round(w,1),"mm wide, flat front",round(TW+(BW-TW)*(1-z/H)-2*RC,1))
w=M.batch_boolean(W,mf.OpType.Add); w=w-M.cube((400,400,400),True).translate((0,300-20.,0)) if False else w
for n,m in (('base_black',b-w),('base_white',w)):
    m=m.translate((CX,CY,-H+.3)); u=m.to_mesh(); f=np.asarray(u.tri_verts).astype(np.int64); np.savez(B+'w/'+n+'.npz',v=np.asarray(u.vert_properties)[:,:3].astype(float),f=f,l=np.full(len(f),1 if n=='base_black' else 2)); print(n,[round(q,1) for q in m.bounding_box()])
