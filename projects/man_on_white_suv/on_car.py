"""on_car.py [TZ=26.5] [TY=-1.5] : the coloured man sits on the bonnet of the car (car/w/r.npz, render copy) -> car/w/whole.npz for pictures.  Labels: 0 white 1 black 2 silver 3 orange 4 red 5 skin 6 blue 7 gold."""
import sys,numpy as np; sys.path.insert(0,'scripts'); import npz_store
J='projects/man_on_white_suv/'; K=0.9229/(150/180.); tz=(float(sys.argv[1]) if len(sys.argv)>1 else 26.5)*K; ty=(float(sys.argv[2]) if len(sys.argv)>2 else -1.5)*K
c=np.load(J+'car/w/r.npz'); m=np.load(J+'color_r1/work/man170.npz'); L=np.array([5,1,0,6,7])[m['l']]; v=m['v']+[0,ty,tz]
np.savez(J+'car/w/whole.npz',v=np.concatenate([c['v'],v]),f=np.concatenate([c['f'],m['f']+len(c['v'])]),l=np.concatenate([c['l'],L])); print('total height %.1f mm, length %.1f'%(v[:,2].max(),c['v'][:,1].max()-min(c['v'][:,1].min(),v[:,1].min())),len(c['f'])+len(m['f']),'faces')
