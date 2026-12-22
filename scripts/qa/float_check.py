"""float_check.py plate_1.gcode [--min 0.3] [--cell 0.4] : does any part of the SLICED figure start in mid-air?  (2026-12-22, answers Orca's "Potentially lost branch" warning)
Every layer is drawn on a grid; an island of the figure (>= --min mm2) with no figure in the layer below and no support in the 4 layers below, both within 0.6 mm, is printed on air.
An island with the figure right below it (drop <= --drop mm) only sags onto it and is listed as 'lands'; one with nothing close below FAILS (exit 1)."""
import sys,argparse,numpy as np; from pathlib import Path; from scipy import ndimage as nd
sys.path.insert(0,str(Path(__file__).resolve().parents[1])); import fast3mf
a=argparse.ArgumentParser(description=__doc__); a.add_argument('g'); a.add_argument('--min',type=float,default=.3); a.add_argument('--cell',type=float,default=.4); a.add_argument('--drop',type=float,default=1.2); a=a.parse_args()
g=fast3mf.gcode(a.g); sup=lambda k:'support' in k.lower(); oth=lambda k:any(w in k.lower() for w in ('tower','brim','skirt','custom'))
M=fast3mf.segments(g,lambda k:not sup(k) and not oth(k)); S=fast3mf.segments(g,sup); c=a.cell; Z=np.unique(M[2].round(3))
def cells(A0,A1,h):
    d=np.hypot(*(A1-A0).T); n=np.maximum(1,np.ceil(d/(c/2)).astype(int)); i=np.repeat(np.arange(len(n)),n+1); k=(np.arange(len(i))-np.repeat(np.cumsum(n+1)-n-1,n+1))/n[i]; p=A0[i]+k[:,None]*(A1-A0)[i]
    q=(p/c).round().astype(int).clip(0,int(280/c)-1); l=np.searchsorted(Z,h[i].round(3)); o=np.argsort(l,kind='stable'); return q[o],l[o]
qm,lm=cells(*M); qs,ls=cells(*S); G=int(280/c); st=nd.generate_binary_structure(2,2); r=int(round(.6/c))+0; ball=nd.iterate_structure(nd.generate_binary_structure(2,1),max(r,1))
def lay(q,l,k): b=np.zeros((G,G),bool); x=q[np.searchsorted(l,k):np.searchsorted(l,k+1)]; b[x[:,0],x[:,1]]=True; return b
bad=[]; prev=lay(qm,lm,0)
for k in range(1,len(Z)):
    m=lay(qm,lm,k); u=prev.copy()
    for j in range(max(0,k-4),k+1): u|=lay(qs,ls,j)
    near=nd.binary_dilation(u,ball); L,n=nd.label(m,st)
    if n:
        ok=np.bincount(L[near&m],minlength=n+1)>0; ar=np.bincount(L.ravel(),minlength=n+1)*c*c
        for t in range(1,n+1):
            if not ok[t] and ar[t]>=a.min: bad.append((float(Z[k]),round(float(ar[t]),2),tuple((np.argwhere(L==t).mean(0)*c).round(1).tolist()),next((round(float(Z[k]-Z[j]),2) for j in range(k-1,-1,-1) if (lay(qm,lm,j)&(L==t)).any()),99.)))
    prev=m
print(f'{len(Z)} layers, support points {len(qs)}')
for b in bad[:30]: print(('lands  ' if b[3]<=a.drop else 'FLOATS ')+'z %.2f mm  %.2f mm2  plate x,y %s  figure %.2f mm below'%b)
n=sum(b[3]>a.drop for b in bad); print('RESULT','FAIL' if n else 'PASS',f'({n} floating islands, {len(bad)-n} that land)'); sys.exit(bool(n))
