"""legs.py k solid(0/1) extra_g : do the legs stand the parcel with a heavy head?  ship_strength.measure on body + neck (the head hangs on its spring), the head is added as a weight at its balance point."""
import sys,numpy as np; sys.path[:0]=['scripts/qa','scripts','projects/couple_remote_bag/heads']; import ship_strength as s,pics,seat
k=sys.argv[1]; P=[pics.L(k+n) for n in('_body','_neck')]; V=np.vstack([p[0] for p in P]); o=np.cumsum([0]+[len(p[0]) for p in P]); F=np.vstack([p[1]+o[i] for i,p in enumerate(P)]); bands=[(3,24)] if k=='w' else []
R,M=s.measure(V,F,3,.42,.10,bands,vx=.35); z0=V[:,2].min(); hz=seat.SEATS[k][2]+seat.FREE-(4 if k=='w' else 1)-z0
for name,add in(('head as it is now',16. if k=='w' else 13.4),('half heavy',26. if k=='w' else 20.),('new heavy head',37. if k=='w' else 27.)):
    b=min(R,key=lambda r:r['W']/(r['grams']*r['lever']+add*max(hz-r['z'],0))); print({'w':'HER','m':'HIM'}[k],name,'weakest at %.0f mm: breaks at %.0f g of shock (rule: 120 or more)'%(b['z'],25*b['W']/((b['grams']*b['lever']+add*(hz-b['z']))*9.81e-3)),'| all',round(M+add),'g')
