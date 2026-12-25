"""Loose letters (owner 2026-12-25: no black behind "Yours3D"): whole sign on a dark wall -> w/s/whole2.npz (labels black, brown, gold, white, wall), drill plan, paper guide 1:1 (2 x A4)."""
import json,os,numpy as np,matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, trimesh
from matplotlib.backends.backend_pdf import PdfPages
D='projects/studio_wall/w/s/'; J=json.load(open(D+'sign.json')); I=J['pieces']; V=[];F=[];L=[];n=0; DY=-244
def put(v,f,k):
    global n; V.append(np.c_[v[:,0],-v[:,2],v[:,1]]); F.append(f+n); L.append(np.full(len(f),k)); n+=len(v)
for p in I:
    for k,c in enumerate(('black','brown','gold','light')):
        f=f'{D}{p}_{c}.npz'
        if os.path.exists(f): z=np.load(f); w=p.startswith('letter'); wb=p.startswith('word'); put(z['v']+np.r_[I[p]['centre'],0]+[0,DY if w or wb else 0,0 if w else 20],z['f'],k)
for i,w in enumerate(J.get('tagline',{}).get('words',[])):              # tagline.py: four words under Yours3D
    for k,c in ((0,'black'),(2,'gold')): z=np.load(f'{D}tag{i}_{c}.npz'); put(z['v']+np.r_[w['centre'],0]+[0,DY,0],z['f'],k)
b=trimesh.creation.box((760,640,4)); put(b.vertices+[0,-65,-2],b.faces,4)
V=np.vstack(V)[np.vstack(F)].reshape(-1,3); np.savez(D+'whole2.npz',v=V,f=np.arange(len(V)).reshape(-1,3),l=np.concatenate(L))          # every face its own corners: flat faces
if any(p.startswith('word') for p in I): raise SystemExit   # black plate version: hanging plan = show.py
mm=lambda q,dy=0:np.array(q).T+np.array([[0],[dy]]); base=I['letter0']['bounds'][1]; x0=I['letter0']['bounds'][0]; B='#1f4e79'
def letters(a,dy,**k):
    for g in J['letters']:
        for h in g: a.plot(*mm(h+[h[0]],dy),**k)
fig,a=plt.subplots(figsize=(9.5,11.5)); a.fill(*mm(J['back'][0]),color='#dcdcdc'); a.plot(*mm(J['back'][0]),color='#888'); letters(a,DY,color='#b8860b',lw=1.5)
S={'A':(-113,104),'B':(87,104),'C':(-13,-118)}
for k,(x,y) in S.items(): a.plot(x,y,'o',ms=13,color='#c0392b'); a.text(x,y,k,color='w',ha='center',va='center',fontsize=9,weight='bold')
def dim(p,q,t,off=(0,0),ha='center',va='bottom'): a.annotate('',p,q,arrowprops=dict(arrowstyle='<->',color=B,lw=1.6)); a.text((p[0]+q[0])/2+off[0],(p[1]+q[1])/2+off[1],t,fontsize=13,color=B,ha=ha,va=va,weight='bold')
yb=base+DY; a.plot([-270,270],[yb,yb],'--',color=B,lw=1); a.plot([-113,-113],[104,-125],':',color=B,lw=1); a.plot([-113,20],[-118,-118],':',color=B,lw=.8); a.plot([-13,-13],[-118,yb],':',color=B,lw=.8)
dim((-113,122),(87,122),'%.1f cm'%20,(0,3)); dim((-113,-105),(-13,-105),'10.0 cm',(0,3)); dim((-75,104),(-75,-118),'22.2 cm',(4,20),'left'); dim((-13,-118),(-13,yb),'%.1f cm'%((-118-yb)/10),(4,45),'left'); dim((x0,yb-14),(-13,yb-14),'%.1f cm'%((-13-x0)/10),(0,-17))
for i in range(7):
    x=I[f'letter{i}']['bounds'][0]; a.plot([x,x],[yb-30,yb-44],color=B,lw=1); a.text(x,yb-60,'%.1f'%((x-x0)/10),fontsize=12,color=B,ha='center',weight='bold')
a.text(0,yb-80,'left edge of each letter, in cm from the start of the Y  (whole word 50.0 cm)',fontsize=11,color=B,ha='center'); a.text(0,yb-95,'o, u, s and 3 sit 2 mm below the dashed line, as in the logo',fontsize=11,color=B,ha='center')
a.set_xlim(-275,275); a.set_ylim(yb-102,185); a.set_aspect('equal'); a.axis('off'); a.set_title('Seen from the front: 3 screws for the big Y (A-B level), letters taped on the wall',fontsize=13); plt.tight_layout(); plt.savefig('projects/studio_wall/Y3D-Sign-drill-plan.png',dpi=90)
with PdfPages('projects/studio_wall/Yours3D-letters-paper-guide-A4.pdf') as pdf:
    for k,xs in enumerate((-265,-5)):              # two A4 lying; they overlap 27 mm less margins: the two crosses at x = 6 and x = 18 of both pages go on each other
        f=plt.figure(figsize=(297/25.4,210/25.4)); a=f.add_axes([0,0,1,1]); a.set_xlim(xs-3,xs+294); a.set_ylim(-105,105); a.set_aspect('equal'); a.axis('off'); letters(a,0,color='k',lw=.8); a.plot([-262,xs+284],[base,base] ,'--',color='#1f4e79',lw=.7)
        for yy in (-75,75): a.plot([1,11],[yy,yy],'r',lw=.6); a.plot([6,6],[yy-5,yy+5],'r',lw=.6)
        a.plot([xs+20,xs+120],[-95,-95],'k',lw=1); a.text(xs+70,-93,'this line must measure 100 mm (print at 100 %, "actual size")',ha='center',fontsize=9); a.text(xs+150,-95,f'page {k+1} of 2 - put the red crosses on each other',fontsize=9); pdf.savefig(f); plt.close(f)
