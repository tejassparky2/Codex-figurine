"""build_print.py = pieces/build.py for the printers (2026-12-23): layers of 0.2; console 4.0 thick, bag 5.8; colours that would shine through (yellow on red, red and blue on black) lie on 0.4 mm white; the green and yellow bars of the screen
are raised 0.4 mm over a white bar, printed after ONE pause (red -> green, blue -> yellow).  build.py : console, tile, tablet, bag as flat pieces that print face up; every colour is its own closed body (logo inlay IN mm deep, flush).  Local frame: x right, y up, z = to the front, 0 = back of the piece.
-> pieces/<name>.npz (v, f, l by colour) + bodies.json"""
import sys, json, cv2, numpy as np, manifold3d as M; sys.path[:0]=['scripts','projects/coder_six_arms_order55/pieces']; from text import text; from shapes import *; import npz_store
from PIL import Image
J='projects/coder_six_arms_order55/pieces/'; JO='projects/coder_six_arms_order55/ready/p/'; UNDER=.4; T=np.load(J+'trace.npz'); FR=json.load(open(J+'frames.json')); PPM=30; IN=.8; LAY=.16
COL=['skin','black','white','shirt','jeans','grey','red','green','blue','yellow','pink']; CS=M.CrossSection
def poly(mask,k,s=.10,minarea=.12):
    """mask (rows down, 30 px/mm) -> cross section in mm, origin = middle of the block, smooth outline"""
    m=cv2.resize(mask.astype(np.float32),None,fx=2,fy=2,interpolation=cv2.INTER_LINEAR); m=cv2.GaussianBlur(cv2.copyMakeBorder(m,20,20,20,20,cv2.BORDER_CONSTANT,value=0),(0,0),s*PPM*2); b=(m>.5).astype(np.uint8); cs,_=cv2.findContours(b,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE); W,H=FR[k]['w'],FR[k]['h']; out=[]
    for c in cs:
        c=c[:,0].astype(float)
        if abs(cv2.contourArea(c.astype(np.float32)))/(4*PPM*PPM)<minarea: continue
        n=len(c); w=9; q=np.stack([np.convolve(np.r_[c[-w:,i],c[:,i],c[:w,i]],np.hanning(2*w+1)/np.hanning(2*w+1).sum(),'same')[w:-w] for i in(0,1)],1); q=(q-20+.5)/(2*PPM); q=np.stack([q[:,0]-W/2,H/2-q[:,1]],1); e=cv2.approxPolyDP((q*1000).astype(np.int32)[:,None],12,True)[:,0]/1000.
        if len(e)>2: out.append(e)
    return CS(out,M.FillRule.EvenOdd)
P={}
def mm(k,x,y): return x-FR[k]['w']/2,FR[k]['h']/2-y
def near(img,cols):
    a=cv2.cvtColor(cv2.bilateralFilter(img,7,30,5).astype(np.float32)/255,cv2.COLOR_RGB2LAB); n=list(cols); d=np.stack([((a-cv2.cvtColor(np.float32([[cols[i]]])/255,cv2.COLOR_RGB2LAB)[0,0])**2).sum(2) for i in n]); return {i:d.argmin(0)==j for j,i in enumerate(n)}
