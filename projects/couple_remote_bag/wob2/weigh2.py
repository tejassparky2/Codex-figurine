"""weigh2.py G.gcode w|m : true weight and balance point of the test head, summed over its print lines (Bambu G-code), turned back into the frame of the couple"""
import sys,re,math,json,numpy as np; sys.path[:0]=['projects/couple_remote_bag/wob2']; import wob2 as q
G,k=sys.argv[1:3]; S=json.load(open(q.O+'plate_shift.json'))[k]; bad=('Support','Support interface','Support transition','Brim','Skirt','Custom','Prime tower',''); num=re.compile(r'([XYZEIJ])(-?\d*\.?\d+)'); x=y=z=0.; typ=''; R=[]; v=np.load(q.O+f'p_{k}head.npz')['v']; lo,hi=v.min(0)+[127,127,0],v.max(0)+[129,129,0]; h=.2
for l in open(G,errors='ignore'):
    if l[0]==';':
        if l.startswith('; FEATURE:'): typ=l[10:].strip()
        elif l.startswith('; Z_HEIGHT:'): z=float(l[11:])
        elif l.startswith('; LAYER_HEIGHT:'): h=float(l[15:])
    elif l[:3] in('G1 ','G2 ','G3 '):
        d=dict(num.findall(l.split(';')[0])); X,Y=float(d.get('X',x)),float(d.get('Y',y)); e=float(d.get('E',0))
        if e>0 and ('X' in d or 'Y' in d) and typ not in bad and lo[0]<(x+X)/2<hi[0] and lo[1]<(y+Y)/2<hi[1]: R.append(((x+X)/2-128,(y+Y)/2-128,z-h/2,e))
        x,y=X,Y
R=np.array(R); m=R[:,3]*math.pi*1.75**2/4*1.24e-3; p=R[:,:3]-S['t']; p=np.c_[p[:,0],-p[:,1],-p[:,2]]; W=m.sum(); c=(m[:,None]*p).sum(0)/W; ax=np.array(q.AX[k])+q.HO[k]; r=p-c; J=[(m*(r[:,a]**2+r[:,b]**2)).sum() for a,b in((1,2),(0,2))]; pz=q.ZNK[k]-q.DW+q.LF/2; hh=c[2]-pz
print(k,'true weight %.1f g, balance point beside the spring x %.2f y %.2f, %.1f over the spring middle, inertia %.0f %.0f'%(W,c[0]-ax[0],c[1]-ax[1],hh,*J))
for n,s in q.SPR.items():
    d=q.spring(*s)[1]; o=[]
    for K,Jm,e in((d['K1'],J[1],c[0]-ax[0]),(d['K2'],J[0],c[1]-ax[1])): w=W*9.81e-3; Ke=K-w*hh; o+=[math.sqrt(max(Ke,0)*1e-3/((Jm+W*hh*hh)*1e-9))/2/math.pi,math.degrees(w*e/Ke) if Ke>0 else 99]
    print('  spring',n,'side %.1f a second, hangs %.1f deg | front-back %.1f a second, hangs %.1f deg'%tuple(o))
