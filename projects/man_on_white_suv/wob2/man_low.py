"""man_low.py shapes | plate : the car man (order 60) with the LOW spring of the couple (projects/couple_remote_bag/wob2/wob2.py): the folded printed spring sits in a well inside his neck, its middle 1.8 mm under the neck top,
head about 20 g with its weight right over the spring (solid part at the back of the head).  Head cut along the hair line as in wobble/man_wobble.py (HP / NP).  His head is higher over the spring than theirs (23 mm, theirs 10-14),
so his springs are stiffer: 0.84 mm folds, 3.5 / 4.2 / 5.0 mm high = 1 / 2 / 3, the number cut big into the wide peg.  shapes -> w/head.npz neck.npz mass.json; plate -> w/p_*.npz for the A1 test"""
import sys; sys.path[:0]=['projects/couple_remote_bag/wob2','projects/man_on_white_suv/wobble']; import numpy as np,manifold3d as mf,json,math,cv2,wob2 as q,man_wobble as old; from scipy import ndimage as nd
M=mf.Manifold; CS=mf.CrossSection; O='projects/man_on_white_suv/wob2/w/'; ZN=90.7; AX=(0.,8.); DW,LF,SK=q.DW,q.LF,q.SK; TG=19.0; HO=json.load(open(O+'ho.json')) if __import__('os').path.exists(O+'ho.json') else [0.,0.]
SPR={'1':(.84,8.0,3.5),'2':(.84,8.0,4.2),'3':(.84,8.0,5.0)}; cyl=q.cyl; bx=q.bx
side=lambda Q:M.extrude(CS([Q]),80).rotate((90,0,0)).rotate((0,0,90)).translate((-40,0,0))
def ld(n): z=np.load(n); return M(mf.Mesh(z['v'].astype(np.float32),z['f'].astype(np.uint32)))
def npz(n,m): u=m.to_mesh(); f=np.asarray(u.tri_verts).astype(np.int64); np.savez(O+n+'.npz',v=np.asarray(u.vert_properties)[:,:3].astype(float),f=f,l=np.zeros(len(f),int))
def neck_tool():
    a,b=q.PL[0]/2+q.C,q.PL[1]/2+q.C; w=cyl(10.8,DW+1,ZN-DW,11.6).scale((1,.87,1)); return (w+(bx(a,b,ZN-DW-q.HL-.3,ZN-DW+.1)^q.dia(ZN-DW-q.HL-1,q.HL+2))+bx(a,b,ZN-DW-.4,ZN-DW+.01,a+.4,b+.4)).translate((*AX,0))
