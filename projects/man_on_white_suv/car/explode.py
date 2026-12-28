"""explode.py : all parts of the car pulled apart -> renders/Car-parts.jpg (what is printed where, what is glued)."""
import numpy as np,glob,os,trimesh,subprocess,sys
W='projects/man_on_white_suv/car/w/'; V,F,L=[],[],[]; n=0
def add(v,f,l,d):
    global n; V.append(v+np.array(d,float)); F.append(f+n); L.append(np.full(len(f),l)); n+=len(v)
def ld(q): z=np.load(W+q); return z['v'],z['f']
def split(q): v,f=ld(q); return [(np.asarray(p.vertices),np.asarray(p.faces)) for p in trimesh.Trimesh(v,f,process=False).split(only_watertight=False)]
for c in range(5):
    for nm,dy in (('front',-22),('rear',22)):
        if os.path.exists(W+f'h_{nm}_{c}.npz'): add(*ld(f'h_{nm}_{c}.npz'),c,(0,dy,0))
add(*ld('u_floor.npz'),1,(0,0,-45))
for q in split('u_rail.npz'): add(*q,1,(0,0,28))
add(*ld('u_apron.npz'),1,(0,62,-4)); add(*ld('i_glass_rear.npz'),1,(0,58,14)); add(*ld('i_bar.npz'),2,(0,78,0)); add(*ld('i_emblem.npz'),2,(0,96,0)); add(*ld('i_brake.npz'),4,(0,60,30))
for q in split('i_glass_side.npz'): s=np.sign(q[0][:,0].mean()); add(*q,1,(s*42,0,12))
for a in ('i_lamps.npz','i_reflectors.npz'):
    for q in split(a): add(*q,4,(np.sign(q[0][:,0].mean())*16,62,0))
for c in (0,1,2):
    for q in split(f'm_{c}.npz'): add(*q,c,(np.sign(q[0][:,0].mean())*30,-46,16))
for a,c in (('w_1.npz',1),('w_2.npz',2)):
    for q in split(a): m=q[0].mean(0); add(*q,c,(np.sign(m[0])*48,-22 if m[1]<130 else 22,-12))
np.savez(W+'explode.npz',v=np.concatenate(V),f=np.concatenate(F),l=np.concatenate(L))
subprocess.run([sys.executable,'scripts/quick_render.py',W+'ex',W+'explode.npz','--pal','#EFEFED,#141416,#A9ADB2,#F28A1E,#C8241C','--gold','9','--white','--shot','a:-140','--shot','b:-40','--size','1800x1300'],check=True,capture_output=True)
import cv2; cv2.imwrite('projects/man_on_white_suv/renders/Car-parts.jpg',np.vstack([cv2.imread(W+'ex_a.png'),cv2.imread(W+'ex_b.png')]),[1,92])
