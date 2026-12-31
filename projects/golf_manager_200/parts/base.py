"""base.py : golf base, two steps, dark brown + green top + sand; own flat bodies per colour (base stands at the middle, front = -y, z 0 = table).
Everything that is glued on gets a flat pocket 0.6 mm deep with its own outline (+0.3), the red flag a hole of the pole's shape, the name plate one flat face 138 x 24.  -> parts/a/base_{brown,green,sand}.npz, trophy_foot.npz, gold_line.npz (open frame that drops on the lower step), place.json"""
import sys,json; sys.path[:0]=['.','scripts']; import numpy as np,manifold3d as mf; J='projects/golf_manager_200/'; O=J+'parts/a/'; M=mf.Manifold; CS=mf.CrossSection; mf.set_circular_segments(96); NZ=mf.FillRule.NonZero
def rr(w,d,r): return CS.batch_hull([CS.circle(r,64).translate((x*(w/2-r),y*(d/2-r))) for x in(-1,1) for y in(-1,1)])
def slab(cs,h,c): return M.extrude(cs,h-c)+M.hull(M.extrude(cs,.01).translate((0,0,h-c-.01))+M.extrude(cs.offset(-c,mf.JoinType.Round),.01).translate((0,0,h-.01)))
W1,D1,H1=236.,90.,12.6; W2,D2,H2=224.,78.,12.; W3,D3,H3=215.,69.,3.; TOP=H1+H2+H3; PW,PH=138.,24.; q=.6
low=slab(rr(W1,D1,4),H1,.8); up=slab(rr(W2,D2,4),H2,.8).translate((0,0,H1)); boss=M.cube((PW-1,(D1-D2)/2+3,H2)).translate((-(PW-1)/2,-D1/2,H1)); keep=M.cube((PW+.4,3,H1+H2)).translate((-(PW+.4)/2,-D1/2,0)); brown=low+up+boss+keep; green=slab(rr(W3,D3,3.5),H3,.7).translate((0,0,H1+H2))
sec=lambda n,z,keepx=None:(lambda a:M(mf.Mesh(a['v'].astype(np.float32),a['f'].astype(np.uint32))).slice(z))(np.load(J+'parts/'+n+'.npz'))
def solidcs(cs): return CS([p for p in cs.to_polygons() if CS([p]).area()>0 and CS([p]).area()>3],NZ)      # outline without inner holes
def shoe(n,zs):
    c=CS()
    for z in zs: c+=sec(n,z)
    return solidcs(c.offset(1.2,mf.JoinType.Round).offset(-1.2,mf.JoinType.Round))
man=(-14.,-4.); bag=(53.,4.); club=shoe('w/club',(.3,.6,1.)).offset(.45,mf.JoinType.Round).translate(man); soles=shoe('w/man',(.02,.3,.6)).offset(2.4,mf.JoinType.Round).offset(-2.1,mf.JoinType.Round).translate(man); foot=shoe('b/foot',(.02,.3,.6)).offset(.3,mf.JoinType.Round).translate(bag)
tro=(-62.,17.); tf=rr(23.6,20.6,1.5).translate(tro); basket=CS.circle(9.2+.3,96).translate((92.5,-9.)); balls=[(-1.,-26.),(52.,-27.),(64.,-29.)]; flag=(-92.5,14.); r=2.15
def smooth(P,n=4):
    P=np.array(P,float)
    for _ in range(n): Q=np.roll(P,-1,0); P=np.stack([P*.75+Q*.25,P*.25+Q*.75],1).reshape(-1,2)
    return CS([P],NZ)
sand=smooth([(-102,-19),(-100,-27),(-91,-31),(-81,-29.5),(-72,-29.5),(-61,-31),(-50,-28),(-48,-20),(-56,-15),(-66,-16),(-74,-11),(-86,-6.5),(-98,-9)]); cup=CS.circle(6.5,96).translate(flag)
pk=soles+foot+tf+basket+sum((CS.circle(2.9+.3,64).translate(b) for b in balls),CS()); dig=M.extrude(pk,5).translate((0,0,TOP-q)); pole=M.extrude(CS.circle(r,64)+CS([[(-r,0),(r,0),(r,r),(-r,r)]],NZ),30).translate((*flag,TOP-13.)); beige=M.extrude(sand+cup,1.).translate((0,0,TOP-1.8)); green=green-M.extrude(sand+cup,5).translate((0,0,TOP-1.8))-dig-pole; beige-=pole; brown-=pole
fr=M.extrude(rr(W2+.5+5.2,D2+.5+5.2,6)-rr(W2+.5,D2+.5,4.2),2.)-M.cube((PW+.8,20,9),False).translate((-(PW+.8)/2,-D1/2-5,-3))
th=11.; tr=slab(rr(23,20,1.4),2.4,.5)+slab(rr(20.6,17.6,1.2),th-2.4,.5).translate((0,0,2.4-.0)); tr-=M.cube((14.4,1,6.4)).translate((-7.2,-8.8,3.7)); tr-=M.cylinder(5,3.2).translate((0,0,th-3.))
def arr(m,k=0): u=m.to_mesh(); f=np.asarray(u.tri_verts).astype(np.int64); return dict(v=np.asarray(u.vert_properties)[:,:3].astype(float),f=f,l=np.full(len(f),k))
for n,m in(('base_brown',brown),('base_green',green),('base_sand',beige),('trophy_foot',tr),('gold_line',fr)): np.savez(O+n+'.npz',**arr(m)); b=m.bounding_box(); print('%-12s %6.1f cm3, %d piece(s), %s'%(n,m.volume()/1000,len(m.decompose()),np.round(b,1)))
json.dump(dict(man=man,bag=bag,trophy=tro,basket=(92.5,-9.),balls=balls,flag=flag,top=TOP,deep=q,h1=H1,plate_z=.3,plate_y=-D1/2),open(O+'place.json','w'))
P=[('shoes',soles),('club head',club),('bag foot',foot),('trophy foot',tf),('basket',basket),('sand',sand),('flag cup',cup)]+[('ball %d'%i,CS.circle(4.3,64).translate(b)) for i,b in enumerate(balls)]; edge=rr(W3-1.4,D3-1.4,3)
for i,(n,a) in enumerate(P):
    out=(a-edge).area(); hit=[m for m,c in P[i+1:] if (a^c).area()>.01]; print('  %-11s %6.0f mm2'%(n,a.area()),np.round(a.bounds(),1),'OVER THE EDGE %.1f'%out if out>.01 else '','ON TOP OF '+str(hit) if hit else '')
