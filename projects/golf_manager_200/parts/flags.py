"""flags.py : the five flags with their poles, the name plate and the pole of the red flag, all lying flat for the A1: gold, dark brown letters 0.6 mm raised.  Sizes read off the customer's picture (0.2313 mm a pixel at 200 mm).
Words come from input/words_local.json (never pushed).  -> parts/a/f_gold.npz f_text.npz (plate), flags_3d.npz (standing in the bag, for the pictures), and the smallest line widths"""
import sys,json; sys.path[:0]=['.','scripts']; import numpy as np,manifold3d as mf; from pipeline import basekit as bk; J='projects/golf_manager_200/'; O=J+'parts/a/'; M=mf.Manifold; CS=mf.CrossSection; mf.set_circular_segments(64); W=json.load(open(J+'input/words_local.json',encoding='utf-8')); BAG=json.load(open(J+'parts/b/poles.json')); FONT='C:/Windows/Fonts/calibrib.ttf'
def text(s,cap,wide=None):
    r=bk.line_polygons(s,FONT)[0]; c=CS([np.asarray(p,float)[:,:2] for p in r],mf.FillRule.EvenOdd) if not isinstance(r,CS) else r
    h=bk.line_polygons('H',FONT)[0]; h=h if isinstance(h,CS) else CS([np.asarray(p,float)[:,:2] for p in h],mf.FillRule.EvenOdd); k=cap/(h.bounds()[3]-h.bounds()[1]); c=c.scale((k,k)); b=c.bounds(); c=c.translate((-(b[0]+b[2])/2,-cap/2)); w=b[2]-b[0]
    if wide: c=c.scale((min(1.18,wide/w),1.))
    return c.offset(.07,mf.JoinType.Round).offset(-.18,mf.JoinType.Round).offset(.18,mf.JoinType.Round)
wave=lambda x,L:1.05*np.sin((np.asarray(x)/L*1.08+.02)*2*np.pi)      # height of the flag's middle line along its length, as in the picture: up, down, up at the end
def bend(cs,L,x0): return CS([np.c_[p[:,0],p[:,1]+wave(p[:,0]-x0,L)] for p in(dense(q,.6) for q in cs.simplify(.002).to_polygons())],mf.FillRule.Positive)
def bar(r,L): a=np.linspace(0,np.pi,40); return M.extrude(CS([[(-r+.2,0),(r-.2,0),(r,.2)]+[(r*np.cos(t),r+r*np.sin(t)) for t in a]+[(-r,.2)]],mf.FillRule.Positive),L).rotate((90,0,0))      # lying bar: flat back on the plate, upright sides, round front
ball_=lambda r,y:M.sphere(r).translate((0,y,r)).trim_by_plane((0,0,1),r)+M.cylinder(r+.001,r).translate((0,y,0))
def dense(P,d=.5): P=np.asarray(P,float); return np.vstack([np.linspace(a,b,max(2,int(np.hypot(*(b-a))/d)+1))[:-1] for a,b in zip(P,np.roll(P,-1,0))])
R=1.75; H=12.4; PT=2.0; LT=.6
def flag(s,L,plen):
    """x: pole at 0, flag to the right; y: 0 = top of the sleeve; z: back 0"""
    x1=L-2.4; f=CS([dense([(1.5,-H/2),(x1,-H/2),(x1-4.4,0),(x1,H/2),(1.5,H/2)])],mf.FillRule.Positive).offset(-.6,mf.JoinType.Round).offset(.6,mf.JoinType.Round); f=bend(f,x1,0.); my=-5.6
    g=bar(R,plen)+bar(2.3,11.0)+ball_(2.45,1.3)+M.extrude(f,PT).translate((0,my,0)); t0=text(s,6.4,None); w=t0.bounds()[2]-t0.bounds()[0]; room=x1-4.4-1.6-(2.4+1.6); t=text(s,6.4,min(room,w*1.12)); w=t.bounds()[2]-t.bounds()[0]; xm=2.4+1.6+room/2; t=bend(t.translate((xm,0)),x1,0.).translate((0,my)); print('%-26s flag %.1f mm, letters 6.4 high, %.1f long of %.1f, thinnest line %.2f mm'%('line of %d signs'%len(s),L,w,room,bk.min_stroke_mm(t))); return g,M.extrude(t,LT+.2).translate((0,0,PT-.2)),t
TOP=[171.9-15.85*i for i in range(5)]; LEN=[97.4,78.9,81.2,73.4,70.5]; z0=BAG['floor']+BAG['foot']-BAG['deep']+.1; gold=[]; txt=[]; G3=[]; T3=[]
for i,s in enumerate(W['flags']):
    g,t,_=flag(s,LEN[i],TOP[i]-z0); d=(-64+9.*i,104-15.85*i,0); gold.append(g.translate(d)); txt.append(t.translate(d)); up=lambda m:m.rotate((90,0,0)).translate((BAG['x'][i],BAG['y']+R,TOP[i])); G3.append(up(g)); T3.append(up(t))
# name plate
PW,PH=138.,24.; rr=CS.batch_hull([CS.circle(2.5,64).translate((x*(PW/2-2.5),y*(PH/2-2.5))) for x in(-1,1) for y in(-1,1)]); L=[text(W['plate'][0],6.8,96.),text(W['plate'][1],4.3,94.),text(W['plate'][2],4.3,109.)]; yy=[6.3,-1.6,-7.9]; pt=sum((c.translate((0,y)) for c,y in zip(L,yy)),CS()); print('plate lines',[round(c.bounds()[2]-c.bounds()[0],1) for c in L],'thinnest',[round(bk.min_stroke_mm(c),2) for c in L]); pg=M.extrude(rr,PT); ptx=M.extrude(pt,LT+.2).translate((0,0,PT-.2)); d=(2,-36,0); gold.append(pg.translate(d)); txt.append(ptx.translate(d))
rod=bar(2.0,66)+ball_(2.7,1.); gold.append(rod.rotate((0,0,90)).translate((-60,-58,0)))
tx=sum(txt,M()); g=sum(gold,M())-tx
def arr(m,k=0): u=m.to_mesh(); f=np.asarray(u.tri_verts).astype(np.int64); return dict(v=np.asarray(u.vert_properties)[:,:3].astype(float),f=f,l=np.full(len(f),k))
pl=pg.translate(d)-ptx.translate(d); np.savez(O+'f_plate.npz',**arr(pl)); np.savez(O+'f_platetext.npz',**arr(ptx.translate(d))); np.savez(O+'f_gold.npz',**arr(g-pg.translate(d))); np.savez(O+'f_text.npz',**arr(sum(txt[:5],M()))); b=(g+tx).bounding_box(); print('plate',np.round(b,1),'gold pieces',len(g.decompose()),'letters',len(tx.decompose()))
np.savez(O+'plate_gold.npz',**arr(pg-ptx)); np.savez(O+'plate_text.npz',**arr(ptx)); a,c=arr(sum(G3,M()),0),arr(sum(T3,M()),1); np.savez(O+'flags_3d.npz',v=np.vstack([a['v'],c['v']]),f=np.vstack([a['f'],c['f']+len(a['v'])]),l=np.r_[a['l'],c['l']])
gg=[G3[i].min_gap(G3[k],5) for i in range(5) for k in range(i)]; print('flags beside each other in the bag, least gap',round(min(gg),2))
