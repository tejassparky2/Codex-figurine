"""weigh_low.py G.gcode : true weight and balance of the test head from its print lines (Bambu), in the frame of the man; swings a second and hang for his three springs"""
import sys,re,math,json,numpy as np; sys.path[:0]=['projects/man_on_white_suv/wob2']; import man_low as c; q=c.q
S=json.load(open(c.O+'shift.json'))['t']; bad=('Support','Support interface','Support transition','Brim','Skirt','Custom','Prime tower',''); num=re.compile(r'([XYZEIJ])(-?\d*\.?\d+)'); x=y=z=0.; typ=''; R=[]; v=np.load(c.O+'p_head.npz')['v']; lo,hi=v.min(0)+[127,127,0],v.max(0)+[129,129,0]; h=.2
for l in open(sys.argv[1],errors='ignore'):
    if l[0]==';':
        if l.startswith('; FEATURE:'): typ=l[10:].strip()
        elif l.startswith('; Z_HEIGHT:'): z=float(l[11:])
        elif l.startswith('; LAYER_HEIGHT:'): h=float(l[15:])
    elif l[:3] in('G1 ','G2 ','G3 '):
        d=dict(num.findall(l.split(';')[0])); X,Y=float(d.get('X',x)),float(d.get('Y',y)); e=float(d.get('E',0))
        if e>0 and ('X' in d or 'Y' in d) and typ not in bad and lo[0]<(x+X)/2<hi[0] and lo[1]<(y+Y)/2<hi[1]: R.append(((x+X)/2-128,(y+Y)/2-128,z-h/2,e))
        x,y=X,Y
R=np.array(R); m=R[:,3]*math.pi*1.75**2/4*1.24e-3; p=R[:,:3]-S; p=np.c_[p[:,0],-p[:,1],-p[:,2]]; W=m.sum(); g=(m[:,None]*p).sum(0)/W; ax=np.array(c.AX)+c.HO; r=p-g; J=[(m*(r[:,a]**2+r[:,b]**2)).sum() for a,b in((1,2),(0,2))]; hh=g[2]-c.PV[2]
print('true weight %.1f g, balance beside the spring x %.2f y %.2f, %.1f over the spring middle'%(W,g[0]-ax[0],g[1]-ax[1],hh))
for n,s in c.SPR.items():
    d=q.spring(*s)[1]; o=[]
    for K,Jm,e in((d['K1'],J[1],g[0]-ax[0]),(d['K2'],J[0],g[1]-ax[1])): w=W*9.81e-3; Ke=K-w*hh; o+=[math.sqrt(max(Ke,0)*1e-3/((Jm+W*hh*hh)*1e-9))/2/math.pi,math.degrees(w*e/Ke) if Ke>0 else 99]
    print('  spring',n,'side %.1f a second, hangs %.1f deg | front-back %.1f, hangs %.1f deg'%tuple(o))
