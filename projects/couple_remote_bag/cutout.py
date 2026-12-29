"""Front picture for Tripo: base away, background away (alpha), figure pixels untouched.
python cutout.py art/front_x4.png art/front_cut.png [base_top=832]   (base_top in px of the 683 px wide picture)"""
import sys, numpy as np, cv2
src,out=sys.argv[1:3]; top=float(sys.argv[3]) if len(sys.argv)>3 else 832
im=cv2.imread(src); h,w=im.shape[:2]; k=w/683; g=im.min(2).astype(int); c=im.max(2).astype(int)-g
def parts(m,a):
    n,L,S,_=cv2.connectedComponentsWithStats(m.astype('u1')); return np.isin(L,[i for i in range(1,n) if S[i,4]>a*k*k])
bg=parts(cv2.morphologyEx(((g>247)&(c<8)).astype('u1'),cv2.MORPH_OPEN,np.ones((3,3),'u1')),144)
# JPEG halo: neutral near-white joined to the background within 3 px (the shirt and shoes are warmer / darker)
for _ in range(int(5*k)):
    bg|=(cv2.dilate(bg.astype('u1'),np.ones((3,3),'u1'))>0)&(g>234)&(c<9)
fig=~bg
y=np.arange(h)[:,None]/k; low=y>top
fig&=~(low&(((g+c)<135)|(y>874)))            # black base and the letters
x=np.arange(w)[None]/k; fig&=~((x>519)&(y>492)&(y<600)&(g>150)&(c<70))   # white halo under his elbow
fig=parts(fig,300)
fig=~parts(~fig,6)                       # pin holes
a=cv2.GaussianBlur(cv2.erode(fig.astype('f4'),np.ones((3,3),'u1')),(0,0),1.2)
cv2.imwrite(out,np.dstack([im,(a*255).astype('u1')]))
for n,col in (('_grey',214),('_look',None)):
    b=np.full(im.shape,col if col else 0,'f4')
    if col is None: b[:]=(255,0,255)
    v=(im*a[...,None]+b*(1-a[...,None])).astype('u1')
    cv2.imwrite(out.replace('.png',n+'.png'),cv2.resize(v,(1024,round(h*1024/w)),interpolation=3))
n,L,S,_=cv2.connectedComponentsWithStats(fig.astype('u1')); print([(S[i]/[k,k,k,k,k*k]).round().astype(int).tolist() for i in range(1,n)])
