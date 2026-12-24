import json,os,numpy as np,matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
D='projects/studio_wall/w/s/'; J=json.load(open(D+'sign.json')); I=J['pieces']; V=[];F=[];L=[];n=0
for p in I:
    dy=-244 if p.startswith('word') else 0
    for k,c in enumerate(('black','brown','gold','light')):
        f=f'{D}{p}_{c}.npz'
        if os.path.exists(f): z=np.load(f); v=z['v']+np.r_[I[p]['centre'],0]+[0,dy,0]; V.append(np.c_[v[:,0],-v[:,2],v[:,1]]); F.append(z['f']+n); L.append(np.full(len(z['f']),k)); n+=len(v)
np.savez(D+'whole.npz',v=np.vstack(V),f=np.vstack(F),l=np.concatenate(L))
fig,a=plt.subplots(figsize=(9,11)); mm=lambda q,dy=0:np.array(q).T+np.array([[0],[dy]])
a.fill(*mm(J['back'][0]),color='#dcdcdc'); a.fill(*mm(J['word'][0],-244),color='#dcdcdc'); a.plot(*mm(J['back'][0]),color='#888'); a.plot(*mm(J['word'][0],-244),color='#888')
S={'A':(-113,104),'B':(87,104),'C':(-13,-118),'D':(-140,-254),'E':(130,-254)}
for k,(x,y) in S.items(): a.plot(x,y,'o',ms=13,color='#c0392b'); a.text(x,y,k,color='w',ha='center',va='center',fontsize=9,weight='bold')
def dim(p,q,t,off=(0,0),ha='center',va='bottom'):
    a.annotate('',p,q,arrowprops=dict(arrowstyle='<->',color='#1f4e79',lw=1.6)); a.text((p[0]+q[0])/2+off[0],(p[1]+q[1])/2+off[1],t,fontsize=13,color='#1f4e79',ha=ha,va=va,weight='bold')
dim((-113,122),(87,122),'20.0 cm',(0,3)); a.plot([-113,-113],[104,-300],':',color='#1f4e79',lw=1); a.plot([-113,150],[-118,-118],':',color='#1f4e79',lw=.8); a.plot([-215,190],[-254,-254],':',color='#1f4e79',lw=1); a.plot([-215,-113],[104,104],':',color='#1f4e79',lw=1)
dim((-113,-105),(-13,-105),'10.0 cm',(0,3)); dim((-75,104),(-75,-118),'22.2 cm',(4,20),'left'); dim((-205,104),(-205,-254),'35.8 cm',(4,0),'left'); dim((-140,-272),(-113,-272),'2.7 cm',(-2,-20)); dim((-113,-292),(130,-292),'24.3 cm',(0,-20))
a.set_xlim(-262,262); a.set_ylim(-322,185); a.set_aspect('equal'); a.axis('off'); a.set_title('Drill plan (seen from the front): 5 screws, A-B level, D-E level',fontsize=13); plt.tight_layout(); plt.savefig('projects/studio_wall/Y3D-Sign-drill-plan.png',dpi=90)
