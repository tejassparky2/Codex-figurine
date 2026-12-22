"""r5_final.py IN OUT : last step. Specks on the dog's head (black / other pieces under 0.3 mm2, protected or not) take the colour round them; protect rebuilt by the caller;
keys and dtypes as k14 (v, f, l, protect, frgb, parent)."""
from c5 import *
import scipy.sparse as sp, scipy.sparse.csgraph as cg
D=load(sys.argv[1]); K=np.load(J+"/color_r1/work/k14.npz"); V,F,L=D["v"],D["f"],D["l"].copy(); n=len(F); cen=V[F].mean(1); A=area(V,F)
a,b=adj(F); k=L[a]==L[b]; nc,cp=cg.connected_components(sp.coo_matrix((np.ones(k.sum()),(a[k],b[k])),shape=(n,n)),directed=False); ar=np.bincount(cp,A,nc)
dog=(cen[:,0]>18)&(cen[:,0]<68)&(cen[:,1]>-72)&(cen[:,1]<-12)&(cen[:,2]>90)&(cen[:,2]<128); small=dog&(ar[cp]<.3)
eyes=np.array([[-36.70,-38.27,120.86],[-25.35,-34.77,124.83]]); ne=np.minimum(*[np.linalg.norm(cen-e,axis=1) for e in eyes])<5
s2=(L==1)&ne&(ar[cp]<.6); print("black specks beside her eyes: %.3f mm2"%A[s2].sum()); small|=s2                       # thin stray hook under her left eye
s3=(L==7)&(cen[:,0]<25)&(ar[cp]<5); print("pink on the biscuit at her fingers: %.2f mm2"%A[s3].sum()); small|=s3
nb=np.r_[a,b]; ot=np.r_[b,a]; kk=small[nb]&(L[nb]!=L[ot]); votes=sp.coo_matrix((A[ot[kk]],(cp[nb[kk]],L[ot[kk]])),shape=(nc,16)).toarray(); new=votes.argmax(1)
print("dog specks: %d pieces, %.3f mm2"%(len(np.unique(cp[small])),A[small].sum())); L[small]=new[cp[small]]; D["l"]=L; D["protect"]=D["protect"]&~small
out={}
for key in K.files: out[key]=D[key].astype(K[key].dtype)
print({k:(v.shape,str(v.dtype)) for k,v in out.items()}); save(sys.argv[2],out); print("open/nonmanifold",edges(out["f"].astype(np.int64)))
