"""hook_steps.py OUT : his wire-hook idea in 4 pictures"""
import sys,math,numpy as np; OUT=sys.argv[1]; sys.path[:0]=['projects/couple_remote_bag/wob2']; import hook as h; src=open('projects/couple_remote_bag/wob2/steps2.py',encoding='utf-8').read().split('flat=[]')[0]; exec(src)
PAL.append('#2F8CE0'); col=lambda m,c=0:(lambda g:(g[0],g[1],np.full(len(g[1]),c)))(msh(m,c)); wr=lambda **k:(lambda a:(a[0],a[1],np.full(len(a[1]),6)))(h.wire(**k)); s=h.s
def rot(g,d): r=math.radians(d); R=np.array([[math.cos(r),-math.sin(r),0],[math.sin(r),math.cos(r),0],[0,0,1]]); return g[0]@R.T,g[1],g[2]
lo,hi=col(h.lowup),col(h.topdn); gel=[(5.2*math.cos(t),5.2*math.sin(t)) for t in np.radians(np.linspace(-14,-54,14))]; gv=h.tube(np.array([(x,y,s+.45) for x,y in gel]),.42,12); gel=(gv[0],gv[1],np.full(len(gv[1]),7))
x0,y0=x,y; z0=q.ZNK['m']-q.DW; unit=[lo,hi,wr()]; Y=-58
def slant(d,th): g=wr(fold=(0,0)); t=math.radians(th); v=g[0]-[d+4.1,0,.45]; v=np.c_[v[:,0]*math.cos(t)+v[:,2]*math.sin(t),v[:,1],-v[:,0]*math.sin(t)+v[:,2]*math.cos(t)]+[4.1,0,.45+s]; return v,g[1],g[2]
S=[(st([rot(wr(fold=(0,0)),Y)]),0,14,[-10,10,-9,9,-2,15],'Bend the last 5 mm of both','end rings straight out','(pliers).'),(st([rot(lo,Y),rot(slant(2.6,20),Y)]),0,20,[-10,10,-9,9,-6,19],'Hold it slanted and push the','wire out through the SMALL','hole. Then lay the ring down.'),(st([rot(g if g is lo or g is gel else up(g,0,0,s),Y) for g in [lo,wr(fold=(1,0)),gel]]),0,20,[-10,10,-9,9,-6,16],'Bend the wire back, flat on the','outside: it cannot go out.','A little gel on it (blue).'),(st([body,nk]+[up(g if g is lo or g is hi else up(g,0,0,s),x0,y0,z0+17) for g in unit]),20,14,[x0-26,x0+26,y0-18,y0+18,78,136],'Same on the other end. Round','peg in the neck, head on the','wide peg, turn it straight.')]
W,H=700,760; I=Image.new('RGB',(4*W,H+230),'white'); D=ImageDraw.Draw(I); f=lambda n:ImageFont.truetype('arialbd.ttf',n)
for i,(s_,yw,el,bxx,*T) in enumerate(S):
    X=i*W; I.paste(s_.shot(yw,bxx,W-16,H,elev=el,margin=.05),(X+8,222)); D.ellipse((X+14,16,X+94,96),fill='#E02020'); D.text((X+54,56),str(i+1),font=f(56),fill='white',anchor='mm')
    for j,t in enumerate(T):
        n=38
        while D.textlength(t,font=f(n))>W-122: n-=1
        D.text((X+108,18+60*j),t,font=f(n),fill='black')
    D.rectangle((X+3,3,X+W-3,H+227),outline='#BBBBBB',width=3)
I.save(OUT,quality=90); print(I.size)
