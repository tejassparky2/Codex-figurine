"""shoes of the glued family (girl where she really stands) on the flat base, from above: room to every edge"""
import sys; sys.path.insert(0,'projects/family_four_heart/base/fit_chk'); from cam import *; from top import cut
from PIL import ImageDraw,ImageFont
A=np.load(R+'base_flat/assembled.npz'); bv,bf,o=A['bv'],A['bf'],A['fig_off']; print('base',bv.min(0),bv.max(0),'figures moved by',o)
zt=bv[:,2].max(); T=bv[np.abs(bv[:,2]-zt)<.02]; print('flat top x',T[:,0].min(),T[:,0].max(),'y',T[:,1].min(),T[:,1].max())
u=np.unique(bv[:,2].round(2)); print('heights near the top',u[u>zt-1.5])
S=14; W=int(124*S); H=int(80*S); im=Image.new('RGB',(W,H),'white'); d=ImageDraw.Draw(im); q=lambda p:((p[0]+62)*S,(40-p[1])*S); allp=[]
for s in cut(bv,bf,zt-.05): d.line([q(s[0]),q(s[1])],fill='black',width=4)
for n,p,c in(('boy','ready/parts5/boy.npz','#1060c0'),('dad','ready/parts6/dad_uw.npz','#7a4a20'),('mom','ready/w9_mom/mom.npz','#d01010'),('girl','base_flat/girl_moved.npz','#e0509a')):
    z=np.load(R+p); g=cut(z['v']+o,z['f'],o[2]+1.0); [d.line([q(s[0]),q(s[1])],fill=c,width=4) for s in g]; g=g.reshape(-1,2); allp.append(g); print(n,'lowest',round(float((z['v']+o)[:,2].min()),3),'shoes x',g[:,0].min().round(1),g[:,0].max().round(1),'y',g[:,1].min().round(1),g[:,1].max().round(1))
g=np.vstack(allp); print('room: left',round(g[:,0].min()-T[:,0].min(),1),'right',round(T[:,0].max()-g[:,0].max(),1),'front',round(g[:,1].min()-T[:,1].min(),1),'back',round(T[:,1].max()-g[:,1].max(),1))
im.save(R+'base_flat/feet_flat.png')
