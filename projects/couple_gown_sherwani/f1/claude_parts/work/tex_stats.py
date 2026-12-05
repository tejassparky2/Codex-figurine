import numpy as np, r6, cv2
d = r6.load('../fast_b0/parts130/bride.npz'); V,F,L = d['v'],d['f'],d['l']
rgb = np.load('work/bride_rgb.npy'); cen = V[F].mean(1); N,A = r6.normals(V,F)
lab = cv2.cvtColor(rgb[None].astype(np.uint8), cv2.COLOR_RGB2LAB)[0].astype(float); lab[:,0]*=100/255; lab[:,1:]-=128
def st(name, m):
    w=A[m]; print(f'{name:14s} n {m.sum():6d} L {np.average(lab[m,0],weights=w):5.1f} a {np.average(lab[m,1],weights=w):5.1f} b {np.average(lab[m,2],weights=w):5.1f}  a p10/p90 {np.percentile(lab[m,1],10):.1f}/{np.percentile(lab[m,1],90):.1f} b p10/p90 {np.percentile(lab[m,2],10):.1f}/{np.percentile(lab[m,2],90):.1f}  hue(b/a) med {np.median(np.degrees(np.arctan2(lab[m,2],lab[m,1]))):.1f}')
st('face skin', r6.ball(V,F,(-6,-14,95),4,cen) & (L==0))
st('forearm', r6.ball(V,F,(-13.8,-17.2,56.4),1.5,cen))
st('upper arm', r6.ball(V,F,(-17,-14,68),1.5,cen))
st('hand', r6.ball(V,F,(-10.5,-19,47),1.5,cen))
st('skirt', r6.ball(V,F,(-10,-25,30),4,cen))
st('bodice', r6.ball(V,F,(-6,-13,63),2,cen))
st('cape', r6.ball(V,F,(-22,-10,60),3,cen))
st('chest skin', r6.ball(V,F,(-8,-8,72),1.5,cen))
