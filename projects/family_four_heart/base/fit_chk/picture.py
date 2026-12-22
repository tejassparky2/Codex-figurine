import sys; sys.path.insert(0,'projects/family_four_heart/base/fit_chk'); from cam import *; from top import cut
import cv2; from PIL import ImageDraw,ImageFont,ImageFilter
x=np.load('projects/family_four_heart/base/fit_chk/base_pose2.npy'); R_,_=cv2.Rodrigues(x[:3]); K=np.array([[x[6],0,750],[0,x[6],1000],[0,0,1.]])
proj=lambda X:(lambda q:q[:,:2]/q[:,2:]*x[6]+[750,1000])(X@R_.T+x[3:6])
im=np.asarray(Image.open('docs/owner_photos_local_family4_feet_a_2026-12-23.jpg').convert('RGB').resize((1500,2000))).astype(float); A=Image.fromarray(np.clip(im*1.7,0,255).astype('uint8')); d=ImageDraw.Draw(A)
Z=np.load(R+'base/assembled.npz'); off=Z['fig_off']
def seg(S,z,col,w):
    for a,b in S: p=proj(np.array([[a[0],a[1],z],[b[0],b[1],z]],float)); d.line([tuple(p[0]),tuple(p[1])],fill=col,width=w)
z=np.load(R+'ready/parts6/girl_uw.npz'); seg(cut(z['v']+off,z['f'],15.),15,'#00ff40',7)
def arrow(p,q,col,w=12):
    d.line([p,q],fill=col,width=w); v=np.array(p,float)-q; v/=np.linalg.norm(v); n=np.array([-v[1],v[0]]); d.polygon([tuple(q),tuple(np.array(q)+v*34+n*20),tuple(np.array(q)+v*34-n*20)],fill=col)
B,_=View(parts(['base','plaque','mom','girl']),1500,2000).draw(K,R_,x[3:6]); box=(330,560,1130,1360); a=A.crop(box); b=B.crop(box); f=ImageFont.truetype('arialbd.ttf',38); d=ImageDraw.Draw(a)
q=lambda p:(p[0]-330,p[1]-560)
arrow(q((1105,1010)),q((1035,1010)),'#ffe000'); d.text((455,735),'green = her place',fill='#00ff40',font=f,stroke_width=4,stroke_fill='black'); d.text((22,735),'mom: OK',fill='white',font=f,stroke_width=4,stroke_fill='black')
W=Image.new('RGB',(1620,870),'white'); W.paste(a,(0,70)); W.paste(b,(820,70)); d=ImageDraw.Draw(W); d.text((10,14),'Your photo: girl is about 4 mm too far out',fill='black',font=f); d.text((830,14),'How it should look: shoes touch',fill='black',font=f); W.save('projects/family_four_heart/base/fit_chk/Family4-girl-4mm.jpg',quality=92)
