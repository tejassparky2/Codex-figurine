"""letters.py : order 55, letters that print (owner 2026-12-26: "letters not printing good muffin words come no good so make letters print correctly and stand out", "See that's why I print base plaque seperate").
MUFFIN = 0.5 mm strokes printed standing.  Here every small text lies flat and stands 0.6 mm proud:
k = books on their backs (U1, 0.16): royal blue, black, white, yellow; the lowest book stands 0.64 mm back, so its yellow is done before the others need red, green, pink (one layer apart: three quick swaps in a row)
h = base + mug in one piece + the front text as a flat strip for the curved place in the rim (A1, 0.2): black, white, no swap.  -> v11/w/{k,h}_<colour>.npz, v11/w/scene.npz (all in place, base bottom 0)"""
import sys, numpy as np, manifold3d as M; sys.path[:0]=['scripts','projects/coder_six_arms_order55/pieces']; from shapes import *; from text import text
J='projects/coder_six_arms_order55/'; O=J+'ready/v11/w/'; Mf=M.Manifold; mk=lambda v,f: Mf(M.Mesh(vert_properties=np.array(v,np.float32,order='C'),tri_verts=np.array(f,np.uint32,order='C')))
def parts(f): q=np.load(f); return {COL[int(c)]:mk(q['v'],q['f'][q['l']==c]) for c in np.unique(q['l'])}
U=lambda ms: Mf.batch_boolean(list(ms),M.OpType.Add); add=lambda B,c,m: B.__setitem__(c,B[c]+m if c in B else m)
def save(n,B):
    for c,m in B.items(): m=U([q for q in m.decompose() if q.volume()>.01]); g=m.to_mesh(); np.savez(O+f'{n}_{c}.npz',v=np.asarray(g.vert_properties)[:,:3].astype(np.float32),f=np.asarray(g.tri_verts).astype(np.int32)); b=m.bounding_box(); print(n,c,round(m.volume()),'mm3',np.round(b,2).tolist())
CAP,FAT=3.6,.05
def din(wdth):      # Bahnschrift bold, narrow: every stroke the same width (Impact and Segoe Black have thin cross strokes and closed holes)
    import os; p=O+f'din{wdth}.ttf'
    if not os.path.exists(p): from fontTools.ttLib import TTFont; from fontTools.varLib import instancer; instancer.instantiateVariableFont(TTFont('C:/Windows/Fonts/bahnschrift.ttf'),{'wght':700,'wdth':wdth}).save(p)
    return os.path.relpath(p,'C:/Windows/Fonts').replace('\\','/')
# ---- books, built lying: x = along the title, y = up the stack, z = depth (0 = back, D = spine)
D,LH,UP=12.04,.16,.64; W,H4=34.7,6.3; X0,Y1=-64.3,-25.2; bk={}; LIFT={'red':0.,'green':.16,'pink':.32,'yellow':0.}
for i,(name,cov,sq,dx) in enumerate((('BIM & Construction','jeans','yellow',0.),('Data Science','jeans','green',.5),('System Design','jeans','pink',-.4),('AI Tools','black','red',.9))):
    top=D-UP if i==0 else D; y=i*H4; body=Mf.extrude(rr(0,0,W,H4-.25,1.),top).translate((dx,y,0)); gap=Mf.cube((2,H4-1.9,top-1.6)).translate((dx+W-.6,y+.85,0)); pg=Mf.cube((3.2,H4-1.9,top-1.6)).translate((dx+W-2.6,y+.85,0))-gap; body=body-gap-pg
    S=3.; x0=.9+S+.9; room=W-x0-.9; long=len(name)>14; ft,tk=(din(75),.02) if long else (din(87),.12); q,wd=text(name,ft,CAP-2*FAT,tk); nar=min(1.,(room-2*FAT)/wd); q,wd=text(name,ft,CAP-2*FAT,tk,nar); q=q.offset(FAT,M.JoinType.Miter,2,32).translate((FAT,FAT)); y0=y+(H4-.25-CAP)/2+(.25 if 'y' in name or 'g' in name else 0); print(f'  {name}: {CAP} mm high, {wd:.1f} mm long, width factor {nar:.2f}')
    ink=Mf.extrude(q,.32+UP).translate((dx+x0,y0,top-.32)); sc=rr(0,0,S,S,.4).translate((dx+.9,y+(H4-.25-S)/2)); pad=Mf.extrude(sc,.32+LIFT[sq]).translate((0,0,top-.32)); tile=Mf.extrude(sc,UP-LIFT[sq]).translate((0,0,top+LIFT[sq]))
    add(bk,cov,body-ink-pad); add(bk,'white',ink); add(bk,'white',pad); add(bk,'white',pg); add(bk,sq,tile)
    if i<3: add(bk,cov,Mf.cube((W-5,.6,D-UP-3)).translate((dx+2,y+H4-.4,1.5)))
