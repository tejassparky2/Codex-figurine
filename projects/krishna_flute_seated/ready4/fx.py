"""pick by pixel in a named view (same views as the spot sheet), then: grow over the bead up to the sculpted crease / take the same-colour patch"""
import sys,numpy as np; sys.path[:0]=['scripts','scripts/qa']; import spot_fix as SF, review_crops as RC
from scipy.sparse import csr_matrix; from scipy.sparse.csgraph import connected_components as CCo; from PIL import Image
W='projects/krishna_flute_seated/ready4/'; HX=["#EFC304","#E6BAA8","#00B51B","#3a3a40","#FFFFFF"]; G,S,GR,B,Wh=range(5)
VW=dict(cord=((103,135,36),7,90,0),stoleback=((157,165,29),8,180,0),stoleend=((190,138,7),8,-90,0),bead=((140,115,30),6,-45,0),chestL=((146,125,48),7,-45,0),chestF=((140,128,48),9,0,0),fluteback=((154,157,86),6,180,50),flutehand=((130,117,40),7,0,50),fluteside=((119,112,32),7,45,0),neckgold=((147,133,67),5,-45,0),neckblack=((116,129,66),6,45,0),armcrumb=((166,139,40),6,-135,0),cordM=((108,152,38),9,125,0),cordM2=((112,158,34),8,105,10),ropeL=((160,147,38),7,-135,0),neckg2=((149.6,135.6,71),4,-45,0),apron=((137,117,24),6,-45,0),k1=((139.5,128,51.5),3.5,20,0),k1b=((140,128,51.5),3.5,0,40),k2=((121,118,33),5,20,0),k2b=((124,118,33),6,0,60),k3=((128,116,24),6,20,0),k3b=((128,116,24),6,-30,15),k3r=((146,116,24),7,20,0),o8=((142.5,142.3,80.8),4.74,-75,0),o11=((134.5,129.2,42.3),4.29,45,45),o12=((137.7,129.5,44),4.245,-30,0),o16=((152,134.3,29.7),3.84,-120,20),o18=((144.3,133.1,30.9),3.75,-30,0),o28=((127.5,133.2,32.4),3.21,30,20),o31=((127,121.7,39.5),3.12,75,20),o36=((149,144.7,68.5),3,15,45),o44=((128.7,131.9,36),3,0,45),o55=((119.2,137,33.4),3,0,20),o56=((152.1,138.7,35.9),3,-105,0),o67=((151.3,136.4,33.5),3,-105,0),b1=((136,126,31),9,0,-10),b2=((136,126,33),9,0,25),b3=((136,126,31),9,-35,0),b4=((136,126,31),9,40,10),belt=((108,152,37),8,95,50),beltL=((160,152,28),8,-95,50),chestT=((132,125,48),10,0,55),neckT=((148,135,66),7,-20,40),neckU=((132,132,60),9,15,35),stole2=((183,122,8),8,-45,20),stolechest=((150,125,42),6,0,50),thumb=((133,127,42),6,-40,15),thumb2=((133,127,40),6,0,-40),ring=((106,136,74),5,135,0),crownL=((107,152,93),5,110,0),chain0=((124,128,46),6,20,0),under=((135,114,18),9,0,-40),cordL=((165,150,34),8,-90,0),cordB=((113,161,50),12,180,0),chestR=((126,127,56),7,-20,0))
class M:
    def __init__(s,f):
        z=np.load(f); s.V,s.F,s.l=z['v'],z['f'],z['l'].astype(int).copy(); s.l0=s.l.copy(); s.C=RC.Crops(s.V,s.F,s.l,HX,-1); p=np.load(W+'pc.npz'); s.A,s.B,s.con=p['A'],p['B'],p['con']; s.id={}
    def at(s,v,x,y):
        if v not in s.id: a,h,yw,e=VW[v]; s.id[v]=SF.panel(s.C,a,h,yw,e,HX)[1]
        i=s.id[v][y,x]; assert i>=0,(v,x,y); return int(i)
    def reg(s,seeds,ok,near): # connected faces to the seeds over allowed edges
        q=ok&near[s.A]&near[s.B]; n=len(s.F); _,c=CCo(csr_matrix((np.ones(q.sum()),(s.A[q],s.B[q])),shape=(n,n)),directed=False); return np.isin(c,c[seeds])&near
    def grow(s,v,P,to,R=2.,th=12,frm=None):
        sd=[s.at(v,x,y) for x,y in P]; near=np.zeros(len(s.F),bool)
        for i in sd: near|=np.linalg.norm(s.C.cen-s.C.cen[i],axis=1)<R
        r=s.reg(sd,s.con<th,near); r&=(np.isin(s.l,frm) if frm else True); c=r&(s.l!=to); print(f'grow {v} {P} -> {to}: region {s.C.area[r].sum():.2f} mm2, changed {s.C.area[c].sum():.2f}'); s.l[r]=to; return r
    def patch(s,v,P,to,R=6.):
        sd=[s.at(v,x,y) for x,y in P]; near=np.zeros(len(s.F),bool)
        for i in sd: near|=np.linalg.norm(s.C.cen-s.C.cen[i],axis=1)<R
        r=s.reg(sd,s.l[s.A]==s.l[s.B],near); print(f'patch {v} {P} {s.l[sd]} -> {to}: {s.C.area[r].sum():.2f} mm2'); s.l[r]=to; return r
def sheet(m,names,out,clay=False):
    a=np.array(HX); ims=[]
    for n in names:
        at,h,y,e=VW[n]; m.C.L=m.l0; o,*_=SF.panel(m.C,at,h,y,e,HX); m.C.L=m.l; k,*_=SF.panel(m.C,at,h,y,e,HX,clay); ims.append((SF.ruler(o,n),SF.ruler(k,'clay' if clay else 'now')))
    m.C.L=m.l; W2=4*SF.PX; H=-(-len(ims)//2)*SF.PX; c=Image.new('RGB',(W2,H),'white')
    for q,(o,k) in enumerate(ims): c.paste(o,(q%2*2*SF.PX,q//2*SF.PX)); c.paste(k,(q%2*2*SF.PX+SF.PX,q//2*SF.PX))
    c.save(out,quality=92)
