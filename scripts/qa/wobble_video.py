"""wobble_video.py VIDEO OUT.npy PLOT.png : how fast does a wobble head swing in the owner's video?  Tracks a PURPLE head (hue 118-160; change it for another colour) and prints the strongest swing per second.
First use 29 Dec 2026: heated spring, test head 10 g: 11.7 swings a second, dies out in about 3 s."""
import cv2, numpy as np, sys
c=cv2.VideoCapture(sys.argv[1]); fps=c.get(cv2.CAP_PROP_FPS); R=[]
while True:
    ok,f=c.read()
    if not ok: break
    f=cv2.resize(f,(480,854)); h=cv2.cvtColor(f,cv2.COLOR_BGR2HSV); m=((h[...,0]>118)&(h[...,0]<160)&(h[...,1]>70)).astype(np.uint8); m[:270]=0; m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((5,5),np.uint8)); n,l,s,ct=cv2.connectedComponentsWithStats(m)
    if n<2: R.append((np.nan,)*4); continue
    i=1+s[1:,4].argmax(); x,y,w,hh,a=s[i]; top=(l==i)[y:y+max(hh//4,1)]; tx=np.nonzero(top)[1].mean(); R.append((ct[i][0],ct[i][1],tx,y))
R=np.array(R); t=np.arange(len(R))/fps; print('fps',round(fps,2),'frames',len(R)); np.save(sys.argv[2],R)
q=R[:,2]; q=np.where(np.isfinite(q),q,np.nanmedian(q))
from scipy.signal import find_peaks, detrend
for a,b in ((0,2.4),(2.9,4.9),(5.4,8.5),(3,8.6)):
    s=(t>=a)&(t<b); y=detrend(q[s]-np.convolve(q[s],np.ones(31)/31,'same')); n=8192; F=np.abs(np.fft.rfft(y*np.hanning(len(y)),n)); fr=np.fft.rfftfreq(n,1/fps); k=(fr>1.2)&(fr<20); print(f'{a}-{b}s strongest wobble {fr[k][F[k].argmax()]:.2f}/s, swing max {np.ptp(y):.0f} px of head width ~260')
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as p; p.figure(figsize=(14,5)); p.plot(t,R[:,2],lw=1); p.plot(t,R[:,0],lw=1); p.plot(t,R[:,3],lw=.8); p.legend(['top x','centre x','top y']); p.xticks(np.arange(0,10,.5)); p.grid(); p.savefig(sys.argv[3],dpi=80)
