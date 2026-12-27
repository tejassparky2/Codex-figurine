"""Side by side (owner 2026-12-27 "Place y left and your3d next to y"): big Y left, Yours3D + tagline right of it.  The printed parts stay as they are, only their places on the wall change.
  python projects/studio_wall/w/side.py mid|foot      -> w/s/side_<kind>.npz (as whole2.npz) + w/s/side_<kind>.json (places) ; then  w/film.py 2 430 600 1700 side_<kind>
mid = word + tagline in the middle of the Y's height, clear of its arm;  foot = tagline ends level with the foot of the Y, the word tucked under the right arm."""
import json,os,sys,numpy as np,trimesh
D='projects/studio_wall/w/s/'; kind=sys.argv[1]; J=json.load(open(D+'sign.json')); I=J['pieces']; T=J['tagline']; GAPM,GAPF=45.,42.
Yb=np.array([I[p]['bounds'] for p in I if p in('stem','arm_left','arm_right')]); Y=[Yb[:,0].min(),Yb[:,1].min(),Yb[:,2].max(),Yb[:,3].max()]
Lb=np.array([I[p]['bounds'] for p in I if p.startswith('letter')]); tg=np.array([p for w in T['words'] for g in w['outline'] for h in g for p in h]); W=[min(Lb[:,0].min(),tg[:,0].min()),tg[:,1].min(),max(Lb[:,2].max(),tg[:,0].max()),Lb[:,3].max()]
back=np.array(J['back'][0]); 
if kind=='mid': dx=Y[2]+GAPM-W[0]; dy=(Y[1]+Y[3])/2-(W[1]+W[3])/2
else:
    dy=Y[1]-T['base']; top=W[3]+dy                                    # base line of the tagline on the foot of the Y
    P=np.vstack([back+(np.roll(back,-1,0)-back)*t for t in np.linspace(0,1,40)]); dx=P[P[:,1]<top+GAPF*.6][:,0].max()+GAPF-W[0]
dx,dy=round(dx),round(dy); print('Y',np.round(Y),'word+tagline',np.round(W),'shift',round(dx,1),round(dy,1))
V=[];F=[];L=[];n=0
def put(v,f,k):
    global n; V.append(np.c_[v[:,0],-v[:,2],v[:,1]]); F.append(f+n); L.append(np.full(len(f),k)); n+=len(v)
for p in I:
    for k,c in enumerate(('black','brown','gold','light')):
        f=f'{D}{p}_{c}.npz'
        if os.path.exists(f): z=np.load(f); w=p.startswith('letter'); put(z['v']+np.r_[I[p]['centre'],0]+[dx if w else 0,dy if w else 0,0 if w else 20],z['f'],k)
for i,w in enumerate(T['words']):
    for k,c in ((0,'black'),(2,'gold')): z=np.load(f'{D}tag{i}_{c}.npz'); put(z['v']+np.r_[w['centre'],0]+[dx,dy,0],z['f'],k)
x0,x1=Y[0],W[2]+dx; y0,y1=min(Y[1],W[1]+dy),max(Y[3],W[3]+dy); m=45; B=[x0-m,y0-m,x1+m,y1+m]; b=trimesh.creation.box((B[2]-B[0],B[3]-B[1],4)); put(b.vertices+[(B[0]+B[2])/2,(B[1]+B[3])/2,-2],b.faces,4)
V=np.vstack(V)[np.vstack(F)].reshape(-1,3); np.savez(D+f'side_{kind}.npz',v=V,f=np.arange(len(V)).reshape(-1,3),l=np.concatenate(L))
json.dump(dict(board=B,dx=dx,dy=dy,size=[x1-x0,y1-y0],split_x=W[0]+dx-GAPF/2,Y=Y,W=W),open(D+f'side_{kind}.json','w'),default=float); print('whole sign %.0f x %.0f mm'%(x1-x0,y1-y0))

if kind!='mid' and 'plan' not in sys.argv: raise SystemExit
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig,a=plt.subplots(figsize=(15,7.2)); C='#1f4e79'; base=I['letter0']['bounds'][1]+dy; x0=I['letter0']['bounds'][0]+dx; a.fill(*back.T,color='#dcdcdc'); a.plot(*back.T,color='#888')
for g in J['letters']+[q for w in T['words'] for q in w['outline']]:
    for h in g: h=np.array(h+[h[0]]); a.plot(h[:,0]+dx,h[:,1]+dy,color='#b8860b',lw=1.4)
for k,(x,y) in {'A':(-113,104),'B':(87,104),'C':(-13,-118)}.items(): a.plot(x,y,'o',ms=15,color='#c0392b'); a.text(x,y,k,color='w',ha='center',va='center',fontsize=10,weight='bold')
def dim(p,q,t,tx,ty,ha='center'): a.annotate('',p,q,arrowprops=dict(arrowstyle='<->',color=C,lw=1.6)); a.text(tx,ty,t,fontsize=14,color=C,ha=ha,va='center',weight='bold')
dim((-113,124),(87,124),'20.0 cm',-13,136); dim((-80,104),(-80,-118),'22.2 cm',-74,-40,'left'); dim((-113,-100),(-13,-100),'10.0 cm',-66,-88)
a.plot([87,x0+500],[104,104],':',color=C,lw=1); a.plot([x0-12,x0+510],[base,base],'--',color=C,lw=1); a.plot([x0,x0],[base-88,116],':',color=C,lw=1); a.plot([-13,x0],[-118,-118],':',color=C,lw=1)
dim((x0+512,104),(x0+512,base),'%.1f cm'%((104-base)/10),x0+520,(104+base)/2,'left'); dim((-13,-130),(x0,-130),'%.1f cm'%((x0+13)/10),(x0-13)/2,-143); tb=T['base']+dy
a.plot([x0-12,x0+510],[tb,tb],'--',color=C,lw=1); dim((x0+512,base),(x0+512,tb),'%.1f cm'%((base-tb)/10),x0+520,(base+tb)/2,'left')
for i in range(7): x=I[f'letter{i}']['bounds'][0]+dx; a.text(x+4,92,'%.1f'%((x-x0)/10),fontsize=11,color=C); a.plot([x,x],[86,100],color=C,lw=1)
a.text(x0,tb-45,'numbers over the letters: left edge of each letter, in cm from the start of the word',fontsize=11,color=C)
a.set_xlim(-190,x0+590); a.set_ylim(-185,180); a.set_aspect('equal'); a.axis('off'); a.set_title('Seen from the front: big Y on 3 screws (A and B level), Yours3D and the tagline taped on the right',fontsize=14); plt.tight_layout(); plt.savefig(f'projects/studio_wall/Y3D-Sign-side-by-side-plan.png',dpi=90); print('word starts %.1f cm right of C, stands %.1f cm under the A-B line; tagline %.1f cm under that'%((x0+13)/10,(104-base)/10,(base-tb)/10))
