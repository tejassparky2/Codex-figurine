"""badge_print.py GCODE OUT : the first badge as the printer lays it, seen from above (real line widths)"""
import re,sys,numpy as np; from PIL import Image,ImageDraw
x=y=z=0.; t=0; w=.42; typ=''; L=[]; C={1:(140,151,157),3:(20,20,22)}
for l in open(sys.argv[1],encoding='utf-8',errors='ignore'):
    if l.startswith(';Z:'): z=float(l[3:])
    elif l.startswith(';WIDTH:'): w=float(l[7:])
    elif l.startswith(';TYPE:'): typ=l[6:].strip()
    elif re.match(r'T\d\s*$',l): t=int(l[1])
    elif l.startswith(('G1','G0','G2','G3')):
        m=dict(re.findall(r'([XYE])(-?[\d.]+)',l)); nx,ny=float(m.get('X',x)),float(m.get('Y',y))
        if float(m.get('E',0))>0 and ('X' in m or 'Y' in m) and not re.search('ower|rim',typ): L.append((z,t,w,x,y,nx,ny))
        x,y=nx,ny
A=np.array(L); g=A[(A[:,0]<1.75)]; s=g[g[:,1]==1]; print('silver lines',len(s),'layers',np.unique(s[:,0]).round(2),'widths',np.unique(s[:,2].round(2))[:12]); xs=np.sort(s[:,3]); x0=xs[0]; cy=np.median(s[:,4]); cut=s[(s[:,3]<x0+9.5)]; cx=(cut[:,3].min()+cut[:,3].max())/2; cy=(cut[:,4].min()+cut[:,4].max())/2; k=90; I=Image.new('RGB',(int(10.4*k),int(7.6*k)),(245,245,243)); D=ImageDraw.Draw(I)
for z,t,w,a,b,c,d in sorted(map(tuple,g[(abs(g[:,3]-cx)<5)&(abs(g[:,4]-cy)<4)]),key=lambda r:r[0]):
    p=[((a-cx+5.2)*k,(cy-b+3.8)*k),((c-cx+5.2)*k,(cy-d+3.8)*k)]; D.line(p,fill=C.get(int(t),(200,0,0)),width=int(w*k)); [D.ellipse((q[0]-w*k/2,q[1]-w*k/2,q[0]+w*k/2,q[1]+w*k/2),fill=C.get(int(t),(200,0,0))) for q in p]
I.save(sys.argv[2],quality=92); print(I.size)
