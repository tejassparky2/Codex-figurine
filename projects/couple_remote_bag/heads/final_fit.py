"""final_fit.py sim | lines : last check before printing, on the FINAL parts.
sim   = heads, holders (tested one and the thin spare), necks, bodies, base put together: overlap, air, free way in, lean
lines = the same holes and plugs measured in the sliced G-code (outer wall line centre -/+ half its width), so the air is the printed air"""
import sys, json, re, math, numpy as np, manifold3d as mf; sys.path[:0]=['projects/couple_remote_bag/heads']; import seat
R='projects/couple_remote_bag/'; D=R+'heads/w/'
def man(p): z=np.load(p); return mf.Manifold(mf.Mesh(z['v'].astype(np.float32),z['f'].astype(np.uint32)))
if sys.argv[1]=='sim':
    HD={k:man(D+k+'_head_u1.npz') for k in 'wm'}; BD={'w':man(D+'w_body_u2.npz'),'m':man(D+'m_body.npz')}; NK={k:man(D+k+'_neck.npz') for k in 'wm'}; lo={k:BD[k].bounding_box()[2] for k in 'wm'}; j=json.load(open(R+'base/p/fit.json')); base=man(R+'base/p/block_black.npz'); bb=base.bounding_box()
    thin=man(R+'heads/a1/w/q_plug1.npz'); q=thin.bounding_box(); thin=thin.translate((-(q[0]+q[3])/2,-(q[1]+q[4])/2,-q[5])).rotate((180,0,0))
    for k,n in (('w','HER'),('m','HIS')):
        x,y,zt,_=seat.SEATS[k]; pl={'tested holder':seat.plug(x,y,zt),'spare holder':thin.translate((x,y,zt+seat.FREE))}
        for a,p in pl.items(): print(n,a,'-> head: overlap on the way in',max(round((HD[k]^p.translate((0,0,-d))).volume(),3) for d in np.arange(0,14,1.)),'mm3, air',round(HD[k].min_gap(p,1),2))
        print(n,'neck -> body: overlap',max(round((BD[k]^NK[k].translate((0,0,d))).volume(),3) for d in np.arange(0,11,1.)),'air',round(BD[k].min_gap(NK[k],1),2),'| head to body and neck, standing still: air',round(HD[k].min_gap(BD[k]+NK[k],6),2),'| to the partner',round(HD[k].min_gap(BD['m' if k=='w' else 'w'],8),2))
    print('head to head',round(HD['w'].min_gap(HD['m'],20),1),'mm')
else:
    def load(p,z0,z1):
        t='';z=0.;x=y=0.;w=.42;O=[]
        for ln in open(p,errors='ignore'):
            if ln[0]==';':
                if ln.startswith((';TYPE:','; FEATURE:')): t=ln.split(':',1)[1].strip().lower()
                elif ln.startswith((';WIDTH:','; LINE_WIDTH:')): w=float(ln.split(':')[1])
                elif ln.startswith(';Z:'): z=float(ln[3:])
                elif ln.startswith('; Z_HEIGHT:'): z=float(ln.split(':')[1])
            elif ln[:3] in ('G1 ','G2 ','G3 ','G0 '):
                a=re.search(r' X([-\d.]+)',ln); b=re.search(r' Y([-\d.]+)',ln); e=re.search(r' E([-\d.]+)',ln); X=float(a[1]) if a else x; Yy=float(b[1]) if b else y
                if e and float(e[1])>0 and (a or b) and z0<=z<=z1 and 'outer wall' in t: O.append((x,y,X,Yy,w,z))
                x,y=X,Yy
        return np.array(O)
    def dia(O,c,lo,hi,inner):                          # printed diameter round c: inner = hole (line centre - w/2), else plug (+ w/2)
        r=[]
        for x,y,X,Y,w,z in O:
            for f in np.linspace(0,1,max(2,int(math.hypot(X-x,Y-y)/.3))): r.append((math.hypot(x+(X-x)*f-c[0],y+(Y-y)*f-c[1]),w))
        r=np.array(r); s=r[(r[:,0]>lo)&(r[:,0]<hi)]; v=s[:,0]+(-1 if inner else 1)*s[:,1]/2; return 2*np.median(v),len(s)
    j=json.load(open(R+'heads/u1/t0/boxes.json')); off=np.load(R+'heads/u1/t0/n.npz')['v']; ctr=(135.5-.5,136.)
    import zipfile
    def shift(tm,npz):                                 # model -> plate: from the 3MF itself
        z=zipfile.ZipFile(tm); m=z.read('3D/3dmodel.model').decode(); t=[float(q) for q in re.findall(r'<item [^>]*transform="([^"]+)"',m)[0].split()]; nm=[q for q in z.namelist() if q.startswith('3D/Objects/')][0]; b=z.open(nm).read(4000); v0=np.array([float(q) for q in re.search(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"',b).groups()]); return v0+np.array(t[9:])-np.load(npz)['v'][0]
    s=shift(R+'heads/u1/upright/Wobble-Heads-150mm-split-U1-upright-READY-v1.3mf',R+'heads/u1/t0/n.npz'); H=[]
    for k,n in (('w','HER'),('m','HIS')):
        x,y,zt,_=seat.SEATS[k]; a=np.array(j['shift'][k])+[j['x'],0,0]+s; c=(x+a[0],y+a[1]); z=zt+seat.FREE+a[2]; O=load(R+'heads/u1/t0/slice/plate_1.gcode',z+.3,z+1.7); H.append((n,)+dia(O,c,5.9,7.6,True))
    P=load(R+'heads/a1/w/s5/re/plate_1.gcode',.6,1.4); p=dia(P,(128.,128.+7),5.5,7.2,False); T=load(R+'heads/a1/w/s4/re/plate_1.gcode',2.,3.)
    print('spare holder printed %.2f mm (%d points)'%p)
    for n,d,c in H: print(n,'head: hole printed %.2f mm (%d points) -> air %.2f mm a side'%(d,c,(d-p[0])/2))
    j2=json.load(open(R+'heads/u2/t0/boxes.json')); s2=shift(R+'heads/u2/upright/Wobble-Bodies-150mm-split-U1-upright-READY-v1.3mf',R+'heads/u2/t0/n.npz')
    for k,n in (('w','HER'),('m','HIS')):
        x,y,zt,_=seat.SEATS[k]; z0,dd,o=seat.FOOT[k]; a=np.array(j2['shift'][k])+s2; c=(x+a[0],y+a[1]+o); z=z0-9.2+a[2]; O=load(R+'heads/u2/t0/slice/plate_1.gcode',z+1,z+4); d=dia(O,c,dd/2-.6,dd/2+.9,True); print(n,'body: hole for the neck stem printed %.2f mm (%d points), stem %.2f mm -> air %.2f mm a side'%(d[0],d[1],dd,(d[0]-dd)/2))