def well(): a,b=q.PU[0]/2+q.C,q.PU[1]/2+q.C; return cyl(15.5,ZN+SK-88+.01,88,11.6)+cyl(11.6,.3,ZN+SK-.12)+bx(a,b,ZN+SK-.1,ZN+SK+q.HU+.3)+bx(a,b,ZN+SK+q.HU+.29,ZN+SK+q.HU+2.4,.5,.4)+bx(a+.4,b+.4,ZN+SK+.17,ZN+SK+.6,a,b)
def turned(m,t,ph,p): return m.translate((-p[0],-p[1],-p[2])).rotate((0,0,-ph)).rotate((0,t,0)).rotate((0,0,ph)).translate(p)
PV=(*AX,ZN-DW+LF/2)
if __name__=='__main__' and sys.argv[1]=='shapes':
    top=ld('projects/man_on_white_suv/wobble/w/top.npz'); big=lambda m:max(m.decompose(),key=lambda u:u.volume())
    neck=big((top^side(old.NP)).trim_by_plane((0,0,1),71.)-neck_tool()); head=big((top^side(old.HP))-well().translate((AX[0]+HO[0],AX[1]+HO[1],0))); hd=head.translate((-HO[0],-HO[1],0))
    low=hd.trim_by_plane((0,0,-1),-97.).simplify(.03); n0=neck.volume(); neck=big(neck-M.batch_boolean([turned(low,t,ph,PV) for t in(6,11) for ph in range(0,360,20)],mf.OpType.Add)); print('carved from the hidden neck top, mm3',round(n0-neck.volume(),1),'top',round(neck.bounding_box()[5],2))
    npz('neck',neck); npz('head',head)
    r=[]
    for ph in range(0,360,45):
        a,z=0,20
        while z-a>.5:
            g=(a+z)/2
            if (turned(low,g,ph,PV)^neck).volume()>.02: z=g
            else: a=g
        r.append((ph,round(a,1)))
    print('at rest: touch',round((low^neck).volume(),3),'air',round(low.min_gap(neck,6.),2),'| free lean',r)
    def thin(m,z,x,y):
        im=np.zeros((1400,1400),np.uint8); cv2.fillPoly(im,[np.round((np.array(p)+[35,35])*320).astype(np.int32).reshape(-1,1,2) for p in m.slice(z).to_polygons()],1,shift=4); l=cv2.connectedComponents((1-im).astype(np.uint8))[1]; hid=l[int((y+35)*20),int((x+35)*20)]
        if hid==0 or hid==l[0,0]: return -1
        return round(float(cv2.distanceTransform((l!=l[0,0]).astype(np.uint8),cv2.DIST_L2,5)[l==hid].min())/20,2)
    print('neck wall',[(z,thin(neck,z,*AX)) for z in(76,78,80,81.5,82,83,84,85,86,87,88)]); print('head wall',[(z,thin(head,z,AX[0]+HO[0],AX[1]+HO[1])) for z in(93,94,96,98,100,102,104)])
    for n,s in SPR.items():
        g,d=q.spring(*s); g=g.translate((0,0,-q.PU[1]/2 if False else -2.45)).rotate((90,0,0)).translate((*AX,ZN-DW)); y0=(LF-d['zig'])/2; z00=ZN-DW+y0-.5; o=[]
        for th in(8,11):
            w=0
            for ph in range(0,360,45):
                H=turned(hd,th,ph,PV)
                for i in range(10):
                    z0,z1=z00+(d['zig']+1)*i/10,z00+(d['zig']+1)*(i+1)/10; f=(i+.5)/10; sl=g.trim_by_plane((0,0,1),z0).trim_by_plane((0,0,-1),-z1); dx=math.radians(th)*d['zig']*f*f/2; w=max(w,(turned(sl,th*f,ph,(*AX,(z0+z1)/2)).translate((dx*math.cos(math.radians(ph)),dx*math.sin(math.radians(ph)),0))^(H+neck)).volume())
            o.append((th,round(w,2)))
        print(' spring',n,'overlap at rest neck %.3f head %.3f'%((g^neck).volume(),(g^hd).volume()),'| bent folds touch',o)
    # weight and balance: 3 walls 1.26, 10 % inside, solid box at the back
    s=.6; b=head.bounding_box(); lo=np.array(b[:3])-1; n=((np.array(b[3:])+1-lo)/s).astype(int); S=np.zeros(n,bool)
    for i in range(n[2]):
        im=np.zeros((n[0],n[1]),np.uint8); pl=head.slice(lo[2]+s*(i+.5)).to_polygons()
        if pl: cv2.fillPoly(im,[np.round(((np.array(p)[:,[1,0]]-lo[[1,0]])/s-.5)*16).astype(np.int32).reshape(-1,1,2) for p in pl],1,shift=4)
        S[:,:,i]=im>0
    E=nd.distance_transform_edt(S)*s; I=np.argwhere(S); X=lo+s*(I+.5); wall=E[S]<=1.26; K=1.07; g0=np.where(wall,1.,.1)*s**3*1.24e-3*K; ad=np.where(wall,0,.9)*s**3*1.24e-3*K; ax=np.array(AX)+HO; c0=(g0[:,None]*X).sum(0)/g0.sum(); print('10 %%: %.1f g, balance %s | all solid %.1f g'%(g0.sum(),c0.round(2),(g0+ad).sum()))
    best=None
    for y0 in np.arange(b[1],b[4]-3,1.):
        for z1 in np.arange(b[2]+8,b[5]+2,1.5):
            sel=(X[:,1]>y0)&(X[:,2]<z1); g=g0+ad*sel; W=g.sum(); c=(g[:,None]*X).sum(0)/W; sc=abs(c[1]-ax[1])+.12*abs(W-TG)+.02*(c[2]-108)
            if best is None or sc<best[0]: best=(sc,y0,z1,W,c,g)
    _,y0,z1,W,c,g=best; r=X-c; J=[float((g*(r[:,a]**2+r[:,e]**2)).sum()) for a,e in((1,2),(0,2))]; print('solid behind y %.1f under z %.1f -> %.1f g, balance'%(y0,z1,W),c.round(2),'wanted',ax,'J',np.round(J)); json.dump(dict(box=[b[0]-1,float(y0),b[2]-1,b[3]+1,b[4]+1,float(z1)],W=float(W),c=c.tolist(),J=J),open(O+'mass.json','w')); hh=c[2]-PV[2]
    for n,sp in SPR.items():
        d=q.spring(*sp)[1]; o=[]
        for K1,Jm in((d['K1'],J[1]),(d['K2'],J[0])): Ke=K1-W*9.81e-3*hh; o+=[round(math.sqrt(max(Ke,0)*1e-3/((Jm+W*hh*hh)*1e-9))/2/math.pi,2),round(K1/(W*9.81e-3*hh),2)]
        print(' spring',n,'side swings a second, stiff enough x | front-back',o,'1 mm off balance hangs %.1f deg'%math.degrees(W*9.81e-3/(d['K2']-W*9.81e-3*hh)))
