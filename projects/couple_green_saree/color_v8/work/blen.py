import numpy as np, sys
sys.path.insert(0,'.')
import v8
def blen(path, who, region):
    z=np.load(path); V=z['v'].astype(np.float64); F=z['f']; L=z['l']; per=z['person']; prot=z['protect'].astype(bool)
    GL=z['s4frame'].astype(bool) if 's4frame' in z.files else np.zeros(len(F),bool)
    pid=0 if who=='groom' else 1
    o,R,U,N,_=v8.frame(who)
    E=np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1); fid=np.tile(np.arange(len(F)),3)
    key=E[:,0].astype(np.int64)*len(V)+E[:,1]; o_=np.argsort(key); k=key[o_]; same=np.flatnonzero(k[1:]==k[:-1])
    a=fid[o_][same]; b=fid[o_][same+1]; e=E[o_][same]
    hb=(L==1)&~prot&~GL&(per==pid); sk=(L==0)&(per==pid)
    m=(hb[a]&sk[b])|(hb[b]&sk[a]); e=e[m]
    mid=(V[e[:,0]]+V[e[:,1]])/2; q=mid-o; u,v,n=q@R,q@U,q@N
    if region=='temples': r=(np.abs(u)>6)&(v>-4.5)&(v<6)&(n>-13)
    elif region=='nape': r=(n<-15.5)&(v<-3)
    else: r=np.ones(len(u),bool)
    ln=np.linalg.norm(V[e[:,0]]-V[e[:,1]],axis=1)
    out={}
    for s,nm in ((-1,'L'),(1,'R')):
        rr=r&(np.sign(u)==s) if region=='temples' else r
        out[nm]=round(float(ln[rr].sum()),2)
        if region!='temples': break
    return out
for p in sys.argv[3:]: print(p, blen(p, sys.argv[1], sys.argv[2]))
