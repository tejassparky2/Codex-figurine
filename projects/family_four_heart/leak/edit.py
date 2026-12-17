s=open("leak/tr.py").read()
s=s.replace("lock=False,box=None):","lock=False,box=None,grow=0.,clip=None):")
s=s.replace("sm*ppm)\n        def fld","sm*ppm)+grow\n        if clip is not None:\n            m=np.zeros(ids.shape,'u1'); Q=np.array(clip,float); cv2.fillPoly(m,[np.c_[(Q[:,0]+hw)*ppm,(hw-Q[:,1])*ppm].round().astype(np.int32)],1); m=m>0; sd=np.minimum(sd,(ndi.distance_transform_edt(m)-ndi.distance_transform_edt(~m))/ppm)\n        def fld",1)
s+='''
def brow(M,view,P,g=.45,dep=1.,clip=None):
    M.poly(view,P,[1],0,dep,curve=True,grow=g,clip=clip); M.poly(view,P,[0],1,dep,curve=True)
'''
open("leak/tr.py","w").write(s)
