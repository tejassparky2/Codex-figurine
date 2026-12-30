"""weigh.py : the TRUE weight, balance point and inertia of both printed heads, summed over every plastic line of the G-code they were printed from (U1, 29 Dec, 10 % infill, 3 walls) instead of my estimate.
Saved in w/true_heads.json (grams, mm in the frame of the couple, inertia g mm2 about the balance point).  Spring plug of the head (seat.py) is added as printed plastic, the piece of spring and glue are not."""
import re,json,math,numpy as np
G='projects/couple_remote_bag/heads/u1/t0/slice/plate_1.gcode'; SKIP=('Support','Support interface','Prime tower','Brim','Skirt','Custom','Support transition','Wipe tower'); AF=math.pi*1.75**2/4*1.24e-3
S=[]; x=y=z=0.; h=.16; ok=False; num=re.compile(r'([XYZE])(-?\d*\.?\d+)')
for ln in open(G,errors='ignore'):
    c=ln[0]
    if c==';':
        if ln.startswith(';TYPE:'): typ=ln[6:].strip(); ok=typ not in SKIP; wall=typ=='Outer wall'
        elif ln.startswith(';Z:'): z=float(ln[3:])
        elif ln.startswith(';HEIGHT:'): h=float(ln[8:])
    elif c=='G' and ln[1] in '01' and ln[2]==' ':
        q=dict(num.findall(ln.split(';')[0])); X,Y=float(q.get('X',x)),float(q.get('Y',y)); e=float(q.get('E',0))
        if 'Z' in q and e==0: z=float(q['Z']) if False else z
        if ok and e>0 and ('X' in q or 'Y' in q): S.append((x,y,X,Y,z-h/2,e,wall))
        x,y=X,Y
S=np.array(S,float); print('lines',len(S),'top',S[:,4].max().round(2)); B=json.load(open('projects/couple_remote_bag/heads/u1/t0/boxes.json')); out={}
mid=S[:,:4:2].mean(1); w=S[S[:,6]==1]; xs=np.r_[w[:,0],w[:,2]]; cx=(xs.min()+xs.max())/2; ys=np.r_[w[:,1],w[:,3]]
D='projects/couple_remote_bag/heads/w/'
for k in 'wm':
    v=np.load(D+k+'_head_u1.npz')['v']; m=np.array(B['shift'][k]); lo=v[:,0].min()+m[0]+B['x']; hi=v[:,0].max()+m[0]+B['x']; g=S[(mid>cx+lo-3)&(mid<cx+hi+3)]; p=np.c_[(g[:,0]+g[:,2])/2,(g[:,1]+g[:,3])/2,g[:,4]]; a=g[g[:,6]==1]
    # where the piece lies on the plate: outer walls against the model (0.21 mm half line)
    o=np.array([(np.r_[a[:,0],a[:,2]].min()+np.r_[a[:,0],a[:,2]].max())/2-(v[:,0].min()+v[:,0].max())/2,(np.r_[a[:,1],a[:,3]].min()+np.r_[a[:,1],a[:,3]].max())/2-(v[:,1].min()+v[:,1].max())/2,m[2]]); q=p-o; M=g[:,5]*AF; W=M.sum(); cm=(q*M[:,None]).sum(0)/W; r=q-cm; L=g[:,2:4]-g[:,0:2]; J=(np.eye(3)*(M*(r**2).sum(1)).sum()-(r*M[:,None]).T@r)
    print(k,'weight %.2f g'%W,'balance point',cm.round(2),'outer wall width x',(np.r_[a[:,0],a[:,2]].max()-np.r_[a[:,0],a[:,2]].min()).round(2),'model',np.ptp(v[:,0]).round(2),'inertia',np.diag(J).round()); out[k]=dict(g=W,cm=cm.tolist(),J=J.tolist())
json.dump(out,open('projects/couple_remote_bag/twist/w/true_heads.json','w'))
import sys,runpy; sys.path[:0]=['projects/couple_remote_bag/heads']; sys.argv=['x']; H=runpy.run_path('projects/couple_remote_bag/heads/softer.py',run_name='x')['heads']()
for n in('HIM','HER'): (M,c,J),top,zt=H[n]; print('my estimate',n,round(M*1e3,2),'g',np.round(c,2),'inertia',np.diag(J).round() if J.ndim==2 else J,'top',top)