bk['jeans']=bk['jeans']-bk['black']-bk['white']; allb=U(bk.values()); print('books: pieces',len(allb.decompose()),'overlap of colours',round(sum(m.volume() for m in bk.values())-allb.volume(),3)); save('k',{c:m.translate((-W/2-.2,-12.5,0)) for c,m in bk.items()})
T=np.array([[1,0,0,X0],[0,0,-1,Y1],[0,1,0,0]],float); place=lambda m: m.transform(T)                       # lying -> standing in the scene
# ---- mug with bigger, deeper, raised letters
C=np.array([48.5,-30.]); R,HM,IN,RA=9.2,19.5,1.0,.4; cup=Mf.revolve(CS([[(0,0),(R-.6,0),(R,.6),(R,HM-.5),(R-.5,HM),(R-1.4,HM),(R-1.9,HM-.5),(R-1.9,2.5),(0,2.5)]]),96); ring=Mf.revolve(CS.circle(1.55,32).translate((4.9,0)),64).transform(np.array([[1,0,0,R+1.2],[0,0,1,0],[0,1,0,HM*.52]],float)); ring=ring-Mf.cylinder(HM+4,R-.6,R-.6,96).translate((0,0,-2))
MC=4.4; q1,w1=text('Build',din(87),MC,.3); q2,w2=text('Better',din(87),MC,.3); n2=min(1,14.4/w2); q2,w2=text('Better',din(87),MC,.3,n2); m=q1.translate((-w1/2,13.3))+q2.translate((-w2/2,7.6))+circ(-1.7,5.5,.65)+circ(1.7,5.5,.65)+stroke([(-2.6,3.9),(-1.7,2.9),(-.6,2.4),(.6,2.4),(1.7,2.9),(2.6,3.9)],1.); print('mug text',round(w1,1),round(w2,1),'factor',round(n2,2))
a0=np.radians(-98); tx=Mf.extrude(m,IN+RA).refine_to_length(.4).warp_batch(lambda p: np.c_[(R-IN+p[:,2])*np.cos(a0+p[:,0]/R),(R-IN+p[:,2])*np.sin(a0+p[:,0]/R),p[:,1]]); root=Mf.extrude(CS([[(57.,1.),(57.9,1.),(63.0,6.1),(62.,6.5),(57.,6.5)]]),2.4).transform(np.array([[1,0,0,0],[0,0,1,-31.2],[0,1,0,0]],float)); root=root if root.volume()>0 else root.scale((1,-1,1))
tr=lambda q: q.translate((C[0],C[1],0)); mug={'white':tr(cup+ring-tx)+root,'black':tr(tx)}; mug['white']=mug['white']-mug['black']; SINK=.4; mug={c:q.translate((0,0,-SINK)) for c,q in mug.items()}
# ---- base: old places for books and mug closed, new place for the books, curved place for the strip
BR,CY,HH,TH,RAI=71.,-12.,14.,.8,.6; q=parts(J+'ready/fit/base.npz'); base=q['black']+q['white']
def fill(b,f): ob=U(parts(J+f'ready/fit/{f}.npz').values()); z0=ob.bounding_box()[2]; k=ob.slice(z0+.05)+ob.slice(z0+.6); return b+Mf.extrude(k.offset(.6,M.JoinType.Round,2,32),1.2).translate((0,0,-1.2))
base=fill(fill(base,'books'),'mug'); base=max(base.decompose(),key=lambda g:g.volume()); std=place(allb).translate((0,0,-.8)); foot=std.slice(-.75)+std.slice(-.2); base=base-Mf.extrude(foot.offset(.25,M.JoinType.Round,2,32),2).translate((0,0,-.8)); mu=U(mug.values()); base=base-mu
SW,S0,S1=104.,1.3,12.7; out=rr(-SW/2,S0,SW/2,S1,2.); RN=BR-TH/2; bend=lambda g,r0: g.refine_to_length(.7).warp_batch(lambda p: np.c_[(r0+p[:,2])*np.cos(-np.pi/2+p[:,0]/RN),CY+(r0+p[:,2])*np.sin(-np.pi/2+p[:,0]/RN),p[:,1]-HH])
base=base-bend(Mf.extrude(out.offset(.2,M.JoinType.Round,2,32),3.),BR-TH-.1); t=CS(); x=0
for i,w in enumerate(('Code','Play','Learn','Snack')):
    k,wd=text(w,din(100),6.,.45); t=t+k.offset(.12,M.JoinType.Miter,2,32).translate((x,0)); x+=wd
    if i<3: t=t+circ(x+3.7,2.9,1.1); x+=7.4