def finish(k,base,basecol,inlay,t,full=(),raised=(),groove=None,under=()):
    """inlay: [(colour, cross section)] flush in the front; full: [(colour, cross section)] through the whole thickness; raised: [(colour, cs, mm)] on top"""
    np.savez(JO+k+'_out.npz',*[np.array(q) for q in base.to_polygons()]); s=slab(base,t); B={}; add=lambda c,m: B.__setitem__(c,B[c]+m if c in B else m); rest=s
    for c,cs in full: q=s^M.Manifold.extrude(cs,t+2).translate((0,0,-1)); rest=rest-q; add(c,q)
    for c,cs in inlay:
        cut=M.Manifold.extrude(cs,IN+1).translate((0,0,t-IN)); q=s^cut; add(c,q); rest=rest-cut
        for o in B:
            if o!=c: B[o]=B[o]-cut
    for c in list(B):
        if c in under: w=B[c].trim_by_plane((0,0,-1),-(t-IN+UNDER)); B[c]=B[c].trim_by_plane((0,0,1),t-IN+UNDER); add('white',w)
    if groove is not None: rest=rest-M.Manifold.extrude(groove,2).translate((0,0,t-.4))
    add(basecol,rest)
    for c,cs,h,*up in raised: r=M.Manifold.extrude(cs,h).translate((0,0,t+(up[0] if up else 0))); add(c,r)          # up: starts that much above the face (0.2 of white first: that layer has only black and white, so red and blue are out of the hotend at the pause)
    V,F,L=[],[],[]; n=0
    for c,m in B.items():
        g=m.to_mesh(); v=np.asarray(g.vert_properties)[:,:3]; f=np.asarray(g.tri_verts); V.append(v); F.append(f+n); L.append(np.full(len(f),COL.index(c))); n+=len(v)
        a=m.volume(); w=m.genus(); print(f'  {k:8s}{c:7s} {a:8.1f} mm3 pieces {len(m.decompose())}')
    np.savez(JO+k+'.npz',v=np.vstack(V).astype(np.float32),f=np.vstack(F).astype(np.int32),l=np.concatenate(L).astype(np.int16)); P[k]={'t':t,'colours':list(B)}
# console
k='console'; W,H=FR[k]['w'],FR[k]['h']; c=near(T[k],{'black':(20,20,20),'white':(250,250,250),'red':(250,70,70),'blue':(0,190,250),'skin':(255,170,115)}); s=W/700
wm=c['white'].copy(); wm[:, :int(9*PPM)]=0; wm[:,int(19*PPM):]=0; wm[int(10.6*PPM):]=0; logo=poly(wm,k,.06)
body=rr(-W/2,-H/2,W/2,H/2,3.3); bl=CS.square((6.25,H+2)).translate((-W/2,-H/2-1)); rd=CS.square((6.2,H+2)).translate((W/2-6.2,-H/2-1)); bt=[]
for x,y,r in ((88,101,40),(88,183,17),(55,214,17),(122,214,17),(88,249,17),(614,105,40),(614,191,17),(581,228,17),(648,226,17),(614,263,17)): bt.append(circ(*mm(k,x*s,y*s),r*s))
bt=CS.batch_boolean(bt,M.OpType.Add); finish(k,body,'black',[('white',logo),('black',bt)],4.0,full=[('blue',bl),('red',rd)])
# tile
k='tile'; W,H=FR[k]['w'],FR[k]['h']; c=near(T[k],{'green':(8,125,60),'white':(250,250,250),'skin':(255,170,115)}); wm=c['white'].copy(); wm[:int(1.6*PPM)]=0; wm[int(15.1*PPM):]=0; wm[:,:int(3*PPM)]=0; wm[:,int(17.2*PPM):]=0; finish(k,rr(-W/2,-H/2,W/2,H/2,3.6),'green',[('white',poly(wm,k,.06))],4.8)
# tablet
k='tablet'; W,H=FR[k]['w'],FR[k]['h']; s=W/700; c=near(T[k],{'black':(25,25,25),'lb':(55,190,245),'blue':(5,145,250),'x':(250,75,75),'g':(45,225,80),'w':(250,250,250),'y':(255,235,5),'skin':(255,170,115)})
q=(c['lb']|c['blue']); q[:int(1.7*PPM)]=0; q[int(6.65*PPM):]=0; q[:,:int(2.5*PPM)]=0; q[:,int(12.6*PPM):]=0; ln=lambda a,b,y0,y1: cap(mm(k,a*s,0)[0],mm(k,b*s,0)[0],mm(k,0,(y0+y1)/2*s)[1],(y1-y0)*s)
out=rr(-W/2,-H/2,W/2,H/2,2.7); rim=out.offset(-.35,M.JoinType.Round,2,48)-out.offset(-1.5,M.JoinType.Round,2,48)
finish(k,out,'black',[('blue',poly(q,k,.07)+ln(107,607,181,241)),('red',ln(115,458,257,310)),('white',ln(120,442,410,464)+ln(117,551,332,388)+ln(117,583,484,540))],4.0,groove=out.offset(-1.0,M.JoinType.Round,2,48)-out.offset(-1.5,M.JoinType.Round,2,48),raised=[('white',ln(117,551,332,388)+ln(117,583,484,540),.2),('green',ln(117,551,332,388),.4,.2),('yellow',ln(117,583,484,540),.4,.2)],under=('blue','red'))
# bag : outline = the block's own outline seen from the front
k='bag'; W,H=FR[k]['w'],FR[k]['h']; z=np.load('projects/coder_six_arms_order55/color_r1/work/c1.npz'); V=z['v'].astype(float)-np.array(FR[k]['centre']); F=z['f'][(z['l']==6)]; a,b,d=V@np.array(FR[k]['u']),V@np.array(FR[k]['v']),V@np.array(FR[k]['n']); m=(np.abs(a[F]).max(1)<W/2+1)&(np.abs(b[F]).max(1)<H/2+1)&(np.abs(d[F]).max(1)<8); g=np.zeros((int(H*PPM),int(W*PPM)),np.uint8)
pts=np.stack([(a[F[m]]+W/2)*PPM,(H/2-b[F[m]])*PPM],2).round().astype(np.int32); cv2.fillPoly(g,list(pts),1) if False else [cv2.fillConvexPoly(g,t,1) for t in pts]; g=cv2.morphologyEx(g,cv2.MORPH_CLOSE,np.ones((151,151),np.uint8)) if False else g; f=g.copy()
for y in range(g.shape[0]):                                    # the hand hid parts of the outline: every row filled from edge to edge
    x=np.flatnonzero(g[y]); 
    if len(x): f[y,x.min():x.max()+1]=1
