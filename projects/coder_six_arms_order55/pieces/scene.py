"""scene.py OUT.jpg [--parts man,console,...] name:yaw,elev:x,y,z:half ... : the whole set put together in the spool colours (no shots = front, right, back, left)"""
import sys, numpy as np; sys.path[:0]=['scripts','projects/coder_six_arms_order55/pieces']; import npz_store, quick_render as Q; from PIL import Image, ImageDraw
from pathlib import Path; from body import pose
J='projects/coder_six_arms_order55/pieces/'; HEX=['#DEA485','#0E0E10','#FFFFFF','#7FB2E5','#01387B','#8C979D','#D0201A','#0F7A4A','#1E8FD8','#FFCC33','#F1B3C0']
def load(parts=None):
    V,F,L=[],[],[]; n=0
    for k in parts or ['man','console','tile','tablet','bag','books','mug','base']:
        if not Path(J+k+'.npz').exists(): continue
        z=np.load(J+k+'.npz'); v,f,l=z['v'].astype(float),z['f'].astype(np.int64),z['l'].astype(int)
        if k in('console','tile','tablet','bag'): R,t=pose(k); v=v@R.T+t
        if k!='man': v=v[f].reshape(-1,3); f=np.arange(len(v)).reshape(-1,3)
        V.append(v); F.append(f+n); L.append(l); n+=len(v)
    return np.vstack(V).astype(np.float32),np.vstack(F),np.concatenate(L)
if __name__=='__main__':
    a=sys.argv[2:]; parts=a[a.index('--parts')+1].split(',') if '--parts' in a else None; shots=[s for s in a if s.count(':')==3]; S=Q.Studio(*load(parts),HEX,-1); T=[]
    for s in shots:
        m,ye,p,q=s.split(':'); y,e=map(float,ye.split(',')); p=[float(t) for t in p.split(',')]; q=float(q); T.append((m,S.shot(y,[p[0]-q,p[0]+q,p[1]-q,p[1]+q,p[2]-q,p[2]+q],700,700,margin=-.25,elev=e,fast=True)))
    if not shots: T=[(n,S.shot(y,None,900,1000,elev=5)) for n,y in (('Front',0),('Right',60),('Back',180),('Left',-60))]
    c=min(4 if not shots else 3,len(T)); w,h=T[0][1].size; o=Image.new('RGB',(c*w,-(-len(T)//c)*h),'white')
    for i,(m,im) in enumerate(T): o.paste(im,(i%c*w,i//c*h)); ImageDraw.Draw(o).text((i%c*w+8,i//c*h+4),m,fill='red')
    o.save(sys.argv[1],quality=93); print(sys.argv[1],o.size)
