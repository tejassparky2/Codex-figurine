"""pic_fit.py : flags in the bag from the front, one flag above its hole, and the pole end big: for the owner"""
import sys; sys.path[:0]=['scripts']; import numpy as np,quick_render as Q; from PIL import Image,ImageDraw,ImageFont; J='projects/golf_manager_200/'; g=np.load(J+'parts/a/flags_3d.npz'); b=np.load(J+'parts/b/bag.npz'); ft=np.load(J+'parts/b/foot.npz'); Q.shine(.3); C=['#01387B','#8D4931','#A9B1B5','#E8B923','#17171A','#4C2C21']; ld=lambda *q:(lambda n:(np.vstack([a[0] for a in q]).astype('f4'),np.vstack([a[1]+n[i] for i,a in enumerate(q)]).astype(np.int64),np.concatenate([a[2] for a in q]).astype(int)))(np.cumsum([0]+[len(a[0]) for a in q]))
B=(b['v']+[0,0,4.35],b['f'],b['l'].astype(int)); T=(ft['v'],ft['f'],np.full(len(ft['f']),4)); G=(g['v'],g['f'],np.where(g['l']==0,3,5)); w=g['v'][g['f']][:,:,2]; import scipy.sparse as sp,scipy.sparse.csgraph as cg; n=len(g['v']); K=cg.connected_components(sp.coo_matrix((np.ones(len(g['f'])*2),(np.r_[g['f'][:,0],g['f'][:,1]],np.r_[g['f'][:,1],g['f'][:,2]])),(n,n)),directed=False)[1]; 
top=max(set(K),key=lambda k:g['v'][K==k][:,2].max()); hi=g['v'][K==top][:,2].min()
mv=g['v'].copy(); own=g['v'][:,2]>152; own|=K==top; mv[own,2]+=26.; G2=(mv,g['f'],G[2])
F=ImageFont.truetype('arialbd.ttf',46); I=Image.new('RGB',(2700,1500),'white'); D=ImageDraw.Draw(I)
for x,wd,t,(v,f,l),bx,y,e in((0,1150,'Ready',ld(B,T,G),[-32,92,-26,26,-1,178],0,4),(1160,820,'Slides straight down',ld(B,T,G2),[-28,34,-20,20,66,125],155,38),(1990,700,'Flat back, one way only',ld(G2),[-14,2,6,13,76,92],155,-28)):
    S=Q.Studio(v,f,l,C,0); I.paste(S.shot(y,bx,wd,1370,elev=e,margin=.03),(x+5,110)); D.text((x+wd/2,55),t,font=F,fill='black',anchor='mm')
I.save(J+'renders/Golf-flags-in-bag.jpg',quality=92)
