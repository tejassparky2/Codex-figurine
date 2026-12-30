"""wobble_video.py OUT.mp4 : how both heads should move, NOW (measured speed) beside the 13 mm thin spring (calculated), same tap, real time.  First mode of softer.py: side shift + tilt; the picture layers are moved in 2D (front view)."""
import sys,math,subprocess,runpy; OUT=sys.argv[1]; sys.path[:0]=['scripts','projects/couple_remote_bag/heads','projects/couple_remote_bag/twist']; import numpy as np,cv2,pics,seat,quick_render as Q; from PIL import Image,ImageDraw,ImageFont; from scipy.linalg import eigh
sys.argv=['x']; import twist as t; g=runpy.run_path('projects/couple_remote_bag/heads/softer.py',run_name='x'); H=g['heads'](); Kf=g['K']; se=1+t.SEAT+t.FH+.7+t.LD; pal=['#E6BAA8','#141416','#F4F4F2','#14408C','#BB1E10','#B9BDC4']
def mode(n,d,N,L,OD,sh,ex):
    (M,cm,J),top,zt=H[n]; tp=top-[ex,0,sh]; h=(cm-tp)[2]*1e-3; m=np.array([[M,M*h],[M*h,J[1,1]*1e-6+M*h*h]]); k=Kf(d,N,L,OD); W=M*9.81; k[1,1]-=W*h; k-=W/L*np.array([[1.2,-L/10],[-L/10,2*L*L/15]]); w,v=eigh(k,m); Hh=(zt-tp[2])*1e-3; q=np.array([1.,Hh])@v[:,0]; return math.sqrt(w[0])/2/math.pi,q*v[0,0]/math.sqrt(w[0])*1e3,q*v[1,0]/math.sqrt(w[0]),tp      # swings/s, mm and rad per unit tap
P={k:pics.L(k) for k in('w_body','w_neck','w_head','m_body','m_neck','m_head')}; V=np.vstack([p[0] for p in P.values()]).astype('f4'); o=np.cumsum([0]+[len(p[0]) for p in P.values()]); F={k:p[1]+o[i] for i,(k,p) in enumerate(P.items())}; C={k:V[f].mean(1) for k,f in F.items()}
SZ=(760,1000); lock=None
def layer(keys,sel=None):
    global lock; f=np.vstack([F[k] if sel is None else F[k][sel(C[k],k)] for k in keys]); l=np.concatenate([P[k][2] if sel is None else P[k][2][sel(C[k],k)] for k in keys]); s=Q.Studio(V,f,l,pal,-1); r=s.shot(0,None,*SZ,elev=0,margin=.07,fast=True,lock=lock); lock=lock or s.last; m=np.array(s.shot(0,None,*SZ,elev=0,margin=.07,flat=True,lock=lock))[...,0]; global CC; CC=s.c; return np.array(r.convert('RGB')).astype('f4'),((m>0)&(m<100)).astype('f4')
full=layer(list(P)); LY={}
for k in'wm': y,zz=seat.SEATS[k][1],seat.SEATS[k][2]+1 if k=='w' else -99; LY[k]=(layer([k+'_head'],lambda c,_:(c[:,1]>=y+1.)|(c[:,2]<zz)),layer([k+'_head'],lambda c,_:(c[:,1]<y+1.)&(c[:,2]>=zz)))      # low hair always behind the arms
body=layer(['w_body','w_neck','m_body','m_neck']); th,tg=lock; pxmm=SZ[1]/2/(th*1400)
def px(X): e=np.asarray(X,float)-CC-tg; return SZ[0]/2+e[0]*pxmm,SZ[1]/2-e[2]*pxmm
def put(I,L,A): im=cv2.warpAffine(L[0]*L[1][...,None],A,SZ,flags=cv2.INTER_LINEAR); a=cv2.warpAffine(L[1],A,SZ,flags=cv2.INTER_LINEAR)[...,None]; return I*(1-a)+im
OLD={'HIM':mode('HIM',.66e-3,3.8,.0183,9.5e-3,0,0),'HER':mode('HER',.66e-3,3.8,.0183,9.5e-3,0,0)}; NEW={'HIM':mode('HIM',.46e-3,7,t.FREE*1e-3,7.55e-3,se,0),'HER':mode('HER',.46e-3,7,t.FREE*1e-3,7.55e-3,se,0)}
print({k:round(v[0],1) for k,v in OLD.items()},{k:round(v[0],1) for k,v in NEW.items()})
AMP={('HIM',0):None}; tap=math.radians(9)/abs(NEW['HIM'][2])                     # the tap that tips him 9 degrees on the new spring (he is free to 14)
def frame(D,cap,half,tm):
    I=np.full((SZ[1],SZ[0],3),255,'f4'); A={}
    for k,n in(('w','HER'),('m','HIM')):
        f,x,a,tp=D[n]; q=tap*(math.sin(2*math.pi*f*(tm-.6))*2**(-(tm-.6)/half[n]) if tm>.6 else 0.); lim=math.radians(cap[n]); s=min(1,lim/abs(a*tap)); cx,cy=px(tp); R=cv2.getRotationMatrix2D((cx,cy),-math.degrees(a*q*s),1); R[0,2]+=x*q*s*pxmm; A[k]=R
    for k in'wm': I=put(I,LY[k][0],A[k])
    I=put(I,body,np.float32([[1,0,0],[0,1,0]]))
    for k in'wm': I=put(I,LY[k][1],A[k])
    return I.clip(0,255).astype('u1')
fo=lambda s:ImageFont.truetype('arialbd.ttf',s); bar=Image.new('RGB',(1540,150),'white'); d=ImageDraw.Draw(bar); d.text((380,48),'NOW',font=fo(56),fill='#D02020',anchor='mm'); d.text((380,110),'fast and small (measured)',font=fo(36),fill='black',anchor='mm'); d.text((1160,48),'1.3 cm THIN SPRING',font=fo(56),fill='#0A7A3D',anchor='mm'); d.text((1160,110),'about 3 swings a second (calculated)',font=fo(36),fill='black',anchor='mm'); bar=np.array(bar)
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1540x1150','-r','60','-i','-','-c:v','libx264','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',OUT],stdin=subprocess.PIPE)
for i in range(60*6):
    tm=(i/60)%3 if i<180 else (i-180)/60; a=frame(OLD,{'HIM':2.6,'HER':1.0},{'HIM':.7,'HER':.4},tm); b=frame(NEW,{'HIM':9,'HER':8},{'HIM':2.3,'HER':2.3},tm); fr=np.full((1150,1540,3),255,'u1'); fr[:150]=bar; fr[150:,:760]=a; fr[150:,780:]=b; fr[150:,767:773]=200; p.stdin.write(fr.tobytes())
    if i in(0,40,46,52,58): Image.fromarray(fr).resize((770,575)).save(OUT[:-4]+f'_{i}.png')
p.stdin.close(); p.wait(); print('done')
