"""weigh_u1.py G.gcode : true weight and balance point of both coloured heads from the U1 G-code (Orca, relative or absolute E), back in the frame of the couple; swings a second for the three printed springs"""
import sys,re,math,json,numpy as np; sys.path[:0]=['projects/couple_remote_bag/wob2']; import wob2 as q
G=sys.argv[1]; O='projects/couple_remote_bag/wob2/u4/'; B=json.load(open(O+'boxes.json')); V=np.load(O+'n.npz')['v']; num=re.compile(r'([XYZEIJ])(-?\d*\.?\d+)'); bad=('Support','Support interface','Support transition','Brim','Skirt','Custom','Prime tower','Wipe tower',''); x=y=z=0.; typ=''; R=[]; h=.16; absE=False; eo=0.
for l in open(G,errors='ignore'):
    if l[0]==';':
        if l.startswith(';TYPE:'): typ=l[6:].strip()
        elif l.startswith(';Z:'): z=float(l[3:])
        elif l.startswith(';HEIGHT:'): h=float(l[8:])
    elif l.startswith('M82'): absE=True
    elif l.startswith('M83'): absE=False
    elif l.startswith('G92'):
        m=re.search(r'E(-?[\d.]+)',l); eo=float(m[1]) if m else eo
    elif l[:3] in('G1 ','G2 ','G3 '):
        d=dict(num.findall(l.split(';')[0])); X,Y=float(d.get('X',x)),float(d.get('Y',y)); e=0.
        if 'E' in d: e=float(d['E'])-(eo if absE else 0.); eo=float(d['E'])
        if e>0 and ('X' in d or 'Y' in d) and typ not in bad: R.append(((x+X)/2,(y+Y)/2,z-h/2,e))
        x,y=X,Y
R=np.array(R); m=R[:,3]*math.pi*1.75**2/4*1.24e-3; c0=np.array([(R[:,0].min()+R[:,0].max())/2-(V[:,0].min()+V[:,0].max())/2,(R[:,1].min()+R[:,1].max())/2-(V[:,1].min()+V[:,1].max())/2,0]); p=R[:,:3]-c0; cut=(V[:,0][V[:,0]<V[:,0].min()+43.2].max()+V[:,0][V[:,0]>V[:,0].min()+56].min())/2
for k,s in(('w',p[:,0]<cut),('m',p[:,0]>cut)):
    pp=p[s]-np.array(B[k]); mm=m[s]; W=mm.sum(); c=(mm[:,None]*pp).sum(0)/W; ax=np.array(q.AX[k])+q.HO[k]; r=pp-c; J=[(mm*(r[:,a]**2+r[:,b]**2)).sum() for a,b in((1,2),(0,2))]; hh=c[2]-(q.ZNK[k]-q.DW+q.LF/2)
    print(k,'weight %.1f g, balance beside the spring x %.2f y %.2f, %.1f over the spring middle'%(W,c[0]-ax[0],c[1]-ax[1],hh))
    for n,sp in q.SPR.items():
        d=q.spring(*sp)[1]; o=[]
        for K,Jm,e in((d['K1'],J[1],c[0]-ax[0]),(d['K2'],J[0],c[1]-ax[1])): w=W*9.81e-3; Ke=K-w*hh; o+=[math.sqrt(max(Ke,0)*1e-3/((Jm+W*hh*hh)*1e-9))/2/math.pi,math.degrees(w*e/Ke) if Ke>0 else 99]
        print('  spring',n,'side %.1f a second, hangs %.1f deg | front-back %.1f, hangs %.1f deg'%tuple(o))
