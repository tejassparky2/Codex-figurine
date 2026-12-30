"""metal_steps.py OUT : the 7 x 12.5 kit spring in its two printed holders, 3 pictures (owner 31 Dec 02:50 "Will metal springs get hold on those things easily for dry test?")"""
import sys,math,numpy as np; sys.argv,OUT=[sys.argv[0]],sys.argv[1]; sys.path[:0]=['projects/couple_remote_bag/wob2']; src=open('projects/couple_remote_bag/wob2/steps2.py',encoding='utf-8').read().split('flat=[]')[0]; exec(src)
cyl=q.cyl; a,b=q.PU[0]/2,q.PU[1]/2; c=q.PL[0]/2; s,gr=1.2,2.0; cap=cyl(9.4,gr+s,0)-(cyl(7.7,gr+1,-1)-cyl(5.5,gr+3,-2))
top=cap+(q.bx(a,b,gr+s-.05,gr+s+q.HU-1)+q.bx(a,b,gr+s+q.HU-1.01,gr+s+q.HU,a-.6,b-.6)); low=cap+((q.bx(c,c,gr+s-.05,gr+s+q.HL-1)+q.bx(c,c,gr+s+q.HL-1.01,gr+s+q.HL,c-.6,c-.6))^q.dia(gr,9))
def coil(L=13.2,R=3.25,r=.25,n=7,m=1300,k=10):
    t=np.linspace(0,n,m); z=r+(L-2*r)*np.interp(t,[0,1,n-1,n],[0,.05,.95,1]); C=np.c_[R*np.cos(2*math.pi*t),R*np.sin(2*math.pi*t),z]; T=np.gradient(C,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; N=np.c_[np.cos(2*math.pi*t),np.sin(2*math.pi*t),0*t]; B=np.cross(T,N); u=np.linspace(0,2*math.pi,k,endpoint=False)
    V=(C[:,None]+r*(np.cos(u)[None,:,None]*N[:,None]+np.sin(u)[None,:,None]*B[:,None])).reshape(-1,3); i=np.arange(m-1)[:,None]*k; j=np.arange(k)[None]; j2=(j+1)%k; F=np.concatenate([np.stack([i+j,i+j2,i+k+j],-1).reshape(-1,3),np.stack([i+j2,i+k+j2,i+k+j],-1).reshape(-1,3)]); return V,F,np.full(len(F),6)
G=7; PAL.append('#2F8CE0'); ring=msh(cyl(7.5,.5,0)-cyl(5.7,1,-.2),G); lo=low.rotate((180,0,0)).translate((0,0,gr+s)); hi=top.translate((0,0,s+13.2-gr))        # groove floor of the low one = s
S1=[up(msh(top.rotate((180,0,0)),0),-8,0,gr+s),up(ring,-8,0,s+.9),up(msh(lo,0),8,0,0),up(ring,8,0,s+.9)]; Sp=up(coil(),0,0,s); S2=[msh(lo,0),Sp,up(msh(hi,0),0,0,0)]
z0=q.ZNK['m']-q.DW; un=[up(g,x,y,z0) for g in S2]; body3=[body,nk]+[up(g,0,0,18) for g in un]
W,H=760,800; I=Image.new('RGB',(3*W,H+230),'white'); D=ImageDraw.Draw(I); f=lambda n:ImageFont.truetype('arialbd.ttf',n)
S=[(st(S1),0,38,[-15,15,-7,7,-6,5],'A little gel (blue) in the','ring groove of both holders.','Not on the pegs.'),(st(S2),0,10,[-10,10,-6,6,-6,23],'Spring stands in both grooves,','straight. Let the gel dry.','No gel on the middle rings.'),(st(body3),20,14,[x-26,x+26,y-18,y+18,78,136],'Small peg into the neck, then','his head on the wide peg.','NO glue here.')]
for i,(s_,yw,el,bx,*T) in enumerate(S):
    X=i*W; I.paste(s_.shot(yw,bx,W-16,H,elev=el,margin=.05),(X+8,222)); D.ellipse((X+14,16,X+94,96),fill='#E02020'); D.text((X+54,56),str(i+1),font=f(56),fill='white',anchor='mm')
    for j,t in enumerate(T):
        n=40
        while D.textlength(t,font=f(n))>W-122: n-=1
        D.text((X+108,18+60*j),t,font=f(n),fill='#C01818' if t.startswith(('No','NO')) else 'black')
    D.rectangle((X+3,3,X+W-3,H+227),outline='#BBBBBB',width=3)
I.save(OUT,quality=90); print(I.size)
