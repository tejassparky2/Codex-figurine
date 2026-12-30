"""plate_u1_black.py : the black parts v3 (same shapes, already turned flat by level.py) laid out for the U1: tower back left, nothing in the front-right corner (31 Dec, both printers through the night without a stop or a colour to change)"""
import numpy as np,trimesh
W='projects/man_on_white_suv/car/w/'; q=lambda n:[p for p in trimesh.Trimesh(*(lambda z:(z['v'],z['f']))(np.load(W+n)),process=False).split(only_watertight=False)]
B,S=q('b_black3.npz'),q('b_silver.npz'); wh=[(-74,-101.5),(-23.7,-101.5),(26.6,-101.5),(33.5,-28)]; at=dict(floor=(-44.5,-18),rail=[(69,37.3),(69,29.6)],apron=(69,20),glass=[(-121.5,-42),(-107.5,-42)],rear=(69,7),badge=(85,-22)); outB,outS=[],[]; w=r=g=0
def mv(p,c,d,turn=False):      # the tower must stand BEHIND everything: long parts turned 90 deg
    v=np.asarray(p.vertices)-[c[0],c[1],0]; v=np.stack([-v[:,1],v[:,0],v[:,2]],1) if turn else v; return v+[d[0],d[1],0],np.asarray(p.faces)
for p in B:
    s=np.ptp(p.bounds,0); c=p.bounds.mean(0)
    if 45<s[0]<50:
        outB.append(mv(p,c,wh[w])); rim=min(S,key=lambda e:np.linalg.norm(e.bounds.mean(0)[:2]-c[:2])); outS.append(mv(rim,c,wh[w])); w+=1; continue
    if s[0]>100 and s[1]>90: d=at['floor']
    elif s[0]<5: d=at['rail'][r]; r+=1
    elif s[0]>150: d=at['glass'][g]; g+=1
    elif s[2]>30: d=at['apron']
    else: d=at['rear']
    outB.append(mv(p,c,d,s[0]>100 or s[0]<5))
b=min(S,key=lambda e:e.bounds[1][2] if e.bounds[0][2]<1 else 99); outS.append(mv(b,b.bounds.mean(0),at['badge']))
def sv(n,L):
    v,f,k=[],[],0
    for a,t in L: v.append(a); f.append(t+k); k+=len(a)
    v,f=np.concatenate(v),np.concatenate(f); np.savez(W+n,v=v,f=f,l=np.zeros(len(f),int)); print(n,len(L),v.min(0).round(1),v.max(0).round(1))
sv('u_black.npz',outB); sv('u_silver.npz',outS)
bx=[(v[:,:2].min(0),v[:,:2].max(0)) for v,_ in outB]+[(outS[-1][0][:,:2].min(0),outS[-1][0][:,:2].max(0)),(np.array([-125,43]),np.array([-50,112])),(np.array([55,-135]),np.array([135,-55]))]
print('least gap between boxes (last two = tower, glue corner)',min((round(float(np.max(np.maximum(bx[i][0]-bx[j][1],bx[j][0]-bx[i][1]))),1),i,j) for i in range(len(bx)) for j in range(i)))
