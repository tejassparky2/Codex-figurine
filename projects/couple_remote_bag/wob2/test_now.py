"""test_now.py OUT : how to test the printed springs, 8 pictures in the colours of the printed test parts (white = car man, skin = him, red = her)"""
import sys,numpy as np; sys.path[:0]=['scripts','projects/man_on_white_suv/wob2','projects/couple_remote_bag/wob2']; import quick_render as Q,wob2 as q,man_low as c,manifold3d as mf; from PIL import Image,ImageDraw,ImageFont
PAL=['#E6BAA8','#17171A','#FFFFFF','#01387B','#BB1D11','#F4F4F2','#E8A07A','#C9CDD2']; M=mf.Manifold; f=lambda n:ImageFont.truetype('arialbd.ttf',n); up=lambda g,x=0,y=0,z=0:(g[0]+[x,y,z],g[1],g[2])
def msh(m,k,L=.6): u=m.refine_to_length(L).to_mesh(); t=np.asarray(u.tri_verts); return np.asarray(u.vert_properties)[:,:3].astype(float),t,np.full(len(t),k)
def ld(p,k=None): z=np.load(p); return z['v'].astype(float),z['f'].astype(int),(z['l'].astype(int) if k is None else np.full(len(z['f']),k))
def st(*G): V=np.vstack([g[0] for g in G]); n=np.cumsum([0]+[len(g[0]) for g in G]); return Q.Studio(V.astype('f4'),np.vstack([g[1]+n[i] for i,g in enumerate(G)]),np.concatenate([g[2] for g in G]),PAL,-1)
def one(m,i): p=sorted([a for a in m.decompose()],key=lambda a:(a.bounding_box()[0]+a.bounding_box()[3])/2); return p[i]
cs=one(c.ld(c.O+'p_springs.npz'),1); cs=cs.translate([-(cs.bounding_box()[k]+cs.bounding_box()[k+3])/2 for k in (0,1)]+[0])
cn,ch=c.ld(c.O+'neck.npz').simplify(.02),c.ld(c.O+'head.npz').translate((-c.HO[0],-c.HO[1],0)).simplify(.02); cn=c.ld(c.O+'p_neck.npz').simplify(.02) if 0 else cn^M.cube((25,60,60)).translate((-12.5,-20,60)); sp=q.spring(*c.SPR['2'])[0].translate((0,0,-2.45)).rotate((90,0,0)).translate((*c.AX,c.ZN-c.DW))
flat=[]
for i,n in enumerate('123'): m=q.spring(*q.SPR[n],notch=int(n))[0]; b=m.bounding_box(); flat.append(msh(m.translate((-(b[0]+b[3])/2+15*i-15,-(b[1]+b[4])/2,-b[2])),0,.4))
x,y=q.AX['m']; mb,mn,mh=ld(q.D+'m_body.npz'),ld(q.O+'m_neck.npz',0),up(ld(q.O+'m_head.npz',0),-q.HO['m'][0],-q.HO['m'][1]); ms=msh(q.stand(q.spring(*q.SPR['2'],notch=2)[0],'m'),6); xw,yw=q.AX['w']; wb,wh=ld(q.O+'w_body.npz'),up(ld(q.O+'w_head.npz',4),-q.HO['w'][0],-q.HO['w'][1]); ws=msh(q.stand(q.spring(*q.SPR['2'],notch=2)[0],'w'),6)
W,H=700,760; HD=176; I=Image.new('RGB',(4*W,2*(H+HD+6)),'white'); D=ImageDraw.Draw(I); R='#E02020'
def arrow(a,b,w=14): a,b=np.array(a,float),np.array(b,float); d=(b-a)/np.linalg.norm(b-a); n=np.array([-d[1],d[0]]); D.line([tuple(a),tuple(b-d*30)],fill=R,width=w); D.polygon([tuple(b),tuple(b-d*42+n*26),tuple(b-d*42-n*26)],fill=R)
def txt(x,y,t,n=40,fill='#111'): D.text((x,y),t,font=f(n),fill=fill,anchor='mm',stroke_width=5,stroke_fill='white')
P=[(st(msh(cs,5,.4)),0,62,[-9,9,-20,20,0,6],'Pull off the thin round discs','at BOTH ends of every spring.'),
(st(*flat),0,20,[-25,25,-14,14,0,7],'White: number is on the block.','Skin: thin = 1, thick = 3. Write it.'),
(st(msh(cn,5),msh(sp.translate((0,0,20)),5,.4)),25,20,[-16,16,-12,24,70,130],'WHITE: small end down into the','white neck. No glue.'),
(st(msh(cn,5),msh(sp,5,.4),msh(ch.translate((0,0,14)),5)),25,6,[-26,26,-26,32,70,150],'White head on, push down.','Glasses to the front.'),
(st(msh(cn,5),msh(sp,5,.4),msh(ch,5)),25,4,[-30,30,-26,32,70,138],'ONE tap at the side. Count the','seconds. Then spring 2, then 3.'),
(st(up(mn,0,0,0),up(ms,0,0,20)),20,50,[x-15,x+15,y-15,y+15,76,128],'SKIN: take the tube with the','SQUARE hole. Small end down.'),
(st(mb,mn,ms,up(mh,0,0,16)),20,8,[x-26,x+26,y-20,y+20,76,152],'Tube into his body, skin head on.','ONE tap, same as before.'),
(st(wb,ws,up(wh,0,0,18)),15,6,[xw-28,xw+28,yw-20,yw+22,40,140],'HER: red head on her new body,','same skin spring. ONE tap.')]
for i,(s,yaw,el,bx,a,b) in enumerate(P):
    X,Y=i%4*W,i//4*(H+HD+6); I.paste(s.shot(yaw,bx,W-16,H,elev=el,margin=.04),(X+8,Y+HD)); D.ellipse((X+14,Y+20,X+94,Y+100),fill=R); D.text((X+54,Y+60),str(i+1),font=f(56),fill='white',anchor='mm')
    for j,t in enumerate((a,b)):
        n=36
        while D.textlength(t,font=f(n))>W-122: n-=1
        D.text((X+108,Y+20+48*j),t,font=f(n),fill='black')
    D.rectangle((X+3,Y+3,X+W-3,Y+H+HD+2),outline='#BBBBBB',width=3)
for l in open(sys.argv[2],encoding='utf-8') if len(sys.argv)>2 else (): 
    t=l.split('|'); (arrow(eval(t[1]),eval(t[2])) if t[0]=='a' else txt(*eval(t[1]),t[2].strip(),int(t[3]) if len(t)>3 else 40))
I.save(sys.argv[1],quality=90); print(I.size)
