"""cuts.py : the glued car cut open: lengthwise through the middle, across a front wheel, across the windows -> renders/Car-cut-open.jpg (each part its own colour, white line = room for the glue)."""
import numpy as np,manifold3d as mf,cv2; from PIL import Image,ImageDraw,ImageFont; S='projects/man_on_white_suv/car/sim/'
N=dict(front=(214,214,210),rear=(176,196,214),floor=(60,60,64),bumper=(20,20,22),rearglass=(20,20,22),bar=(120,128,136),railL=(20,20,22),railR=(20,20,22),windowL=(20,20,22),windowR=(20,20,22),lampL=(200,36,28),lampR=(200,36,28),emblem=(120,128,136),mirrorL=(150,150,150),mirrorR=(150,150,150),wheelFL=(90,90,96),wheelFR=(90,90,96),wheelBL=(90,90,96),wheelBR=(90,90,96),man=(40,90,170),base=(36,36,38))
M={n:(lambda z:mf.Manifold(mf.Mesh(z['v'].astype('f4'),z['f'].astype('u4'))))(np.load(S+n+'.npz')) for n in N}; F=lambda s,b=1:ImageFont.truetype('arialbd.ttf' if b else 'arial.ttf',s)
def cut(axis,at,box,k):                              # box = (u0,u1,z0,z1)
    im=Image.new('RGB',(int((box[1]-box[0])*k),int((box[3]-box[2])*k)),'white'); a=np.zeros((im.height*3,im.width*3,3),np.uint8)+255
    for n,m in M.items():
        q=m.translate((-at,0,0)).rotate((0,-90,0)) if axis=='x' else m.translate((0,-at,0)).rotate((90,0,0))      # x cut: (z,y) ; y cut: (x,z)
        for p in [q.slice(0).to_polygons()]:
            if not len(p): continue
            L=[]
            for c in p: u,w=(c[:,1],-c[:,0]) if axis=='x' else (c[:,0],c[:,1]); w=-w if axis=='y' else w*SG; L.append(np.round(np.c_[(u-box[0])*k*3,(box[3]-w)*k*3]*16).astype(np.int32))
            cv2.fillPoly(a,L,N[n],lineType=cv2.LINE_AA,shift=4)
    return Image.fromarray(cv2.resize(a,(im.width,im.height),interpolation=cv2.INTER_AREA))
b=M['front'].rotate((0,-90,0)).bounding_box(); SG=-1 if b[0]<-50 else 1; SG=-SG if True else SG
def ok(im): return im
T=[('Lengthwise, through the middle','x',14.,(-40,262,-16,172),6.2),('Joint of the two halves','x',14.,(108,154,14,96),14.),('Across a front wheel','y',41.,(-66,66,-16,106),15.6)]
A=[cut(a,at,bx,k) for t,a,at,bx,k in T]; w=1900; o=Image.new('RGB',(w,80+A[0].height+90+max(A[1].height,A[2].height)+40),'white'); d=ImageDraw.Draw(o); d.text((30,20),'Cut lengthwise: front half grey, back half blue',font=F(42),fill='black'); o.paste(A[0],((w-A[0].width)//2,80)); y=80+A[0].height+80; d.text((30,y-56),'Joint: tongue in slot',font=F(38),fill='black'); d.text((800,y-56),'Across the front wheels',font=F(38),fill='black'); o.paste(A[1],(20,y)); r=A[2]; r=r.resize((1080,int(r.height*1080/r.width))); o.paste(r,(780,y+130)); o=o.crop((0,0,w,2490)); o.save('projects/man_on_white_suv/renders/Car-cut-open.jpg',quality=92); print(o.size)
