"""neck_check.py PART.npz [more.npz ...] [--tilt-x DEG] [--vox .25] [--min-n 15] [--json OUT] : will any neck, stick, pole, arm or finger SNAP OFF along a print layer when a finger pushes on its far end?
A print breaks between two layers.  So at every height the model is cut flat: everything that hangs on the rest only through the islands of that one layer is a piece that can snap off there.
Force at its far end = 30 MPa (PLA across the layers) x bending strength of the islands / distance to the farthest point.  Also pieces that hang DOWN from above (finger tips, a bag strap).
Why (owner 2 Jan 2027 "Why our thin fragline part checkers didn't caught it in first?"): fragile_gate.py calls everything over 3.5 mm thick the strong body; the golf sticks had necks of 3.6 mm, so it never measured them, and it does not look at the print direction.  Exit 1 = FAIL."""
import argparse,json,sys,time; from pathlib import Path; import numpy as np; from scipy import ndimage as ndi
sys.path.insert(0,str(Path(__file__).resolve().parents[1])); import fragile_gate as FG
SIG=30.
def sweep(S,vx,org,up):
    """S[x,y,z] read from the far end to the plate; returns for every root piece its weakest layer"""
    nz=S.shape[2]; par=[]; info=[]; best={}; prev=None; prevn=0; out=[]
    def find(a):
        while par[a]!=a: par[a]=par[par[a]]; a=par[a]
        return a
    rng=range(nz-1,-1,-1) if up else range(nz)
    for k in rng:
        A=S[:,:,k]
        if not A.any(): prev=None; continue
        lab,n=ndi.label(A,np.ones((3,3))); base=len(par); xy=np.argwhere(lab); l=lab[xy[:,0],xy[:,1]]; o=np.argsort(l,kind='stable'); xy=xy[o]; cut=np.searchsorted(l[o],np.arange(1,n+2)); sec=[]
        for i in range(n): p=xy[cut[i]:cut[i+1]]*vx; par.append(base+i); lo,hi=p.min(0),p.max(0); info.append([lo[0],lo[1],hi[0],hi[1],k,k,len(p)]); sec.append(p)
        if prev is not None:
            m=(prev>0)&(lab>0); pr=np.unique(np.c_[prev[m],lab[m]],axis=0)
            for a,b in pr:
                ra,rb=find(prevn+a-1),find(base+b-1)
                if ra!=rb: par[ra]=rb; x,y=info[ra],info[rb]; info[rb]=[min(x[0],y[0]),min(x[1],y[1]),max(x[2],y[2]),max(x[3],y[3]),max(x[4],y[4]),min(x[5],y[5]),x[6]+y[6]]
        g={}
        for i in range(n): g.setdefault(find(base+i),[]).append(sec[i])
        for r,ps in g.items():
            b=info[r]; h=(b[4]-b[5])*vx
            if h<2. or b[6]*vx**3<4.: continue
            p=np.vstack(ps); a=len(p)*vx*vx
            if a>90: continue
            c=p.mean(0); q=p-c; C=(q.T@q)*vx*vx+np.eye(2)*a*vx*vx/12; w,U=np.linalg.eigh(C); e=abs(q@U).max(0)+vx/2; W=w/e      # bending strength (mm3) over the two main axes
            dx=max(abs(b[0]-c[0]),abs(b[2]-c[0])); dy=max(abs(b[1]-c[1]),abs(b[3]-c[1])); L=(dx*dx+dy*dy+h*h)**.5; out.append((SIG*W.min()/max(L,1.),a,L,org[0]+c[0],org[1]+c[1],org[2]+(k+.5)*vx,b[6]*vx**3,h,float(W.min())))
        prev,prevn=lab,base
    return out
def check(path,tilt=0.,vx=.25,log=print):
    v,f=FG.load_model(path)[:2]      # npz or the READY 3MF as it stands on the plate
    if tilt: v=FG.tilt_x(v,tilt)
    S,org=FG.voxelize(v,f,vx)[:2]; R=[]
    R+=[('standing',*r) for r in sweep(S,vx,org,True)]; d=[('hanging',*r) for r in sweep(S[:,:,2:],vx,org+[0,0,2*vx],False)]; z0=v[:,2].min()
    R+=[r for r in d if r[6]-r[8]>z0+1.]      # a piece that stands on the plate is no hanging piece
    R=[r for r in R if r[0]=='hanging' or r[6]>z0+1.5]      # the first layers on the plate: nothing under them that could break
    R.sort(key=lambda r:r[1]); K=[]
    for r in R:
        if all(np.hypot(np.hypot(r[4]-q[4],r[5]-q[5]),(r[6]-q[6])*.5)>5. for q in K): K.append(r)
        if len(K)>=12: break
    return K
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('part',nargs='+'); p.add_argument('--tilt-x',type=float,default=0.); p.add_argument('--vox',type=float,default=.25); p.add_argument('--min-n',type=float,default=15.); p.add_argument('--json'); a=p.parse_args(); bad=0; J={}
    for q in a.part:
        t=time.time(); K=check(q,a.tilt_x,a.vox); n=sum(r[1]<a.min_n for r in K); bad+=n; J[q]=[dict(kind=r[0],force_n=round(r[1],1),section_mm2=round(r[2],1),lever_mm=round(r[3],1),at=[round(x,1) for x in r[4:7]],piece_mm3=round(r[7],1)) for r in K]
        print(Path(q).parent.name+'/'+Path(q).name,'%.0f s'%(time.time()-t))
        for r in K[:10]: print('  %s %5.1f N  section %5.1f mm2, far end %4.1f mm away, piece %6.0f mm3, at x %.0f y %.0f z %.1f (%s)'%('FAIL' if r[1]<a.min_n else 'ok  ',r[1],r[2],r[3],r[7],*r[4:7],r[0]))
    if a.json: Path(a.json).write_text(json.dumps(J,indent=1),encoding='utf-8')
    print('NECKS','FAIL' if bad else 'PASS','%d under %.0f N'%(bad,a.min_n)); sys.exit(bool(bad))
