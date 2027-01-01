import sys,numpy as np; sys.path.insert(0,'projects/family_four_bust/parts'); import rays; from who import person
z=np.load('projects/family_four_bust/color_r1/work/f8.npz'); v,f,l=z['v'].astype(float),z['f'].astype(np.int64),z['l'].astype(int); p,*_,a,c,q,ar,cen,col=person(v,f,l); np.save('projects/family_four_bust/parts/p_f8.npy',p); print({i:round(a[p==i].sum()) for i in np.unique(p)}, 'hand', c[p==5].min(0).round(1), c[p==5].max(0).round(1))
def ways(front,back,name,angs):
    k=front|back; g=np.where(front,1,0).astype(np.int8)
    for an in angs:
        x=np.radians(an); t,w,sg,n,u0,w0,R=rays.cross(v,f,np.where(k,g,2).astype(np.int8),(-np.sin(x),np.cos(x)),h=.25); m=t.shape[2]//2; E,X,we,wx=t[:,:,0::2][:,:,:m],t[:,:,1::2][:,:,:m],w[:,:,0::2][:,:,:m],w[:,:,1::2][:,:,:m]; ok=np.isfinite(X)
        BB,AA,BA,AB=[ok&(we==i)&(wx==j) for i,j in((1,1),(0,0),(1,0),(0,1))]; lo=np.where(BB,X,np.where(BA,E,-np.inf)).max(2); hi=np.where(AA,E,np.where(BA,X,np.inf)).min(2); c_=np.isfinite(lo)&np.isfinite(hi)&(lo>hi+.05)
        print(f'{name} {an:4d} deg: joint {BA.any(2).sum()*.0625:.0f} mm2, hooks {AB.any(2).sum()*.0625:.1f} mm2, in the way {c_.sum()*.0625:.1f} mm2, deepest {np.where(c_,lo-hi,0).max():.1f} mm')
ways(p>=2,p<2,'mother+boy into father',(0,10,20,30)); ways(np.isin(p,[3,6]),np.isin(p,[2,5]),'small boy into mother',range(-40,81,20))
