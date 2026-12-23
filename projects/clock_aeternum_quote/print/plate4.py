"""plate4.py : the three parts of fold4.py laid as near to the middle of the plate as they go (gap 13 mm = room for two brims), away from the cooler rim of the plate -> one/fold4_plate.npz"""
import numpy as np, manifold3d as m3, os; from scipy.signal import fftconvolve; from scipy import ndimage as ndi
H=os.path.dirname(os.path.abspath(__file__)); M,CS=m3.Manifold,m3.CrossSection; z=np.load(H+'/one/fold4.npz'); m=M(m3.Mesh(z['v'].astype(np.float32),z['f'].astype(np.uint32))); C=sorted([c for c in m.decompose() if c.volume()>10],key=lambda c:-c.volume()); print('parts',[round(c.volume()) for c in C]); GAP=13.; PX=1.
cen=lambda c:(lambda b:c.translate((-(b[0]+b[3])/2,-(b[1]+b[4])/2,0)))(c.bounding_box()); C=[cen(c) for c in C]; S=[c.slice(.1)+c.slice(4.) for c in C]
def ras(cs,N=361):
    import cv2; g=np.zeros((N,N),np.uint8); cv2.fillPoly(g,[np.round(p/PX+N//2).astype(np.int32) for p in cs.to_polygons()],1); return g.astype(np.float32)
pts=lambda cs: np.vstack([p for p in cs.to_polygons()])
def best(fixed,moving,angs):
    """moving (at one of angs) beside/inside fixed, smallest square after turning everything by phi"""
    F=ndi.distance_transform_edt(1-ras(fixed))*PX<GAP; o=(9e9,)
    for a in angs:
        q=moving.rotate(float(a)); G=ras(q); hit=fftconvolve(F.astype(np.float32),G[::-1,::-1],mode='same')>.5; yy,xx=np.nonzero(~hit); k=(np.abs(yy-180)<130)&(np.abs(xx-180)<130); yy,xx=yy[k][::3],xx[k][::3]; pf,pq=pts(fixed),pts(q); pf,pq=pf[::max(1,len(pf)//60)],pq[::max(1,len(pq)//60)]
        d=np.stack([xx-180.,yy-180.],1)
        for phi in np.radians(np.arange(0,90,7.5)):
            R=np.array([[np.cos(phi),-np.sin(phi)],[np.sin(phi),np.cos(phi)]]); f=pf@R.T; g=pq@R.T; t=d@R.T; lo=np.minimum(f.min(0),g.min(0)+t); hi=np.maximum(f.max(0),g.max(0)+t); s=(hi-lo).max(1); i=s.argmin()
            if s[i]<o[0]: o=(s[i],a,np.degrees(phi),d[i])
    return o
s,a,phi,d=best(S[0],S[1],np.arange(0,360,15)); print('two frames fit in a square of',round(float(s),1),'mm (was 236), second frame turned',a,'all turned',round(phi,1)); T=[C[0].rotate((0,0,float(phi))),C[1].rotate((0,0,float(a))).translate((float(d[0]),float(d[1]),0)).rotate((0,0,float(phi)))]
both=(T[0].slice(.1)+T[0].slice(4.)+T[1].slice(.1)+T[1].slice(4.)); b=both.bounds(); c=((b[0]+b[2])/2,(b[1]+b[3])/2); T=[t.translate((-c[0],-c[1],0)) for t in T]; both=both.translate((-c[0],-c[1]))
s,a,phi,d=best(both,S[2],np.arange(0,180,7.5)); print('with the pin',round(float(s),1)); T=[t.rotate((0,0,float(phi))) for t in T]+[C[2].rotate((0,0,float(a))).translate((float(d[0]),float(d[1]),0)).rotate((0,0,float(phi)))]
al=M.batch_boolean(T,m3.OpType.Add); b=al.bounding_box(); al=al.translate((-(b[0]+b[3])/2,-(b[1]+b[4])/2,0)); b=al.bounding_box(); print('plate',np.round(b,1),'pieces',len([c for c in al.decompose() if c.volume()>10]),'on the plate mm2',round(al.slice(.05).area())); g=al.to_mesh(); np.savez(H+'/one/fold4_plate.npz',v=np.asarray(g.vert_properties)[:,:3],f=np.asarray(g.tri_verts).astype(np.int32),l=np.zeros(al.num_tri(),np.int8)); print('old file on the plate mm2',round((lambda q:M(m3.Mesh(q['v'].astype(np.float32),q['f'].astype(np.uint32))).slice(.05).area())(np.load(H+'/one/fold2.npz'))))
