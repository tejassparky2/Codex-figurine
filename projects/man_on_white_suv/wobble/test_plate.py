"""test_plate.py : A1 test of the car man's wobble head: his REAL head (one colour), his real neck on a foot, 3 folded springs + 1 spare soft one.  Checks: walls, room to lean, springs in the well while bent."""
import sys; sys.path[:0]=['projects/man_on_white_suv/wobble']; import math,numpy as np,manifold3d as mf,man_wobble as w,trimesh
M=mf.Manifold; W=w.W; TILT=float(__import__('os').environ.get('TILT','4.5'))
def save(n,m): u=m.to_mesh(); f=np.asarray(u.tri_verts).astype(np.int64); np.savez(W+n+'.npz',v=np.asarray(u.vert_properties)[:,:3].astype(float),f=f,l=np.zeros(len(f),int))
def box(x,y,z0,z1,x1=None,y1=None): x1=x if x1 is None else x1; y1=y if y1 is None else y1; return M.hull_points([(sx*a,sy*b,z) for a,b,z in((x,y,z0),(x1,y1,z1)) for sx in(-1,1) for sy in(-1,1)])
try: a=np.load(W+'top.npz'); top=M(mf.Mesh(a['v'].astype(np.float32),a['f'].astype(np.uint32)))
except FileNotFoundError:
    d=np.load('projects/man_on_white_suv/ready/man/a0.npz'); v=d['v']; m=mf.Mesh(v.astype(np.float32),d['f'].astype(np.uint32)); m.merge(); m=M(m); print('man status',m.status(),'volume',round(m.volume()/1000,1)); top=m.trim_by_plane((0,0,1),70.).simplify(.02); save('top',top)
hx,hy=w.T/2+w.CLR,w.BW/2+w.CLR; o=(w.XC,w.YC,0); BX,BY=w.T/2,5.1
side=lambda Q:M.extrude(mf.CrossSection([Q]),80).rotate((90,0,0)).rotate((0,0,90)).translate((-40,0,0))          # side view (y, z) pushed through from left to right
sock=lambda z,h:box(hx,hy,z,z+h)
neck=(top^side(w.NP)).trim_by_plane((0,0,1),72.)-sock(w.ZN-w.HB,w.HB+1).translate(o)-box(hx,hy,w.ZN-.5,w.ZN+.01,hx+.5,hy+.5).translate(o); neck=max(neck.decompose(),key=lambda q:q.volume())
zt=w.ZN+w.GAP; well=box(BX+2.9,BY+2.9,w.ZN-4,zt-1.6,BX+1.1,BY+1.1)+box(BX+1.1,BY+1.1,zt-1.61,zt+.4,hx-.1,hy-.1); hole=(sock(zt-3,3+w.HB)+box(hx+.5,hy+.5,zt-.4,zt+.1,hx,hy)).translate((0,0,-zt)).rotate((TILT,0,0)).translate((0,0,zt))
head=(top^side(w.HP))-(well+hole).translate(o); P=sorted(head.decompose(),key=lambda q:-q.volume()); print('head pieces',[round(q.volume(),1) for q in P]); head=P[0]
def turned(m,th,ph,c): return m.translate((-c[0],-c[1],-c[2])).rotate((0,0,-ph)).rotate((0,th,0)).rotate((0,0,ph)).translate(c)
c=(*o[:2],w.ZN+w.GAP/2); LEAN=float(__import__('os').environ.get('LEAN','14'))
low=head.trim_by_plane((0,0,-1),-97.).simplify(.03); n0=neck.volume(); neck=max((neck-M.batch_boolean([turned(low,t,ph,c) for t in(LEAN*.55,LEAN) for ph in range(0,360,20)],mf.OpType.Add)).decompose(),key=lambda q:q.volume()); print('room carved from the hidden top of the neck, mm3',round(n0-neck.volume(),1),'neck top now',round(neck.bounding_box()[5],2))
print('neck pieces',len(neck.decompose()),'head cm3 %.1f'%(head.volume()/1000))
# thinnest wall round the well and round the neck hole
import cv2
def wall(m,z):
    s=m.slice(z).to_polygons(); im=np.zeros((1400,1400),np.uint8); [cv2.fillPoly(im,[np.round((np.array(p)+[35,35])*20*16).astype(np.int32).reshape(-1,1,2)],1,shift=4) if False else None for p in s]; cv2.fillPoly(im,[np.round((np.array(p)+[35,35])*20*16).astype(np.int32).reshape(-1,1,2) for p in s],1,shift=4); return im
