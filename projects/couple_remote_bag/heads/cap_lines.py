"""cap_lines.py : cone hole of both heads as the U1 printed it (print lines of the heads file) against the cone cap as it will be printed (lines of Cone-Caps-U1 / -A1): room at every height."""
import re,json,zipfile,math,numpy as np,sys; sys.path[:0]=['projects/couple_remote_bag/heads']; import seat; R='projects/couple_remote_bag/heads/'
def load(p,want=('outer wall','overhang wall')):
    t='';z=x=y=0.;w=.42;O=[]
    for ln in open(p,errors='ignore'):
        if ln[:1]==';':
            if ln.startswith((';TYPE:','; FEATURE:')): t=ln.split(':',1)[1].strip().lower()
            elif ln.startswith((';WIDTH:','; LINE_WIDTH:')): w=float(ln.split(':')[1])
            elif ln.startswith((';Z:','; Z_HEIGHT:')): z=float(ln.split(':')[1])
        elif ln[:3] in('G1 ','G0 ','G2 ','G3 '):
            q=dict(re.findall(r' ([XYEIJ])(-?[\d.]+)',ln)); X,Y=float(q.get('X',x)),float(q.get('Y',y))
            if float(q.get('E',0))>0 and t in want and ('X' in q or 'Y' in q): O.append((x,y,X,Y,w,z,ln[1]!='1'))
            x,y=X,Y
    return np.array(O,float)
def rad(O,c,z,inner,rmax):
    s=O[(abs(O[:,5]-z)<.085)]; r=[]
    for x,y,X,Y,w,_,arc in s:
        for f in ([0,1] if arc else np.linspace(0,1,max(2,int(math.hypot(X-x,Y-y)/.3)))): r.append((math.hypot(x+(X-x)*f-c[0],y+(Y-y)*f-c[1]),w))
    r=np.array(r) if r else np.zeros((0,2)); r=r[r[:,0]<rmax]
    return (np.percentile(r[:,0],10)-np.median(r[:,1])/2 if inner else np.percentile(r[:,0],90)+np.median(r[:,1])/2) if len(r)>8 else np.nan
j=json.load(open(R+'u1/t0/boxes.json')); z_=zipfile.ZipFile(R+'u1/upright/Wobble-Heads-150mm-split-U1-upright-READY-v1.3mf'); t=[float(q) for q in re.findall(r'<item [^>]*transform="([^"]+)"',z_.read('3D/3dmodel.model').decode())[0].split()]; nm=[q for q in z_.namelist() if q.startswith('3D/Objects/')][0]; v0=np.array([float(q) for q in re.search(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"',z_.open(nm).read(4000)).groups()]); s=v0+np.array(t[9:])-np.load(R+'u1/t0/n.npz')['v'][0]
H=load(R+'u1/t0/slice/plate_1.gcode'); caps={'U1':(load(R+'a1/w/s_capU/re/plate_1.gcode'),135),'A1':(load(R+'a1/w/s_capA/re/plate_1.gcode'),128)}; S=2.2                    # cap stands on the holder, 2.2 mm over the seat
def capr(k,h): O,c=caps[k]; O=O[(O[:,0]>c)&(O[:,1]>c)&(O[:,2]>c)&(O[:,3]>c)]; zz=np.unique(O[:,5]); return rad(O,(c+8,c+8),zz[np.argmin(abs(zz-h))],False,9)
for k,n in (('w','HER'),('m','HIS')):
    x,y,zt,_=seat.SEATS[k]; a=np.array(j['shift'][k])+[j['x'],0,0]+s; c=(x+a[0],y+a[1]); z0=zt+seat.FREE+a[2]; zs=np.unique(H[:,5]); hole={}
    for h in np.arange(.5,8,.5): z=zs[np.argmin(abs(zs-(z0+h)))]; hole[h]=rad(H,c,z,True,7.4)
    print(n,'hole radius as printed',{float(h):round(float(r),2) for h,r in hole.items()})
    for m in caps:
        best=None
        for d in np.arange(-1.5,1.51,.02):          # push the cap up until its first line meets the hole
            g=[hole[h]-capr(m,h-S-d) for h in hole if h>=2.5 and .1<h-S-d<5.2 and np.isfinite(hole[h])]
            if len(g)>4 and min(g)<=0: break
            best=(d,g)
        print('   cap from the',m,'stops at %+.2f mm, room at the heights then'%best[0],[round(float(q),2) for q in best[1]])
