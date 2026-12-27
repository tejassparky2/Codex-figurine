import sys; sys.path.insert(0,'projects/holder_numbers'); from measure import *
def run(img,rim,hole,sets,crop,out):
    H,W=img.shape[:2]; v=img.copy()
    for f in(1380,1480,1580):
        q,e=joint(rim,hole,f,W,H); t=np.degrees(np.arccos(abs(cv2.Rodrigues(np.array([q[0],q[1],0.]))[0][2,2]))); s=f'f {f} err {e:.1f} px tilt {t:.0f} Z {q[4]:.0f} | spool hole {2*q[5]:.1f}'
        for n,P,off in sets:
            r=[face(q,P,f,W,H,o) for o in((0,0),(1.5,0),(-1.5,0),(0,1.5),(0,-1.5))]; D=[2*x[1] for x,_ in r]; s+=f' | {n}: {r[0][0][0]:.1f} in front, DIAM {D[0]:.1f} ({min(D):.1f}-{max(D):.1f}) err {r[0][1]:.1f}'
            if f==1480: [cv2.circle(v,tuple(int(z) for z in p),1,(0,255,0),-1) for p in proj(f,W,H,q[:2],q[2:5],r[0][0][2:],r[0][0][0],r[0][0][1])]; [cv2.circle(v,tuple(int(z) for z in p),3,(0,0,255),-1) for p in P]
        print(s)
        if f==1480: [cv2.circle(v,tuple(int(z) for z in p),1,(0,255,255),-1) for p in np.r_[proj(f,W,H,q[:2],q[2:5],(0,0),0,100),proj(f,W,H,q[:2],q[2:5],(0,0),q[6],q[5])] if abs(p).max()<5000]
    cv2.imwrite(out,v[crop[1]:crop[3],crop[0]:crop[2]])
T='C:/Users/tejas/AppData/Local/Temp/claude/s/807956082965/scratchpad/'
if sys.argv[1]=='a1':
    a=cv2.imread('projects/holder_numbers/w/a1_local.jpg'); b=cv2.GaussianBlur(a,(0,0),1.5).astype(int); rim=np.array([(100,400),(200,350),(337,334),(475,341),(625,394),(775,487),(831,541),(900,625),(956,731),(994,844),(1004,950),(975,1106),(912,1225),(837,1300),(744,1356),(200,1325),(300,1369),(81,1231)],float); hole=np.array([(440,779),(500,790),(560,830),(590,880),(596,930),(585,985),(550,1035),(495,1062)],float)
    sd=b[950:970,390:410].reshape(-1,3).mean(0); m=(np.abs(b-sd).max(-1)<34).astype(np.uint8); n,l=cv2.connectedComponents(m); m=cv2.morphologyEx((l==l[960,400]).astype(np.uint8),cv2.MORPH_OPEN,np.ones((9,9))); c=max(cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],key=len); h=cv2.convexHull(c)[:,0].astype(float); P=h[((h[:,0]<465)&(h[:,0]>345))|(h[:,1]>985)|((h[:,0]<318)&(h[:,1]>930))]
    run(a,rim,hole,[('grey face',P,0)],(200,700,700,1150),T+'fa.jpg')
else:
    u=cv2.imread('projects/holder_numbers/w/u1_local.jpg'); rim=np.array([(584,667),(605,507),(598,800),(637,900),(700,1000),(826,1100),(933,1133),(1027,1150),(1140,1133),(1247,1093),(1360,1040),(1480,953),(1560,873),(1653,733),(720,253),(873,93)],float); g=lambda L:np.array([(560+x/1.5,y/1.5) for x,y in L]); hole=g([(960,650),(975,740),(960,850),(910,960),(830,1040),(740,1060),(640,1040),(520,920)])
    k=lambda L:np.array([(950+(x-462)/2.57,500+(y-1441)/2.57) for x,y in L]); fl=k([(430,1500),(650,1262),(787,1370),(560,1660),(720,1570),(500,1345),(465,1625),(760,1300)]); up=k([(383,1560),(680,1222),(806,1370),(545,1672),(430,1390),(560,1262),(420,1640)])
    run(u,rim,hole,[('floor',fl,0),('recess edge',up,0)],(820,340,1260,760),T+'fu.jpg')
