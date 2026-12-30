"""wob2.py w|m : both heads made for a SLOW wobble (owner 31 Dec 02:00 "wobbles very fast not like video, let's make same weight ... perfect weight which is suitable, test print").
Slow = heavy head + spring LOW under it: the spring sits in a well inside the neck, its middle 1.8 mm under the neck top, the head's weight 12-16 mm above it.  Both necks are separate parts (they pull out of the bodies), so the printed bodies stay.
One folded printed spring for both (MakerWorld way): lower peg 4.8 x 4.8 x 5 (edges cut) in the neck, upper peg 7 x 5 x 6 in the head, 9 folds.  Heads: same paint as printed, old holes filled, new well."""
import sys; sys.path[:0]=['scripts','scripts/auto','projects/couple_remote_bag/heads']; import numpy as np,manifold3d as mf,seat; from paint_bool import Paint,biggest
D='projects/couple_remote_bag/heads/w/'; O='projects/couple_remote_bag/wob2/w/'; M=mf.Manifold; mf.set_circular_segments(96); CS=mf.CrossSection
AX={'w':(-21.,.9),'m':(27.3,5.0)}; ZNK={'w':80.,'m':103.}; NAX={'w':(-21.,1.2),'m':(27.3,5.0)}                 # spring axis, neck top, neck axis
HO={'w':(-.72,.55),'m':(1.45,1.2)}                                                                              # head hole beside the spring axis (head frame): the head sits that much the other way, its weight right over the spring
DW,LF,SK=9.6,15.6,6.0                                                                                        # well depth, length between the two peg holes, head hole starts this much over the neck top
PL,PU,HL,HU,C=(4.8,4.8),(7.,5.),5.0,6.0,.12                                                                      # pegs (left-right, front-back), their lengths, air a side
cyl=lambda d,h,z,d2=None:M.cylinder(h,d/2,(d if d2 is None else d2)/2).translate((0,0,z))
bx=lambda x,y,z0,z1,x1=None,y1=None:M.hull_points([(s*a,t*b,z) for a,b,z in((x,y,z0),(x if x1 is None else x1,y if y1 is None else y1,z1)) for s in(-1,1) for t in(-1,1)])
dia=lambda z,h,c=.8:M.cube(((PL[0]+2*C-c)*2**.5,)*2+(h,),True).rotate((0,0,45)).translate((0,0,z+h/2))      # edges of the lower peg cut by 0.8 mm
def neck_tool(k):
    z=ZNK[k]; x,y=AX[k]; a,b=PL[0]/2+C,PL[1]/2+C; w=cyl(10.8,DW+1,z-DW)+(bx(a,b,z-DW-HL-.3,z-DW+.1)^dia(z-DW-HL-1,HL+2))+bx(a,b,z-DW-.4,z-DW+.01,a+.4,b+.4); return w.translate((x,y,0))
def neck(k): return seat.neck_shape(k)-neck_tool(k)
def well(k):
    z=ZNK[k]; a,b=PU[0]/2+C,PU[1]/2+C; w0={'w':19.6,'m':17.4}[k]; return cyl(w0,3.0+(19.6-w0)/2,z-1.)+cyl(w0,3.9-(19.6-w0)/2,z+1.99+(19.6-w0)/2,11.6)+cyl(11.6,.3,z+SK-.12)+bx(a,b,z+SK-.1,z+SK+HU+.3)+bx(a,b,z+SK+HU+.29,z+SK+HU+2.4,.5,.4)+bx(a+.4,b+.4,z+SK+.17,z+SK+.6,a,b)
def fill(k): z=ZNK[k]; return cyl(19.4,{'w':18.,'m':16.}[k]-2.2,z+2.2)+cyl(14.,24-10,z+10)
def stroke(P,a):
    c=CS.circle(a/2); return CS.batch_boolean([CS.batch_hull([c.translate(P[i]),c.translate(P[i+1])]) for i in range(len(P)-1)],mf.OpType.Add)
