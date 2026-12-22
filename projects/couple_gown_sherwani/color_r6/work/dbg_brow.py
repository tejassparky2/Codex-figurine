import sys; sys.path.insert(0,'..')
import numpy as np, r6, hmap, s_brows as SB
from scipy import ndimage as ndi
d = r6.load(r6.IN/'bride.npz'); spec = SB.BROWS['bride_R']; part, c, rb, half = spec
V,F,L = d['v'],d['f'],d['l']; cen=V[F].mean(1); N,ar=r6.normals(V,F)
near = r6.ball(V,F,c,rb,cen)&(L==1); n=(N[near]*ar[near,None]).sum(0); n/=np.linalg.norm(n)
sel = r6.ball(V,F,c,half*2.2,cen); pr = hmap.Proj(V,F,c,n,[0,0,1],half,SB.PPM,sel)
ids=pr.ids; ok=ids>=0; fid=np.maximum(ids,0); Lim=np.where(ok,L[fid],-1)
fixed=r6.design_fixed(V,F,d['protect'],0.4,cen)
B,Mk,hair,seed0,info = SB.trace(pr,Lim,ok&near[fid],ok&fixed[fid],'x',None)
zone_img = ndi.binary_dilation(B, iterations=int(0.8*SB.PPM)) & ok & ~hair
outside_black = zone_img & ~ndi.binary_dilation(B,iterations=3) & (Lim==1)
f = np.unique(ids[outside_black]); print('black faces outside B in zone', len(f))
sdf = hmap.sdf_of(B, SB.PPM, 1.0)
allow = sel & ~fixed & ~d['cap'] & np.isin(L,[0,1])
print(' allowed', allow[f].sum(), 'fixed', fixed[f].sum(), 'hair-img?')
s = pr.vfield(V,F,sdf,allow,0.5)
vv = np.isfinite(s[F[f]]).all(1); print(' all verts valid', vv.sum(), 'of', len(f))
print(' sdf at verts (median)', np.nanmedian(s[F[f]]))
bad=f[~vv]; print(' example invalid face verts', s[F[bad[:3]]])