f[int(.72*f.shape[0]):]|=cv2.flip(f[int(.72*f.shape[0]):],1)
out=poly(f.astype(bool),k,.25); c=near(T[k],{'red':(225,25,30),'dark':(170,10,15),'white':(250,250,250),'yellow':(255,235,5),'skin':(255,170,115)}); y=c['yellow'].astype(np.uint8); y[int(22.6*PPM):]=0; y[int(13.35*PPM):int(17.2*PPM)]=0; w=c['white'].copy(); w[int(12*PPM):]=0; w[:int(3*PPM)]=0; w[:,:int(4*PPM)]=0; w[:,int(19*PPM):]=0
el=lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*int(r*PPM)+1,)*2); y[w]=0; thin=y&~cv2.morphologyEx(y,cv2.MORPH_OPEN,el(.27)); y|=cv2.dilate(thin,el(.13)); y[cv2.dilate(w.astype(np.uint8),el(.12))>0]=0; s=H/700; Y=poly(y.astype(bool),k,.07); tx,wd=text('Classic','seguibl.ttf',3.0,.12); Y=Y+tx.translate(mm(k,11.6-wd/2,16.75))
gap=stroke([mm(k,*np.multiply(p,s)) for p in((180,604),(196,575),(232,548),(272,524))],.45)+stroke([mm(k,*np.multiply(p,s)) for p in((384,632),(402,600),(424,566),(436,530),(430,512))],.45)
seal=CS.square((W+4,.45)).translate((-W/2-2,H/2-1.3))+CS.square((W+4,.45)).translate((-W/2-2,-H/2+1.35)); finish(k,out,'red',[('white',poly(w,k,.06)),('yellow',Y-gap)],5.8,groove=seal,under=('yellow',))
json.dump(P,open(JO+'bodies.json','w'),indent=1)
