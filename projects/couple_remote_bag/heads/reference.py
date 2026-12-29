"""reference.py : the new reference render of order 61 = the REAL parts (wobble heads, new face, base with text), soft studio light, plain white -> renders/Reference-new-front.jpg, Reference-new-sides.jpg"""
import sys; sys.path[:0]=['scripts','projects/couple_remote_bag/heads']
import numpy as np, quick_render as Q, pics, scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
from PIL import Image
LIP=sys.argv[1] if len(sys.argv)>1 else '#8D4931'; TAG=sys.argv[2] if len(sys.argv)>2 else 'new'; pics.pal=['#E6BAA8','#0E0E10','#FFFFFF','#01387B','#BB1E10',LIP,'#B9BDC4']; O='projects/couple_remote_bag/renders/'; B='projects/couple_remote_bag/base/w/'
P=[]
for k in 'wm':
    x,y,zt=pics.S[k]; h=pics.L(k+'_head')
    if k=='w':                                         # little skin island in the corner of her mouth
        v,f,l=h; c=v[f].mean(1); l=l.copy(); q=np.flatnonzero((l==0)&(np.linalg.norm(c-[-27,-12,84],axis=1)<4)); g=sp.coo_matrix((np.ones(3*len(q)),(np.repeat(np.arange(len(q)),3),f[q].ravel())),(len(q),len(v))).tocsr(); n,cc=connected_components(g@g.T,False); A=np.linalg.norm(np.cross(v[f[q,1]]-v[f[q,0]],v[f[q,2]]-v[f[q,0]]),axis=1)/2; S=np.bincount(cc,A); l[q[S[cc]<3]]=5; print('mouth corner patches',np.round(np.sort(S)[-4:],2)); h=(v,f,l)
    P+=[pics.L(k+'_body'),pics.L(k+'_neck'),h]
def nosole(M): v,f,l=M; k=v[f][:,:,2].max(1)>.36; return v,f[k],l[k]                    # the flat soles stand on the base: not drawn, else their edge looks frayed
P=[nosole(q) for q in P]
for n in ('base_black','base_white'): z=np.load(B+n+'.npz'); f=z['f']; P.append((z['v'][f].reshape(-1,3),np.arange(3*len(f)).reshape(-1,3),z['l'].astype(int)))      # every face its own corners: crisp letters
s=pics.studio(pics.join(P)); full=s.shot(0,None,1800,2300,margin=.03,elev=6)
if TAG!='new':                                          # one picture for the customer: the couple and her face big
    face=s.shot(0,(-40,0,-21,-2,62,117),1500,2060,margin=.03,elev=4); a=np.asarray(full).astype(float); g=np.clip((1800-np.arange(1800))/160,0,1)[None,:,None]; full=Image.fromarray((255-(255-a)*g).astype('u1'))      # soft right edge, no line between the two pictures
    o=Image.new('RGB',(3360,2300),'white'); o.paste(full,(0,0)); o.paste(face,(1830,120)); o.save(O+f'Couple-{TAG}.jpg',quality=95); print(o.size); sys.exit()
full.save(O+f'Reference-{TAG}-front.jpg',quality=95)
W,H=900,1150; o=Image.new('RGB',(3*W,H),'white'); [o.paste(s.shot(y,None,W,H,margin=.03,elev=6),(i*W,0)) for i,y in enumerate((35,-35,180))]; o.save(O+f'Reference-{TAG}-sides.jpg',quality=94); print(o.size)
