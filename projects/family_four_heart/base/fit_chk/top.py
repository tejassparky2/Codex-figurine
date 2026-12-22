import sys; sys.path.insert(0,'scripts')
import numpy as np
try: import npz_store
except: pass
from PIL import Image,ImageDraw,ImageFont
R='projects/family_four_heart/'
def cut(v,f,z):
    d=v[f][:,:,2]-z; m=(d.min(1)<0)&(d.max(1)>0); t=v[f[m]]; dd=d[m]; out=[]
    for a,b in((0,1),(1,2),(2,0)):
        pass
    S=[]
    for T,D in zip(t,dd):
        p=[]
        for a,b in((0,1),(1,2),(2,0)):
            if D[a]*D[b]<0: s=D[a]/(D[a]-D[b]); p.append((T[a]+s*(T[b]-T[a]))[:2])
        if len(p)==2: S.append(p)
    return np.array(S)
if __name__=='__main__':
    A=np.load(R+'base/assembled.npz'); bv,bf=A['bv'],A['bf']; o=A['fig_off']; print('base',bv.min(0),bv.max(0),'fig_off',o)
    zt=bv[:,2].max(); u,c=np.unique(bv[:,2].round(2),return_counts=True); print('levels',[(float(a),int(b)) for a,b in zip(u,c) if b>40])
    P=cut(bv,bf,zt-.5); print('pocket segs',len(P))
    F={n:np.load(R+p) for n,p in dict(mom='ready/w9_mom/mom.npz',girl='ready/parts6/girl_uw.npz',dad='ready/parts6/dad_uw.npz',boy='ready/final/boy.npz').items()}
    S=14; W=int(122*S); H=int(80*S); im=Image.new('RGB',(W,H),'white'); d=ImageDraw.Draw(im); q=lambda p:((p[0]+61)*S,(40-p[1])*S)
    C=dict(mom='#d01010',girl='#e0509a',dad='#7a4a20',boy='#1060c0')
    for n,z in F.items():
        v=z['v']+o; 
        for h,w in((.3,3),(1.0,1)):
            for s in cut(v,z['f'],zt-1+h if False else o[2]+h): d.line([q(s[0]),q(s[1])],fill=C[n],width=w)
        g=cut(v,z['f'],o[2]+.3).reshape(-1,2); print(n,'sole x',g[:,0].min().round(1),g[:,0].max().round(1),'y',g[:,1].min().round(1),g[:,1].max().round(1),'min z',v[:,2].min())
    for s in P: d.line([q(s[0]),q(s[1])],fill='black',width=3)
    im.save(R+'base/fit_chk/top.png')
