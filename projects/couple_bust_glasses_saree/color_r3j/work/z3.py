import sys; from pathlib import Path; import numpy as np
J=Path('projects/couple_bust_glasses_saree').resolve(); sys.path.insert(0,str(J/'color_r1/tools')); import rv
def load(ps):
    V=[];F=[];L=[];n=0
    for p in ps:
        z=np.load(p); l=z['l'].copy()
        if 'brush_gold' in z.files: l[z['brush_gold'].astype(bool)]=6
        V.append(z['v']);F.append(z['f'].astype(np.int64)+n);L.append(l);n+=len(z['v'])
    return rv.Look(np.vstack(V).astype(np.float32),np.vstack(F),np.concatenate(L))
g=J/'color_r3j/parts/groom.npz'; t=[]
A=load([J/'color_r3j/work/b_j3.npz']); B=load([J/'color_r3j/work/b_j4.npz']); BG=load([g,J/'color_r3j/work/b_j4.npz'])
for c,h,y,e in (((-.37,.2,36),8,30,0),((-.37,.2,36),8,30,15),((24,6.7,66.6),6,170,20),((24,6.7,66.6),6,200,30),((51.6,-40.6,41.9),4,0,0),((41.7,-41.5,63),4,-15,0),((10,10,30),25,200,0),((10,10,30),25,240,0)):
    for k,n in ((A,'before'),(B,'after'),(BG,'after couple')): t.append(rv.label(k.shot(np.array(c,float),h,y,e,430,mode='lit')[0].convert('RGB'),f'{n} {y} {e}'))
rv.grid(t,6).save(J/'color_r3j/work/z3.jpg',quality=90)
