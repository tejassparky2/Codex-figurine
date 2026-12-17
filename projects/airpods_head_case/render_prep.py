"""merge the two unchanged parts in one spool colour: closed (as designed) and open (face swung on the case hinge)."""
import numpy as np, json
HEX='#4697BE'  # Light Blue spool measured in the owner's photo: bright strands #408AAA, white balance from the wall, light level from the Apricot spool + wall
P={n:np.load(f'work_{n}.npz') for n in ('Face','Body')}; FV,FF=P['Face']['v'].astype(float),P['Face']['f']; BV,BF=P['Body']['v'].astype(float),P['Body']['f']
def save(n,fv,yaw=0):
    v=np.r_[BV,fv]; a=np.radians(yaw); c,s=np.cos(a),np.sin(a); v=v@np.array([[c,s,0],[-s,c,0],[0,0,1]]); o=(v.max(0)+v.min(0))/2; v-=[o[0],o[1],v[:,2].min()]
    f=np.r_[BF,FF+len(BV)]; np.savez(f'renders/{n}.npz',v=v.astype(np.float32),f=f.astype(np.int32)); np.save(f'renders/{n}_lab.npy',np.zeros(len(f),np.int8)); print(n,np.ptp(v,axis=0).round(1))
json.dump({'palette':[HEX]},open('renders/pal.json','w')); save('closed',FV)
h=np.array([-24.5,-13.5]); a=np.radians(-100); c,s=np.cos(a),np.sin(a); q=FV.copy(); d=q[:,:2]-h; q[:,0]=h[0]+c*d[:,0]-s*d[:,1]; q[:,1]=h[1]+s*d[:,0]+c*d[:,1]; save('open',q)
