"""patch_hands.py BASE DONOR OUT x0,y0,x1,y1 ... : takes only the given boxes from DONOR (another edit of the same picture) into BASE, aligned per box, soft edge; everything else stays pixel-identical"""
import sys,numpy as np; from PIL import Image,ImageFilter,ImageDraw
b=Image.open(sys.argv[1]).convert('RGB'); d=Image.open(sys.argv[2]).convert('RGB').resize(b.size,Image.LANCZOS); B,D=[np.asarray(i).astype(float) for i in (b,d)]; out=B.copy()
for q in sys.argv[4:]:
    x0,y0,x1,y1=map(int,q.split(',')); m=34; best=None
    ring=np.ones((y1-y0+2*m,x1-x0+2*m),bool); ring[m:-m,m:-m]=False; R=B[y0-m:y1+m,x0-m:x1+m]
    for dx in range(-14,15):
        for dy in range(-14,15):
            c=D[y0-m+dy:y1+m+dy,x0-m+dx:x1+m+dx]
            if c.shape!=R.shape: continue
            e=np.abs(c-R)[ring].mean()
            if best is None or e<best[0]: best=(e,dx,dy)
    e,dx,dy=best; M=Image.new('L',b.size,0); ImageDraw.Draw(M).rectangle((x0,y0,x1,y1),fill=255); M=np.asarray(M.filter(ImageFilter.GaussianBlur(5))).astype(float)[...,None]/255; S=np.roll(np.roll(D,-dx,1),-dy,0); out=out*(1-M)+S*M; print(q,'shift',dx,dy,'edge difference %.1f'%e)
Image.fromarray(out.round().astype(np.uint8)).save(sys.argv[3])
