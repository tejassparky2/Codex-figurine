"""heads_u1.py plate | paint IN OUT : both NEW heads (wob2.py, low spring) in full colour on one U1 plate, upright -> u4/n.npz (0 skin 1 black 2 white 3 red), boxes.json;
paint = no supports on the faces, none inside the neck wells; the same solid boxes as in the test heads (mass2.py: both about 20 g, weight right over the spring), infill only, walls stay"""
import sys,json,subprocess,numpy as np; W='projects/couple_remote_bag/wob2/'; O=W+'u4/'; MASS={'w':O+'w_box.json','m':W+'w/m_mass.json'}      # her box moved by mass4.py: the test head had a flat crown, the real one hung 2-3 deg to the front
if sys.argv[1]=='plate':
    V,F,L,n,x,B=[],[],[],0,0.,{}
    for k in 'wm':
        z=np.load(W+f'w/{k}_head.npz'); v=z['v'].astype(float); s=np.array([x-v[:,0].min(),-(v[:,1].min()+v[:,1].max())/2,-v[:,2].min()]); x+=np.ptp(v[:,0])+14; l=z['l'].astype(int).copy(); assert not (l==3).any(); l[l==4]=3; B[k]=s; V.append(v+s); F.append(z['f'].astype(np.int64)+n); L.append(l); n+=len(v)
    V=np.vstack(V); c=(V[:,0].min()+V[:,0].max())/2; V[:,0]-=c; F=np.vstack(F); L=np.concatenate(L); json.dump({k:(s-[c,0,0]).tolist() for k,s in B.items()},open(O+'boxes.json','w')); np.savez(O+'n.npz',v=V,f=F,l=L); print('plate',np.ptp(V,axis=0).round(1),'colours',np.unique(L,return_counts=True))
else:
    I,OUT=sys.argv[2:4]; s={k:np.array(q) for k,q in json.load(open(O+'boxes.json')).items()}; b=lambda k,q:','.join('%.2f'%(q[i]+s[k][i//2]) for i in range(6))
    face=[b('w',(-39,-5,-22,-9.5,81,113)),b('m',(13.5,45,-14,-2,100.5,132))]; under=[b('w',(-31,-17,-22,-12.5,86.5,93)),b('m',(21,33.5,-16,-6,103.5,112)),b('w',(-32.2,-10.4,-9.3,12.2,77.,96)),b('m',(17.8,39.,-4.7,16.4,100.8,120))]
    sol=[]
    for k in 'wm': q=np.array(json.load(open(MASS[k]))['box']); c=(q[:3]+q[3:])/2+s[k]; h=(q[3:]-q[:3])/2; sol.append('%shead=%s/0,0,1/%.2f,%.2f,%.2f'%(k,','.join('%.3f'%t for t in c),*((h[0],h[1],h[2]))))
    for a in ([sys.executable,'scripts/face_block.py',I,O+'n.npz',O+'tb.3mf',*('--box='+q for q in face),*('--under='+q for q in under)],[sys.executable,'projects/martial_girl_kick/ready/solid_boxes.py',O+'tb.3mf',OUT,O+'n.npz',*sol,'--infill-only']): subprocess.run(a,check=True)
