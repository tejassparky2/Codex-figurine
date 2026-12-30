"""real_pics.py : pictures of the car as it comes out of the print files: every part with its real gap, real filament colours -> renders/Car-final.jpg, Car-joints.jpg, Car-glue-order.jpg"""
import sys,json,subprocess,numpy as np,cv2,glob; from PIL import Image,ImageDraw,ImageFont; sys.path.insert(0,'scripts'); import npz_store
J='projects/man_on_white_suv/'; W=J+'car/w/'; Q=json.load(open(J+'seat_man9.json')); PAL='#F4F4F2,#141416,#A3AAB0,#F28A1E,#C8241C,#E6BAA8,#14408C,#D9AE1E'
c=np.load(W+'car2.npz'); m=np.load(J+'ready/man/a0.npz'); b=np.load(J+'base/pill156/assembled.npz'); V,F,L=[],[],[]; n=0
def add(v,f,l):
    global n; V.append(v); F.append(np.asarray(f,np.int64)+n); L.append(np.asarray(l)); n+=len(v)
def crisp(v,f): t=v[f]; k=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); return t.reshape(-1,3),np.arange(3*len(f)).reshape(-1,3)
import os
np.savez(W+'tmp_c.npz',v=c['v'],f=c['f'],l=c['l']); subprocess.run([sys.executable,J+'car/show.py','tmp_c.npz'],check=True); r=np.load(W+'r.npz')
o=b['fig_off']; add(r['v']+o,r['f'],r['l']); add(m['v']+[0,Q['ty'],Q['tz']]+o,m['f'],np.array([5,1,0,6,7])[m['l']]); add(b['bv'],b['bf'],np.where(b['bl']==0,1,0)); v=np.concatenate(V); np.savez(W+'final.npz',v=v,f=np.concatenate(F),l=np.concatenate(L)); print('height %.1f length %.1f width %.1f'%tuple(np.ptp(v,0)[[2,1,0]]))
subprocess.run([sys.executable,'scripts/quick_render.py',W+'fi',W+'final.npz','--pal',PAL,'--white','--shot','front:0','--shot','q:-38','--shot','left:-90','--shot','right:90','--shot','back:180','--shot','bq:-142','--shot','top:-60:-60,60,95,165,20,125','--shot','side:-90:-60,60,85,175,20,125','--shot','rear:-155:-60,60,190,262,20,125','--shot','bon:-25:-50,50,-30,50,40,125','--size','1500x1100'],check=True)
