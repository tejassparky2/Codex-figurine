"""tight_pic.py OUT : the small end does not go into the neck: scrape it, line it up, light push (owner 1 Jan 2027 23:xx, photo)"""
import sys,numpy as np; sys.path[:0]=['scripts','projects/couple_remote_bag/wob2']; import quick_render as Q,wob2 as q,manifold3d as mf; from PIL import Image,ImageDraw,ImageFont
PAL=['#E6BAA8','#E8A07A','#F04040']; M=mf.Manifold; f=lambda n:ImageFont.truetype('arialbd.ttf',n); R='#E02020'
def msh(m,k,L=.35): u=m.refine_to_length(L).to_mesh(); t=np.asarray(u.tri_verts); return np.asarray(u.vert_properties)[:,:3].astype(float),t,np.full(len(t),k)
def st(*G): V=np.vstack([g[0] for g in G]); n=np.cumsum([0]+[len(g[0]) for g in G]); return Q.Studio(V.astype('f4'),np.vstack([g[1]+n[i] for i,g in enumerate(G)]),np.concatenate([g[2] for g in G]),PAL,-1)
s0=q.spring(*q.SPR['2'])[0]; end=M.cube((20,q.HL-.1,20),True).translate((0,-q.HL/2-.15,2.4)); red=s0^end; rest=s0-end; sg=lambda m:m.rotate((90,0,0)).translate((0,0,0))
x,y=q.AX['m']; nk=q.neck('m'); sp=q.stand(s0,'m'); half=M.cube((60,60,140)).translate((x-30,y,40)); W,H=800,760; HD=176; I=Image.new('RGB',(3*W,H+HD+6),'white'); D=ImageDraw.Draw(I)
P=[(st(msh(red.translate((0,0,-2.4)).rotate((90,0,0)),2),msh(rest.translate((0,0,-2.4)).rotate((90,0,0)),1)),28,14,[-7,7,-6,6,-7,7],'Scrape the 4 long sides of the','small end with the cutter: 4.7 mm.'),
(st(msh(nk,0,.6),msh(sp.translate((0,0,7)),1)),0,62,[x-10,x+10,y-10,y+10,84,112],'Look in from the top: turn it until','the square sits over the square.'),
(st(msh(nk^half,0,.6),msh(sp,1)),0,4,[x-10,x+10,y-8,y+8,82,120],'It must slide in with a LIGHT push.','Too tight = scrape more.')]
for i,(s,yaw,el,bx,a,b) in enumerate(P):
    X=i*W; I.paste(s.shot(yaw,bx,W-16,H,elev=el,margin=.04),(X+8,HD)); D.ellipse((X+14,20,X+94,100),fill=R); D.text((X+54,60),str(i+1),font=f(56),fill='white',anchor='mm')
    for j,t in enumerate((a,b)):
        n=38
        while D.textlength(t,font=f(n))>W-122: n-=1
        D.text((X+108,20+48*j),t,font=f(n),fill='black')
    D.rectangle((X+3,3,X+W-3,H+HD+2),outline='#BBBBBB',width=3)
def arrow(a,b,w=14): a,b=np.array(a,float),np.array(b,float); d=(b-a)/np.linalg.norm(b-a); n=np.array([-d[1],d[0]]); D.line([tuple(a),tuple(b-d*30)],fill='#1B5FB8',width=w); D.polygon([tuple(b),tuple(b-d*42+n*26),tuple(b-d*42-n*26)],fill='#1B5FB8')
for a,b in eval(sys.argv[2]) if len(sys.argv)>2 else (): arrow(a,b)
I.save(sys.argv[1],quality=90); print(I.size)
