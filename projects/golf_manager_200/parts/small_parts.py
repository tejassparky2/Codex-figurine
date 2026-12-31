"""small_parts.py : the small glued parts of the golf man, made flat (z up, back on z 0): badge (blue disc + gold sign), belt buckle, watch, club (Tripo's shaft and head + straight grip).  -> parts/w/p_*.npz (flat) and on_man.npz (all on their places, for the pictures).
labels as man.npz: 0 skin 1 black 2 white 3 navy 4 beige 5 gold 6 brown 7 silver"""
import sys,json; sys.path[:0]=['scripts','scripts/auto','projects/golf_manager_200/art']; import numpy as np,manifold3d as mf; J='projects/golf_manager_200/'; O=J+'parts/w/'; M=mf.Manifold; CS=mf.CrossSection; mf.set_circular_segments(96); FR=json.load(open(O+'frames.json')); cut=FR['cut']
def arr(m,k): u=m.to_mesh(); f=np.asarray(u.tri_verts).astype(np.int64); return np.asarray(u.vert_properties)[:,:3].astype(float),f,np.full(len(f),k)
def join(L): n=np.cumsum([0]+[len(a[0]) for a in L]); return np.vstack([a[0] for a in L]),np.vstack([a[1]+n[i] for i,a in enumerate(L)]),np.concatenate([a[2] for a in L])
def save(n,a): np.savez(O+n+'.npz',v=a[0],f=a[1],l=a[2])
def put(a,F): R=np.array(F['R']); return a[0]@R+np.array(F['o'])-[0,0,cut],a[1],a[2]
import badge_local as B; d=FR['badge']['d']; poly=lambda P:(np.array(P)-28)/56*d*[1,-1]
ring=CS([poly(B.OUT)[::-1]],mf.FillRule.NonZero)+CS([poly(B.OUT)],mf.FillRule.NonZero); hole=CS([poly(B.HOLE)[::-1]],mf.FillRule.NonZero)+CS([poly(B.HOLE)],mf.FillRule.NonZero); sign=ring-hole
badge=join([arr(M.cylinder(.8,d/2),3),arr(M.extrude(sign,.4).translate((0,0,.8)),5)]); print('badge: gold %.1f mm2, thinnest gold line about %.2f mm'%(sign.area(),2*min(sign.area()/sum(np.linalg.norm(np.diff(np.vstack([p,p[:1]]),axis=0),axis=1).sum() for p in sign.to_polygons()),9)))
def rr(w,h,r): return CS.batch_hull([CS.circle(r,48).translate((x*(w/2-r),y*(h/2-r))) for x in(-1,1) for y in(-1,1)])
b=FR['buckle']; w,h,t=b['w'],b['h'],min(b['out'],1.6)-.75; fr=M.extrude(rr(w,h,1.3)-rr(w-2.5,h-2.3,.6),t-.3)+M.extrude(rr(w-.5,h-.5,1.1)-rr(w-2.1,h-1.9,.75),t); pin=M.hull_points([(x,y,z) for x in(-w/2+.6,-w/2+3.4) for y in(-.45,.45) for z in(0,t-.1)]); BP=.8; buckle=join([arr(M.extrude(rr(w,h,1.3),BP),6),arr((fr+pin).translate((0,0,BP)),7)]);      # brown plate over the whole back = one flat glue face, silver frame on it: the belt still shows brown in the middle
print('buckle %.1f x %.1f x %.1f mm, glue area %.0f mm2'%(w,h,t,rr(w,h,1.3).area()))
z=np.load(O+'club_raw.npz'); C=M(mf.Mesh(z['v'].astype(np.float32),z['f'].astype(np.uint32))); c=FR['club']; a=np.array(c['axis']); s=np.array(c['start']); u=np.cross([0,1.,0],a); u/=np.linalg.norm(u); R=np.array([u,np.cross(a,u),a]); T=np.c_[R.T,s[:,None]]
grip=(M.cylinder(23.65,c['r']).translate((0,0,-12.6))+M.cylinder(1.6,c['r'],c['r']-1.4).translate((0,0,11.04))+M.cylinder(.6,c['r']-.5,c['r']).translate((0,0,-13.19))).transform(T); shaft=C.trim_by_plane(tuple(-a),float(-a@(s-a*13.0))).trim_by_plane((0,0,1),cut+.6); shaft+=M.extrude(C.slice(cut+1.8),1.21).translate((0,0,cut+.6));      # flat under the head: it stands on the green, the man 0.6 mm deeper in the pocket
club=join([arr(shaft.simplify(.01),7),arr(grip,1)]); club=(club[0]-[0,0,cut],club[1],club[2]); print('club length %.1f mm, shaft + head %.2f cm3'%(np.ptp(club[0][:,2]),shaft.volume()/1000),'lowest',club[0][:,2].min().round(2))
save('p_badge',badge); save('p_buckle',buckle); save('club',club); save('on_man',join([put(badge,FR['badge']),put(buckle,FR['buckle']),club]))
