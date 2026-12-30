"""pill_base.py FIGURE.npz OUT_DIR --text "..." [--height 27.5] [--ink 15] [--width 0] : base with fully ROUND ENDS for long things (a car): two half circles joined, as narrow as the wheels allow, never longer than the car.
Owner 2026-12-29 (white SUV): "Make round base or base which fits this figurine well".  A full circle under the same wheels would be ~203 mm wide.
The name is a FLAT strip (1.0 mm, letters 0.6 proud: prints clean, lying down), it bends round the front into its own place.  Feet / wheels stand 1 mm deep in pockets.
-> OUT/base_black.npz, base_white.npz (one plate: base + strip, for a1_volumes_project.py), assembled.npz (bv bf bl, fig_off) for pictures, pill.json.  The text is never written anywhere else."""
import argparse,json,sys; from pathlib import Path
import numpy as np, manifold3d as m3
R_=Path(__file__).resolve().parent.parent; sys.path[:0]=[str(R_),str(R_/'scripts')]
import npz_store                                       # noqa: F401
from pipeline import basekit as BK
a=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('figure'); a.add_argument('out'); a.add_argument('--text',required=True); a.add_argument('--height',type=float,default=27.5); a.add_argument('--ink',type=float,default=15.); a.add_argument('--width',type=float,default=0.); a.add_argument('--low',type=float,default=3.); a.add_argument('--clear',type=float,default=.4); a=a.parse_args()
H,POCKET,CLEAR,RIM,BEV,TS,RAISE,GAP=a.height,1.,a.clear,2.6,1.2,1.,.6,.12; out=Path(a.out); out.mkdir(parents=True,exist_ok=True); g=np.load(a.figure); V,F=g['v'].astype(float),g['f'].astype(np.int64)
s=V[V[:,2]<a.low]; x0,x1,y0,y1=s[:,0].min(),s[:,0].max(),s[:,1].min(),s[:,1].max(); cx=(x0+x1)/2; hw=(x1-x0)/2+CLEAR+RIM; body=(V[:,1].min(),V[:,1].max())
best=None                                              # radius: small = narrow but long, large = wide and short; the narrowest whose ends stay under the car
for R in np.arange(np.ceil(hw)+1,hw+40,.5):
    k=np.sqrt(max(R*R-hw*hw,0)); L0,L1=y0-RIM+k-R,y1+RIM-k+R
    if a.width: best=(a.width/2,)+tuple((lambda k:(y0-RIM+k-a.width/2,y1+RIM-k+a.width/2))(np.sqrt((a.width/2)**2-hw*hw))); break
    if L0>=body[0]+1.5 and L1<=body[1]-1.5: best=(R,L0,L1); break
R,L0,L1=best; c0,c1=L0+R,L1-R; n=240; q=lambda r:m3.CrossSection.circle(r,n)
def prism(r,z0,z1): return m3.Manifold.batch_hull([m3.Manifold.cylinder(z1-z0,r,r,n).translate([cx,y,z0]) for y in (c0,c1)])
base=m3.Manifold.batch_hull([prism(R,.25,H-BEV),prism(R-.25,0,H-BEV),prism(R-BEV,2,H)])      # plate side: 0.25 mm at most, a big bevel hangs in the air and curls (rule holds-plate, 30 Dec)
fit=BK.measure_fit(V,F,low_mm=a.low); feet=m3.CrossSection([np.array(p,float) for p in fit['feet1p5']],m3.FillRule.NonZero).offset(CLEAR,m3.JoinType.Round); base=base-feet.extrude(POCKET+1).translate([0,0,H-POCKET])
P,_=BK.line_polygons(a.text); Q=np.vstack(P); k=a.ink/np.ptp(Q[:,1]); cs=m3.CrossSection([np.ascontiguousarray(p) for p in P],m3.FillRule.EvenOdd).translate([-(Q[:,0].min()+Q[:,0].max())/2,-(Q[:,1].min()+Q[:,1].max())/2]).scale([k,k]); tw=np.ptp(Q[:,0])*k
sh=H-2*3.2; sw=min(tw+20,np.pi*(R-TS)*.80); rr=lambda w,h,r:m3.CrossSection.square([w-2*r,h-2*r],True).offset(r,m3.JoinType.Round,2,64); Rn=R-TS/2                      # neutral radius of the bent strip
flat=rr(sw,sh,3.).extrude(TS); let=cs.extrude(RAISE).translate([0,0,TS])
def bend(m,r0): return m.refine_to_length(1.2).warp_batch(lambda p:np.c_[cx+(r0+p[:,2])*np.sin(p[:,0]/Rn),c0-(r0+p[:,2])*np.cos(p[:,0]/Rn),p[:,1]+H/2])
place=bend(rr(sw+2*GAP,sh+2*GAP,3.+GAP).extrude(TS+3),R-TS-GAP); base=base-place; bs,bl=bend(flat,R-TS),bend(let,R-TS)
def arr(m): u=m.to_mesh(); return np.asarray(u.vert_properties)[:,:3].astype(float),np.asarray(u.tri_verts).astype(np.int64)
def cat(L):
    v,f,n=[],[],0
    for A,B in L: v.append(A); f.append(B+n); n+=len(A)
    return np.concatenate(v),np.concatenate(f)
def sv(name,L): v,f=cat(L); np.savez(out/name,v=v,f=f,l=np.zeros(len(f),int))
mid=[-cx,-(L0+L1)/2,0]; X=R+4+sh/2; turn=lambda m:m.rotate([0,0,90]).translate([X,0,0]); sv('base_black.npz',[arr(base.translate(mid)),arr(turn(flat))]); sv('base_white.npz',[arr(turn(let))])
L=[arr(base),arr(bs),arr(bl)]; v,f=cat(L); np.savez(out/'assembled.npz',bv=v,bf=f,bl=np.concatenate([np.zeros(len(L[0][1])+len(L[1][1]),int),np.ones(len(L[2][1]),int)]),fig_off=np.array([0,0,H-POCKET-V[:,2].min()]))
info=dict(size_mm=[round(2*R,1),round(L1-L0,1),H],body_length=round(body[1]-body[0],1),under_the_car=[round(L0-body[0],1),round(body[1]-L1,1)],strip_mm=[round(sw,1),round(sh,1),TS],text_mm=[round(tw,1),a.ink],text_turns_deg=round(float(np.degrees(tw/2/Rn)),1),bend_strain_percent=round(100*TS/2/Rn,2),thinnest_stroke=BK.min_stroke_mm(cs),bodies=[len(base.decompose()),len(flat.decompose())],full_circle_would_be=round(2*(np.hypot(hw,(y1-y0)/2+RIM)),1),strip_overlaps_base=round((bs^base).volume(),3),wheels_mm2=round(feet.area()))
(out/'pill.json').write_text(json.dumps(info,indent=1)); print(json.dumps(info))
