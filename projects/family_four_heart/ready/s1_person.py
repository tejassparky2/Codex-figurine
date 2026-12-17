"""Who owns each face: boy 0, dad 1, mom 2, girl 3.  Graph cut (PyMaxflow), cheap along concave creases and between clothing
colours of different people; anchors = clothes colours + heads.  Cuts: boy | rest, girl | rest, then dad | mom.
usage: s1_person.py IN.npz OUT.npy"""
import sys; sys.path.insert(0,"scripts")
import numpy as np, maxflow, meshops
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); l=z["l"].astype(int)
N=["skin","black","white","brown","orange","red","blue","beige","denim","grey","pink"]; g=N.index
c=V[F].mean(1); x,y,h=c.T; nrm,A=meshops.face_normals_areas(V,F); fa,fb,ev=meshops.face_adjacency(F,len(V))
Ln=np.linalg.norm(V[ev[:,0]]-V[ev[:,1]],axis=1); ang=np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i",nrm[fa],nrm[fb]),-1,1)))
cvx=np.einsum("ij,ij->i",c[fb]-c[fa],nrm[fa])<0; W=3*Ln*np.where(cvx,np.exp(-(ang/60)**2),np.exp(-(ang/18)**2))+1e-4
CL={0:["orange","blue"],1:["brown"],2:["red","beige"],3:["denim","pink"]}; own=np.full(len(F),-1)
for p,k in CL.items(): own[np.isin(l,[g(n) for n in k])]=p
d=(own[fa]>=0)&(own[fb]>=0)&(own[fa]!=own[fb]); W[d]*=.02
def big(m,t):
    s=m[fa]&m[fb]; n,cc=connected_components(coo_matrix((np.ones(s.sum()),(fa[s],fb[s])),shape=(len(F),)*2),directed=False); a=np.bincount(cc,A*m,n); return m&(a[cc]>t)
S=np.full(len(F),-1)
for p,k in CL.items():
    for n in k: S[big(l==g(n),15)]=p
ball=lambda q,r:((c-np.array(q))**2).sum(1)<r*r
S[ball((-37.5,-12,92),11)&(y<-8)]=0; S[ball((-14.9,-14,122.6),16)&(y<-6)]=1; S[ball((15.3,-14,112),13)&(y<-8)]=2; S[ball((31.5,-18,72),8)&(y<-14)]=3
S[(h<20)&(x<-30.5)]=0; S[(h<30)&(x>-24)&(x<-2)]=1; S[(h<42)&(h>25)&(x>3)&(x<17)]=2
S[(l==g("white"))&(h>28)&(h<46)&(x<-29)]=0; S[(l==g("white"))&(h>28)&(h<52)&(x>-22)&(x<2)]=1; S[(l==g("white"))&(h>44)&(h<64)&(x>30)]=3; S[(l==g("black"))&(h>138)&(x<-5)]=1; S[(l==g("black"))&(h>112)&(x>18)]=2
sk=l==g("skin"); bk=l==g("black"); br=l==g("brown")
W[br[fa]!=br[fb]]*=.03                                                     # the sleeve hems and the polo's outline
ah=(sk[fa]&bk[fb])|(bk[fa]&sk[fb]); q=c[fa]; W[ah&(q[:,0]>24)&(q[:,2]>78)&(q[:,2]<99)]*=.05   # mom's armhole, hair over dad's hand
S[sk&(x<-34)&(y>2)&(h>66)&(h<100)]=0; S[sk&(x<-42)&(h>66)&(h<86)]=0         # dad's right forearm + hand -> boy's piece
S[sk&(x>5.5)&(x<16)&(y>3.5)&(h>48)&(h<92)]=2                                # dad's left forearm, mom's hanging arm -> mom's piece
S[sk&(x>30)&(h>45)&(h<95)]=3; S[bk&(x>34)&(y>-5)&(h>57)&(h<76)]=3           # mom's left arm with dad's hand, girl's back hair -> girl's piece
for p in range(4): print("anchor",p,A[S==p].sum().round(0))
for a in sys.argv[3:]:                                    # extra anchors: person,x,y,z,r
    p,*q=map(float,a.split(",")); S[ball(q[:3],q[3])]=int(p)
def cut(m,ones):
    """1 = side of `ones`"""
    ix=-np.ones(len(F),int); ii=np.where(m)[0]; ix[ii]=np.arange(len(ii)); e=m[fa]&m[fb]; G=maxflow.Graph[float](len(ii),e.sum()); G.add_nodes(len(ii)); G.add_edges(ix[fa[e]],ix[fb[e]],W[e],W[e])
    s=S[ii]; one=np.isin(s,ones); G.add_grid_tedges(np.arange(len(ii)),np.where((s>=0)&~one,1e4,0.),np.where(one,1e4,0.)); fl=G.maxflow(); r=np.zeros(len(F),bool); r[ii]=G.get_grid_segments(np.arange(len(ii))); return r,fl
P=np.full(len(F),-1); al=np.ones(len(F),bool)
b,f0=cut(al,[0]); P[b]=0; r=P<0; gi,f1=cut(r,[3]); P[gi]=3; r=P<0; m,f2=cut(r,[2]); P[m]=2; P[P<0]=1; print("cut cost boy %.1f girl %.1f mom %.1f"%(f0,f1,f2))
for _ in range(4):
    s=P[fa]==P[fb]; n,cc=connected_components(coo_matrix((np.ones(s.sum()),(fa[s],fb[s])),shape=(len(F),)*2),directed=False); a=np.bincount(cc,A,n); main=np.zeros(n,bool)
    for p in range(4): q=np.unique(cc[P==p]); main[q[a[q].argmax()]]=True
    il=~main[cc]
    if not il.any(): break
    print("islands",len(np.unique(cc[il])),A[il].sum().round(1)); B=np.zeros((n,4)); e=P[fa]!=P[fb]; np.add.at(B,(cc[fa[e]],P[fb[e]]),Ln[e]); np.add.at(B,(cc[fb[e]],P[fa[e]]),Ln[e]); P[il]=B.argmax(1)[cc][il]
for p,n in enumerate(("boy","dad","mom","girl")): print(n,A[P==p].sum().round(0),{N[i]:round(A[(P==p)&(l==i)].sum(),1) for i in range(11) if A[(P==p)&(l==i)].sum()>0})
for i in range(4):
    for j in range(i+1,4):
        e=((P[fa]==i)&(P[fb]==j))|((P[fa]==j)&(P[fb]==i))
        if e.any(): print("seam",i,j,Ln[e].sum().round(1),"mm, z",c[fa[e],2].min().round(1),c[fa[e],2].max().round(1))
np.save(sys.argv[2],P.astype(np.int8))
