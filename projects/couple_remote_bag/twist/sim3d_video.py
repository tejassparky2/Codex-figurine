"""sim3d_video.py OUT.mp4 [frames] : the 3D simulation of sim3d.py as a film: real parts, real time, swings counted.  Left = now, right = 1.3 cm thin spring, same finger tap."""
import sys,subprocess,time,math; A=sys.argv[1:]; sys.path[:0]=['scripts','projects/couple_remote_bag/heads','projects/couple_remote_bag/twist']; sys.argv=['x']
import numpy as np,pics,quick_render as Q,sim3d as Z; from PIL import Image,ImageDraw,ImageFont
Q.whiten(); pal=['#E6BAA8','#141416','#F4F4F2','#14408C','#BB1E10','#B9BDC4']; K=['w_body','w_neck','m_body','m_neck','w_head','m_head']; Pt=[pics.L(k) for k in K]; o=np.cumsum([0]+[len(p[0]) for p in Pt]); V=np.vstack([p[0] for p in Pt]).astype('f4'); F=np.vstack([p[1]+o[i] for i,p in enumerate(Pt)]); L=np.concatenate([p[2] for p in Pt])
st=Q.Studio(V,F,L,pal,-1,sm=1024); fn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); N=np.stack([sum(np.bincount(F[:,k],fn[:,j],len(V)) for k in range(3)) for j in range(3)],1); N=(N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-20)).astype('f4')
SZ=(760,880); T,FP=9.,60; n=int(A[1]) if len(A)>1 else int(T*FP); step=int(Z.FPS/FP); t0=.8
SC=[{k:Z.OLD(k).tap(Z.P0,Z.DR,T) for k in('HIM','HER')},{k:Z.NEW(k).tap(Z.P0,Z.DR,T) for k in('HIM','HER')}]; RG={'HER':slice(o[4],o[5]),'HIM':slice(o[5],o[6])}
def shot(sc,tm):
    with st.ctx:
        for k,r in RG.items(): X,R=sc[k].move(V[r],sc[k].q(tm-t0)); st.vb.write(X.astype('f4').tobytes(),r.start*12); st.nb.write((N[r]@R.T).astype('f4').tobytes(),r.start*12)
    return np.array(st.shot(-16,None,*SZ,elev=7,margin=.09,ss=1 if n>5 else 2,fast=True,lock=st.LK).convert('RGB'))
st.LK=None; st.shot(-16,None,*SZ,elev=7,margin=.09,fast=True); st.LK=st.last
# swings and size at every moment
def track(h): X=np.array([h.move(h.pt,q)[0] for q in h.o]); m=int(Z.FPS/(h.w[0]/2/math.pi)*1.1); a=np.array([Z.pp(X[max(0,i-m//2):i+m//2+1]) for i in range(0,len(X),step)]); return a,h.w[0]/2/math.pi
TR=[{k:track(h) for k,h in s.items()} for s in SC]; fo=lambda s:ImageFont.truetype('arialbd.ttf',s)
def frame(i):
    tm=i/FP; im=Image.new('RGB',(1540,1260),'white'); d=ImageDraw.Draw(im)
    for j,(s,x0,ti,c) in enumerate(((SC[0],0,'NOW','#D02020'),(SC[1],780,'1.3 cm THIN SPRING','#0A7A3D'))):
        im.paste(Image.fromarray(shot(s,tm)),(x0,90)); d.text((x0+380,48),ti,font=fo(54),fill=c,anchor='mm')
        for y,k in((1010,'HER'),(1100,'HIM')): a,f=TR[j][k]; e=max(0,tm-t0); v=a[min(int(e*FP),len(a)-1)] if tm>t0 else 0; end=next((q for q in range(len(a)) if a[q]<1.),len(a))/FP; sw=0 if tm<=t0 else int(f*min(e,end)); still=e>end; d.text((x0+30,y),k,font=fo(42),fill='black',anchor='lm'); d.rounded_rectangle((x0+150,y-24,x0+150+int(v*13),y+24),6,fill=c); d.text((x0+165+int(v*13),y),f'{v:.0f} mm',font=fo(36),fill='black',anchor='lm'); d.text((x0+735,y),f'{sw} swings'+(', stops' if still else ''),font=fo(42),fill='black',anchor='rm')
    d.line((770,20,770,1150),fill='#C8CCD0',width=4); d.text((770,1205),f'{max(0,tm-t0):.1f} seconds after one tap   |   bar = how far the top of the head moves',font=fo(36),fill='#444',anchor='mm'); return im
if n<=5:
    q=time.time(); I=[frame(int(x*FP)) for x in(0,t0+.09,t0+.2,3.)[:n]]; print('s per frame',(time.time()-q)/len(I)); z=Image.new('RGB',(1540*2,1260*2)); [z.paste(x,((k%2)*1540,(k//2)*1260)) for k,x in enumerate(I)]; z.resize((1540,1260)).save(A[0][:-4]+'.png')
else:
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1540x1260','-r',str(FP),'-i','-','-c:v','libx264','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',A[0]],stdin=subprocess.PIPE); [p.stdin.write(np.array(frame(i)).tobytes()) for i in range(n)]; p.stdin.close(); p.wait(); print('done',n)
