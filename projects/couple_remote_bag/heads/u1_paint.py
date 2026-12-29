"""u1_paint.py DIR IN OUT : no supports on the faces and none inside the neck holes; his head 50 % filled (heavier = slower wobble, 9.8 -> ~7.7 a second), hers stays at 10 %"""
import sys, json, subprocess, numpy as np
W,I,O=sys.argv[1:4]; j=json.load(open(W+'/boxes.json')); X=j['x']; s={k:np.array(q)+[X,0,0] for k,q in j['shift'].items()}
b=lambda k,q:','.join('%.2f'%(q[i]+s[k][i//2]) for i in range(6)); face=[b('w',(-39,-5,-22,-9.5,81,113)),b('m',(13.5,45,-14,-2,100.5,132))]; under=[b('w',(-31,-17,-22,-12.5,86.5,93)),b('m',(21,33.5,-16,-6,103.5,112)),b('w',(-31.5,-10.5,-9.3,11.7,79.9,106)),b('m',(17,37.7,-5.4,15.4,102.9,135))]
c=np.array([29.2,5.3,114.])+s['m']; h=(19,21,22)
for a in ([sys.executable,'scripts/face_block.py',I,W+'/n.npz',W+'/tb.3mf',*('--box='+q for q in face),*('--under='+q for q in under)],[sys.executable,'projects/martial_girl_kick/ready/solid_boxes.py',W+'/tb.3mf',O,W+'/n.npz','hishead=%s/0,0,1/%d,%d,%d'%(','.join('%.3f'%q for q in c),*h),'--infill-only','--density=50%']): subprocess.run(a,check=True)