if __name__=='__main__' and sys.argv[1]=='plate':
    SEG={'1':[((0,-2.2),(0,2.2)),((0,2.2),(-1.1,1.3))],'2':[((-1.3,2.),(1.3,2.)),((1.3,2.),(1.3,0)),((1.3,0),(-1.3,0)),((-1.3,0),(-1.3,-2.)),((-1.3,-2.),(1.3,-2.))],'3':[((-1.3,2.),(1.3,2.)),((1.3,2.),(1.3,-2.)),((1.3,0),(-1.,0)),((1.3,-2.),(-1.3,-2.))]}
    def digit(n): c=CS.circle(.45); return CS.batch_boolean([CS.batch_hull([c.translate(a),c.translate(b)]) for a,b in SEG[n]],mf.OpType.Add)
    h=ld(O+'head.npz').simplify(.015); j=json.load(open(O+'mass.json'))['box']; top=h.bounding_box()[5]-4.2; box=M.cube((j[3]-j[0],j[4]-j[1],j[5]-j[2])).translate(j[:3]); z7=top-4.; h=h.trim_by_plane((0,0,-1),-top)+M.extrude(h.slice(z7).simplify(.05),top-z7).translate((0,0,z7)); fl=lambda m:m.rotate((180,0,0)); g=fl(h).bounding_box(); t=(-20-(g[0]+g[3])/2,-(g[1]+g[4])/2,-g[2]); npz('p_head',fl(h).translate(t)); npz('p_solid',fl(box.trim_by_plane((0,0,-1),-top)).translate(t)); json.dump(dict(t=t,top=top),open(O+'shift.json','w'))
    nk=ld(O+'neck.npz')^cyl(25,40,71.).translate((*AX,0)); nk=max(nk.decompose(),key=lambda u:u.volume()); npz('p_neck',nk.translate((24-AX[0],6-AX[1],-nk.bounding_box()[2]))); pad=cyl(8.,.2,0); sp=[]
    for i,n in enumerate(('1','2','3')*2):
        m,_=q.spring(*SPR[n]); m=m-M.extrude(digit(n),2).translate((0,LF+q.HU/2,q.PU[1]-.5)); b=m.bounding_box(); sp.append((m+pad.translate((0,b[1]-1.5,0))+pad.translate((0,b[4]+1.5,0))).translate((-34+12.5*i-(b[0]+b[3])/2,-60-b[1],0)))
    npz('p_springs',M.compose(sp)); a=[ld(O+f'p_{x}.npz') for x in('head','neck','springs')]; print('foot of the head mm2',round(a[0].slice(.1).area()),'neck foot',round(a[1].slice(.1).area()),'gaps',[round(a[i].min_gap(a[k],20),1) for i in range(3) for k in range(i)],[[round(v) for v in m.bounding_box()] for m in a])
