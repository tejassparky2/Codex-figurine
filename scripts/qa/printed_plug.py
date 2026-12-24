"""printed_plug.py : does a plug slide into its slot AS PRINTED?  Both G-codes are turned back into plastic (every outer wall line, .42 mm wide, one layer high), put together, and the plug is moved out step by step.
Order 55 (owner 2026-12-24 "Make sure they slide and glue perfectly"): the three hand pieces of the A1 plate against the man of the U1.
printed_plug.py PIECES.gcode MAN.gcode"""
import sys, re, numpy as np; sys.path[:0]=['projects/coder_six_arms_order55/ready/v5','scripts']; from h3_tabs import *
def lines(f,zr,types,box=None):
    """outer wall segments: x0 y0 x1 y1 ztop height"""
    out=[];typ='';z=0;lh=.2;x=y=0.
    for s in open(f,encoding='utf-8',errors='replace'):
        if s[0]==';':
            if s.startswith((';TYPE:','; FEATURE:')): typ=s.split(':')[1].strip().lower()
            elif s.startswith((';Z:','; Z_HEIGHT:')): z=float(s.split(':')[1])
            elif s.startswith((';HEIGHT:','; LAYER_HEIGHT:')): lh=float(s.split(':')[1])
            continue
        if s[:3] in('G0 ','G1 ','G2 ','G3 '):
            a=re.search(r'X(-?[\d.]+)',s); b=re.search(r'Y(-?[\d.]+)',s); e=re.search(r'E(-?[\d.]+)',s); nx=float(a[1]) if a else x; ny=float(b[1]) if b else y
            if e and float(e[1])>0 and (a or b) and zr[0]<z<zr[1] and any(t in typ for t in types):
                if s[1] in '23' and re.search(r'[IJ]',s):          # arcs as short chords
                    i=re.search(r'I(-?[\d.]+)',s); j=re.search(r'J(-?[\d.]+)',s); cx=x+(float(i[1]) if i else 0); cy=y+(float(j[1]) if j else 0); r=np.hypot(x-cx,y-cy); t0=np.arctan2(y-cy,x-cx); t1=np.arctan2(ny-cy,nx-cx); t1=t1-2*np.pi*(t1>=t0) if s[1]=='2' else t1+2*np.pi*(t1<=t0); T=np.linspace(t0,t1,max(2,int(abs(t1-t0)*r/.3)+2)); q=np.c_[cx+r*np.cos(T),cy+r*np.sin(T)]; out+= [(q[m,0],q[m,1],q[m+1,0],q[m+1,1],z,lh) for m in range(len(q)-1)]
                else: out.append((x,y,nx,ny,z,lh))
            x,y=nx,ny
    return np.array(out)
def plastic(seg,w=.42):
    """lines -> solid, layer by layer (union of rounded strips)"""
    r=w/2; an=np.linspace(0,2*np.pi,9)[:-1]; c=np.c_[np.cos(an),np.sin(an)]*r/np.cos(np.pi/8); S=[]
    for z in np.unique(seg[:,4]):
        q=seg[seg[:,4]==z]; cs=CS.batch_boolean([CS.hull_points(np.vstack([c+q_[:2],c+q_[2:4]])) for q_ in q],M.OpType.Add); S.append(M.Manifold.extrude(cs,q[0,5]-1e-3).translate((0,0,z-q[0,5])))
    return M.Manifold.batch_boolean(S,M.OpType.Add)
A=lines(sys.argv[1],(0,6),('outer wall','overhang')); pl=np.vstack([np.load(J+f'v5/p/g_{c}.npz')['v'] for c in ('black','white','red','blue','green','yellow')]); B_=A[(A[:,1]<150)]; pts=np.vstack([B_[:,:2],B_[:,2:4]]); offA=(pts.min(0)+pts.max(0))/2-(pl[:,:2].min(0)+pl[:,:2].max(0))/2; print('pieces on the plate moved by',offA.round(2),'outline',np.ptp(pts,0).round(2),'mesh',np.ptp(pl[:,:2],axis=0).round(2))
U=lines(sys.argv[2],(50,112),('outer wall','overhang')); m=np.load(J+'v5/m5.npz')['v']; allp=lines(sys.argv[2],(20,140),('outer wall',)); q=np.vstack([allp[:,:2],allp[:,2:4]]); k_=m[(m[:,2]>20)&(m[:,2]<140)]; offU=(q.min(0)+q.max(0))/2-(k_[:,:2].min(0)+k_[:,:2].max(0))/2; print('man moved by',offU.round(2),'outline',np.ptp(q,0).round(2),'mesh',np.ptp(k_[:,:2],axis=0).round(2))
for k,(x,w,top,rp) in TABS.items():
    R,t=B.pose(k); t=t-[0,0,2.]; lo=edge(k); sh={'console':-32,'tablet':2,'bag':32}[k]; a=A.copy(); a[:,[0,2]]-=offA[0]+sh; a[:,[1,3]]-=offA[1]; mid=(a[:,:2]+a[:,2:4])/2; a=a[(np.abs(mid[:,0]-x)<6)&(mid[:,1]<lo+1.5)&(mid[:,1]>lo-5)]; plug=plastic(a)
    # inside of the plug: full block so that nothing can hide in it
    u=U.copy(); u[:,[0,2]]-=offU[0]; u[:,[1,3]]-=offU[1]; c=np.array([x,lo-2.,top/2])@R.T+t; mu=np.c_[(u[:,:2]+u[:,2:4])/2,u[:,4]]; u=u[(np.abs(mu-c)<7.5).all(1)]; hand=plastic(u).translate(tuple(-t)).transform(np.c_[R.T,np.zeros(3)])
    lay=lambda d: plug.translate((0,d,0)); hit=[round((hand^lay(d)).volume(),3) for d in (0,.1,.3,.6,1,1.5,2,2.5,3,3.4)]; bx=plug.trim_by_plane((0,-1,0),-(lo-.5)).bounding_box(); near=hand^M.Manifold.cube((14,3.6,12)).translate((x-7,lo-GAP-DEEP-.2,-3)); tp=plug.trim_by_plane((0,-1,0),-(lo-GAP-.05)); print(f'{k}: plug as printed {bx[3]-bx[0]:.2f} wide (drawn {w}), {bx[5]-bx[2]:.2f} thick (drawn {top}); plastic in the way while it slides in, mm3:',hit); print('     smallest gap to the palm slot when it sits:',round(near.min_gap(tp,3.),2),'mm')
