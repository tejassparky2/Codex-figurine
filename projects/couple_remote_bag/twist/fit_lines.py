"""fit_lines.py : the twist lock from the PRINT LINES of the A1 file: does the holder go in, at which turn does it get tight, does it hold?  (grid 0.05 mm, height steps 0.04 mm)"""
import re,math,sys,numpy as np,cv2; sys.path[:0]=['projects/couple_remote_bag/twist','projects/couple_remote_bag/heads']; import twist as t
G='projects/couple_remote_bag/twist/w/s4/re/plate_1.gcode'; R=20.; n=280; L={}; z=x=y=0.; w=.42; h=.2; typ=''
for ln in open(G,errors='ignore'):
    if ln[:1]==';':
        if ln.startswith('; FEATURE:'): typ=ln[10:].strip()
        elif ln.startswith('; LINE_WIDTH:'): w=float(ln.split(':')[1])
        elif ln.startswith('; Z_HEIGHT:'): z=float(ln.split(':')[1])
        elif ln.startswith('; LAYER_HEIGHT:'): h=float(ln.split(':')[1])
    elif ln[:3] in('G1 ','G2 ','G3 '):
        q=dict(re.findall(r' ([XYEIJ])(-?[\d.]+)',ln)); X,Y=float(q.get('X',x)),float(q.get('Y',y))
        if float(q.get('E',0))>0 and ('X' in q or 'Y' in q) and z<8:
            if ln[1]=='1': pts=[(x,y),(X,Y)]
            else:
                cx,cy=x+float(q.get('I',0)),y+float(q.get('J',0)); a,b=math.atan2(y-cy,x-cx),math.atan2(Y-cy,X-cx); r=math.hypot(x-cx,y-cy); b=b+(2*math.pi if ln[1]=='3' and b<=a+1e-9 else 0)-(2*math.pi if ln[1]=='2' and b>=a-1e-9 else 0); pts=[(cx+r*math.cos(u),cy+r*math.sin(u)) for u in np.linspace(a,b,max(3,int(abs(b-a)*r/.15)))]
            L.setdefault(round(z,2),[]).append((pts,w,h))
        x,y=X,Y
def grid(px,py):                                          # layers of one piece as masks, list of (z bottom, z top, mask)
    o=[]
    for zz in sorted(L):
        m=np.zeros((n,n),np.uint8); hh=.16
        for pts,ww,h0 in L[zz]:
            p=(np.array(pts)-[128+px,128+py])*R+n/2
            if (np.abs(p-n/2)<n/2+20).all(): cv2.polylines(m,[np.round(p*16).astype(np.int32)],False,1,max(1,int(round(ww*R))),cv2.LINE_8,4); hh=h0
        if m.any(): o.append((zz-hh,zz,m))
    return o
def at(g,zc): return next((m for a,b,m in g if a<=zc<b),None)
S={'neck tight':(-22,16),'neck loose':(-7,16),'head tight':(9,16),'head loose':(26,16)}; H=[(a,b,m*(np.hypot(*np.mgrid[-n/2:n/2,-n/2:n/2])<5.0*R).astype(np.uint8)) for a,b,m in grid(-26+2*10.6,31)]; ZS=np.arange(.02,2.2,.04)
def ov(sg,ang,dz,rot=cv2.getRotationMatrix2D):
    A=rot(((n-1)/2,(n-1)/2),-ang,1); v=0
    for zc in ZS:
        a,b=at(H,zc),at(sg,zc+t.SEAT+dz)
        if a is not None and b is not None: v+=(cv2.warpAffine(a,A,(n,n),flags=cv2.INTER_NEAREST)&b).sum()
    return v/R/R*.04
for k,(px,py) in S.items():
    g=grid(px,py); print(k,'| going in (turn 0) mm3:',[round(ov(g,0,d),2) for d in(0.05,.5,1,1.6,2.2)],'| turning:',[(a,round(ov(g,a,.05),2)) for a in(8,16,24,28,32,36,40)],'| tight, pulled 0.3 mm:',round(ov(g,32,.35),2),'| not turned, pulled:',round(ov(g,0,.35),2))