def spring(a,b,T=5.,n=9,notch=0,up=0.):
    """a leaf thickness, b width, T depth, n folds; up = lean of the upper peg (deg) against a head that hangs"""
    zig=(n-1)*1.7; y0=(LF-zig)/2; r=.85; P=[(0,-1),(0,y0)]; s=1
    for i in range(n):
        y=y0+i*1.7
        if i<n-1:
            xe=s*(b/2-a/2-r); P.append((xe,y)); t=np.linspace(-np.pi/2,np.pi/2,14)[1:]; P+=[(xe+s*r*np.cos(q),y+r+r*np.sin(q)) for q in t]; s=-s
        else: P+=[(0,y)]
    P.append((0,LF+1)); c=stroke(P,a); A,B=PL[0]/2,PU[0]/2; pg=CS.hull_points([(-A+.7,-HL),(A-.7,-HL),(A,-HL+1),(A,-.15),(-A,-.15),(-A,-HL+1)])+CS.hull_points([(-B+.7,LF+HU),(B-.7,LF+HU),(B,LF+HU-1),(B,LF+.15),(-B,LF+.15),(-B,LF+HU-1)])
    for q in range(notch): pg-=CS.square((.9,1.),True).translate((-B+1.6+1.8*q,LF+HU))
    L=n*(b-a-1.7)+(n-1)*1.7*np.pi/2; E,G=2900.,1050.; m=M.extrude(c,T)+M.extrude(pg,PU[1]); m-=M.cube((30,HL+1,2),True).translate((0,-HL/2-.65,PL[1]+1)); low=M.cube((30,HL,30),True).translate((0,-HL/2-.2,2.4)); m=(m-low)+((m^low)^M.cube(((PL[0]-.8)*2**.5,(PL[0]-.8)*2**.5,HL+2),True).rotate((0,0,45)).rotate((90,0,0)).translate((0,-HL/2,PL[1]/2))); return m,dict(zig=zig,a=a,b=b,T=T,L=L,K1=E*T*a**3/12/L,K2=G*T*a**3/3*(1-.63*a/T)/L)
SPR={'1':(.72,8.0,3.4),'2':(.72,8.0,4.2),'3':(.72,8.0,5.0)}                                                     # soft, middle, firm = 1, 2, 3 notches
def stand(m,k,T=5.): x,y=AX[k]; return m.translate((0,0,-2.45)).rotate((90,0,0)).translate((x,y,ZNK[k]-DW))
if __name__=='__main__':
    k=sys.argv[1]; z=np.load(O+'w_src.npz' if k=='w' else D+k+'_head_u1.npz'); P=Paint(); h=P.add(z['v'],z['f'],z['l']); t=(*AX[k],0); tn=(*NAX[k],0); f=fill(k).translate(tn); out=sorted((f-h).decompose(),key=lambda q:-q.volume()); print('fill outside the head only in the old hole:',[(round(q.volume(),1),[round(v,1) for v in q.bounding_box()]) for q in out[:3]])
    old=(cyl(20.7,7.,75.2)+cyl(20.7,4.2,82.19,12.)).translate((*NAX['w'],0)) if k=='w' else M()      # owner circle 31 Dec 02:32 "Just remove that part": the ring that hid the old spring goes completely (the new spring is low in the neck)
    q=biggest((h+P.solid(f,1))-P.solid(old,1)-P.solid(well(k).translate((t[0]+HO[k][0],t[1]+HO[k][1],0)),1)); v,F,l,new=P.out(q); np.savez(O+k+'_head.npz',v=v,f=F,l=l,new=new); print(k,'head cm3',round(q.volume()/1000,2),'colours',np.unique(l,return_counts=True))
    n=neck(k); u=n.to_mesh(); F=np.asarray(u.tri_verts).astype(np.int64); np.savez(O+k+'_neck.npz',v=np.asarray(u.vert_properties)[:,:3].astype(float),f=F,l=np.zeros(len(F),int)); print('neck pieces',len(n.decompose()),'box',[round(v,1) for v in n.bounding_box()],'least wall',[(zz,round(float(min(np.linalg.norm(np.array(a)[:,None]-np.array(b)[None],axis=2).min() for a in n.slice(ZNK[k]-zz).to_polygons()[:1] for b in n.slice(ZNK[k]-zz).to_polygons()[1:])),2)) for zz in(1,5,9,11,13,14.5) if len(n.slice(ZNK[k]-zz).to_polygons())>1])
