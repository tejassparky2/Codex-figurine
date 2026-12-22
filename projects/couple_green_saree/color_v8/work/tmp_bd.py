import numpy as np, sys
sys.path.insert(0,'.')
import v8
z=np.load(sys.argv[1]); V=z['v']; F=z['f']; L=z['l']; per=z['person']; GL=z['s4frame'].astype(bool); prot=z['protect'].astype(bool)
o,R,U,N,D=v8.frame('groom')
c=V[F].mean(1); q=c-o; u=q@R; v=q@U; n=q@N
g=(per==0)
E=np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1); fid=np.tile(np.arange(len(F)),3)
key=E[:,0].astype(np.int64)*len(V)+E[:,1]; o_=np.argsort(key); k=key[o_]; same=k[1:]==k[:-1]
a=fid[o_][:-1][same]; b=fid[o_][1:][same]
hb=(L==1)&~prot&~GL&g; sk=(L==0)&g
bd=np.zeros(len(F),bool); m=(hb[a]&sk[b]); bd[a[m]]=True; m=(hb[b]&sk[a]); bd[b[m]]=True
sel=bd&(np.abs(u)>5.5)&(v>-4)&(v<6)
print('boundary faces', sel.sum())
H=np.histogram2d(u[sel], v[sel], bins=[np.arange(-11,11.5,1), np.arange(-4,6.5,1)])[0]
print('u bins', np.arange(-11,11,1)); print(H.T.astype(int)[::-1])
for side in (-1,1):
    s=sel&(np.sign(u)==side); print('side',side,'n',np.percentile(n[s],[5,50,95]).round(2),'u',np.percentile(u[s],[5,50,95]).round(2),'v',np.percentile(v[s],[5,50,95]).round(2))
gs=GL&g; print('frame u', np.percentile(u[gs],[1,99]).round(2), 'v', np.percentile(v[gs],[1,99]).round(2), 'n', np.percentile(n[gs],[1,99]).round(2))
print('o',o.round(2),'R',R.round(3),'U',U.round(3),'N',N.round(3))