def thin(m,z,x,y):                                      # least distance from the hole edge to the outside
    im=wall(m,z); n,l=cv2.connectedComponents((1-im).astype(np.uint8)); hid=l[int((y+35)*20),int((x+35)*20)]; out=l[0,0]
    if hid==out or hid==0: return -1
    dt=cv2.distanceTransform((l!=out).astype(np.uint8),cv2.DIST_L2,5); return dt[l==hid].min()/20
print('wall round the well',[(z,round(float(thin(head,z,*o[:2])),2)) for z in(92.6,93,94,95,96,98,100,104,108,112,114,116,119,121)]); print('wall round the neck hole',[(z,round(float(thin(neck,z,*o[:2])),2)) for z in(84,85,86,87,88,89)])
# lean: head turns about the middle of the folds, springs bend evenly
S={n:w.spring(*p) for n,p in w.SPR.items()}; vol=lambda a,b:(a^b).volume()
for ph,nm in((0,'right'),(45,'right-back'),(90,'back'),(135,'left-back'),(180,'left'),(270,'front'),(315,'front-right')):
    q=[t for t in range(2,24) if vol(turned(head,t,ph,c),neck)>.02]; print('leans to the',nm,'free up to',(q[0]-1 if q else 23),'deg',end='; ')
print()
st=lambda m:m.translate((0,0,-w.T/2)).rotate((90,0,0)).rotate((0,0,90)).translate((*o[:2],w.ZN))
for n,(m,s) in S.items():
    g=st(m); y0=(w.GAP-s['zig'])/2; r=[]
    for th in(8,12,15):
        worst=0
        for ph in range(0,360,45):
            hd=turned(head,th,ph,c); ov=0
            for i in range(12):
                z0,z1=w.ZN+y0-.5+s['zig']*i/12,w.ZN+y0-.5+s['zig']*(i+1)/12+.01; f=(i+.5)/12; sl=g.trim_by_plane((0,0,1),z0).trim_by_plane((0,0,-1),-z1); zc=(z0+z1)/2; dx=math.radians(th)*s['zig']*f*f/2; p=turned(sl,th*f,ph,(*o[:2],zc)).translate((dx*math.cos(math.radians(ph)),dx*math.sin(math.radians(ph)),0)); ov+=vol(p,hd)
            worst=max(worst,ov)
        r.append((th,round(worst,2)))
    print(n,'folds touch the head at lean (deg, mm3):',r,'| at rest: in neck %.3f in head %.3f'%(vol(g,neck),vol(g.trim_by_plane((0,0,-1),-(zt-2)),head)),'pieces',len(m.decompose()))
# plate
foot=M.cylinder(2.,21,21).translate((0,8,70.1)); nk=neck+foot; b=nk.bounding_box(); save('p_neck',nk.translate((38,-8,-b[2]))); up=head.trim_by_plane((0,0,-1),-131.).rotate((180,0,0)); b=up.bounding_box(); save('p_head',up.translate((-24-(b[0]+b[3])/2,4-(b[1]+b[4])/2,-b[2])));   # upside down on a flat cut of the crown (test only): the well and the hole open upward, nothing to support inside
x=-34
sp=[]
for n,(m,s) in list(S.items())*2: b=m.bounding_box(); pad=M.cylinder(.2,4.5,4.5); ears=pad.translate((0,b[1]-1.5,0))+pad.translate((0,b[4]+1.5,0)); sp.append((m+ears).translate((x-(b[0]+b[3])/2,-66-b[1],0))); x+=17
save('p_strong',M.compose(sp[0::2])); save('p_soft',M.compose(sp[1::2])); save('head_real',head); save('neck_real',neck); [save('spring_'+n[0],st(m)) for n,(m,s) in S.items()]
