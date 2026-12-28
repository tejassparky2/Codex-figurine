"""on_car.py [TZ=26.5] [TY=-1.5] : the coloured man sits on the bonnet of the car (car/w/r.npz, render copy) -> car/w/whole.npz for pictures.  Labels: 0 white 1 black 2 silver 3 orange 4 red 5 skin 6 blue 7 gold."""
import sys,numpy as np; sys.path.insert(0,'scripts'); import npz_store
J='projects/man_on_white_suv/'; K=0.8333/(150/180.); tz=(float(sys.argv[1]) if len(sys.argv)>1 else 26.5)*K; ty=(float(sys.argv[2]) if len(sys.argv)>2 else -1.5)*K
c=np.load(J+'car/w/r.npz'); m=np.load(J+'color_r1/work/man_seat.npz'); L=np.array([5,1,0,6,7])[m['l']]; v=m['v']+[0,ty,tz]
V=np.concatenate([c['v'],v]); F=np.concatenate([c['f'],m['f']+len(c['v'])]); LL=np.concatenate([c['l'],L]); note=''
if '--no-base' not in sys.argv:                          # + the base with its plaque (fig.py base -> assembled.npz): black, letters white
    b=np.load(J+'base/assembled.npz'); V=V+b['fig_off']; n=len(V); V=np.concatenate([V,b['bv'],b['pv']]); F=np.concatenate([F,b['bf']+n,b['pf']+n+len(b['bv'])]); LL=np.concatenate([LL,np.ones(len(b['bf']),int),np.where(b['pl']==0,1,0)]); note='with the base'
np.savez(J+'car/w/whole.npz',v=V,f=F,l=LL); print('total height %.1f mm'%V[:,2].max(),note,'| length %.1f'%np.ptp(V[:,1]),'width %.1f'%np.ptp(V[:,0]),len(F),'faces')