s=min(1,98/x); t=t.scale((s,1)).translate((-x*s/2,5.2))+cap(-26,26,2.35,1.); st=Mf.extrude(out,TH); ink=Mf.extrude(t,.2+RAI).translate((0,0,TH-.2)); print('strip text',round(x*s,1),'mm, width factor',round(s,2)); base=max(base.decompose(),key=lambda g:g.volume()); one=base+mu; print('base + mug: pieces',sum(g.volume()>.01 for g in one.decompose()))
A={}; mv=lambda g: g.translate((0,12+9,HH)); add(A,'black',mv(base)); [add(A,c,mv(g)) for c,g in mug.items()]; add(A,'black',(st-ink).translate((0,-78,0))); add(A,'white',ink.translate((0,-78,0))); save('h',A)
# ---- everything in place, for pictures and fit
man=np.load(J+'ready/fit/man.npz'); mm=mk(man['v'],man['f']); bs={c:place(g).translate((0,0,-.8)) for c,g in bk.items()}; bu=U(bs.values()); sb={'black':bend(st-ink,BR-TH),'white':bend(ink,BR-TH)}
print('overlap mm3: books/base',round((bu^base).volume(),3),'books/man',round((bu^mm).volume(),3),'man/base',round((mm^base).volume(),3),'mug/man',round((mu^mm).volume(),3),'strip/base',round((sb['black']^base).volume(),3),'| books free way down',round(max((bu.translate((0,0,d))^(base+mm)).volume() for d in (.5,1.5,4,8,15)),3))
P_=bu.bounding_box(); print('books to the rim, mm',round(BR-max(np.hypot(P_[0],P_[1]-CY),0),2),'to the man',round(bu.min_gap(mm,6.),2),'books stand on',round(foot.area()),'mm2')
V,F,L=[],[],[]; n=0; pal=['black','white','jeans','yellow','green','pink','red']
for B in ({'black':base},mug,bs,sb):
    for c,m in B.items(): g=m.to_mesh(); v=np.asarray(g.vert_properties)[:,:3]; f=np.asarray(g.tri_verts); V.append(v[f].reshape(-1,3)); L.append(np.full(len(f),pal.index(c)))
v=np.vstack(V)+[0,0,HH]; np.savez(O+'scene.npz',v=v.astype(np.float32),f=np.arange(len(v)).reshape(-1,3),l=np.concatenate(L))
