"""man_wobble.py : the car man (order 60) as a wobble head with a PRINTED folded spring (31 Dec 2026).
Taken over from the working models the owner found (MakerWorld: Highland Cow 3172971, 3600 prints, 4.9 of 165 ratings; dragon 3220426, llama 3606160, alien 3524603, all L&M Designs):
one block printed LYING DOWN, square ends, thin folds in the middle, pushed into a square hole in the neck and one in the head; a wide well round the folds.  Own shape and sizes for his 14 x 16 mm neck.
Changed: well in the HEAD (his neck is too thin), hole in the head turned back by the droop angle, head real shape cut from the finished man."""
import sys,math,json,numpy as np,manifold3d as mf
W='projects/man_on_white_suv/wobble/w/'; mf.set_circular_segments(64); M=mf.Manifold; CS=mf.CrossSection
ZN=90.7                         # neck top; the neck goes up behind the jaw to the hair line, so only a 1.8 mm line is seen (seen from the side: 40 deg up from the beard to the hair)
YC=6.6; XC=0.0                  # middle of the spring in the neck
HP=[(-40,82.6),(-5.2,82.6),(-5.2,85.6),(5,92.5),(40,92.5),(40,140),(-40,140)]      # head = inside this side view (y, z)
NP=[(-40,60),(40,60),(40,90.7),(5.6,90.7),(-3.4,84.6),(-3.4,82.4),(-40,82.4)]      # body + neck = inside this one, 1.8 mm away
BW,T,BL,CLR=7.0,5.0,7.0,.125    # block: width (front-back, the folds nod), thickness (left-right), length in each hole, air a side
GAP=float(__import__('os').environ.get('GAP','24')); HB=7.3
E,G=2900.,1050.                 # PLA+ along the lines (N/mm2), low side
def stroke(P,a):
    c=CS.circle(a/2); return CS.batch_boolean([CS.batch_hull([c.translate(P[i]),c.translate(P[i+1])]) for i in range(len(P)-1)],mf.OpType.Add)
def spring(a,n,b,pitch,notch):
    zig=(n-1)*pitch; y0=(GAP-zig)/2; P=[(0,0),(0,y0)]; s=1; r=pitch/2
    for i in range(n):
        y=y0+i*pitch
        if i<n-1:
            xe=s*(b/2-a/2-r); P.append((xe,y)); t=np.linspace(-math.pi/2,math.pi/2,14)[1:]; P+=[(xe+s*r*math.cos(q),y+r+r*math.sin(q)) for q in t]; s=-s
        else: P+=[(0,y)]
    P.append((0,GAP)); c=stroke(P,a); sh=y0-a/2-.75
    blk=CS.hull_points([(-BW/2+.8,-BL),(BW/2-.8,-BL),(BW/2,-BL+1.2),(BW/2,sh-.8),(BW/2-.8,sh),(-BW/2+.8,sh),(-BW/2,sh-.8),(-BW/2,-BL+1.2)]); c+=blk+blk.mirror((0,1)).translate((0,GAP))
    for k in range(notch): c-=CS.square((.9,.8),True).translate((-BW/2+1.7+k*1.7,-BL))
    m=M.extrude(c,T); L=n*(b-a-pitch)+(n-1)*pitch*math.pi/2; I=T*a**3/12; J=T*a**3/3*(1-.63*a/T)
    return m,dict(a=a,n=n,b=b,L=L,Kx=E*I/L,Ky=1/(L/(G*J)),zig=zig,Zm=T*a*a/6)
SPR={'1 strong':(.84,13,10.2,1.7,1),'2 soft':(.72,13,10.2,1.7,2)}
def modes(s,g,cm,Jm):
    """lowest swings a second of the head on the folded part (beam of even bend, head = rigid weight), gravity in"""
    out=[]
    for K,J in((s['Ky'],Jm[1]),(s['Kx'],Jm[0])):
        Lf=s['zig']; B=K*Lf; m=g/1e3; zt=ZN+GAP/2+Lf/2; h=cm[2]-zt; w=m*9.81        # B = N mm2; top of the folds, balance point above it
        k=B/Lf**3*np.array([[12,-6*Lf],[-6*Lf,4*Lf**2]]); kg=-w/Lf*np.array([[1.2,-Lf/10],[-Lf/10,2*Lf*Lf/15]])-np.array([[0,0],[0,w*h]])
        Mm=np.array([[m,m*h],[m*h,m*h*h+J*1e-3]]); ev=np.linalg.eigvals(np.linalg.solve(Mm,(k+kg)*1e3)); ev=np.sort(ev.real); out.append(math.sqrt(ev[0])/2/math.pi if ev[0]>0 else -1); kk=k+kg
        out.append(np.linalg.solve(kk,np.array([0,1.]))[1])                         # rad per N mm at the head
    return out                                                                    # side f, side c, front-back f, front-back c
if __name__=='__main__':
    hm=dict(g=12.7,cm=(.12,4.38,111.47),J=(3606.,3184.,2755.))
    for n,p in SPR.items():
        s=spring(*p)[1]; fx,cx,fy,cy=modes(s,hm['g'],hm['cm'],hm['J']); dr=math.degrees(cy*hm['g']*9.81e-3*(YC-hm['cm'][1]))
        print(n,'folds',s['n'],'height %.1f'%s['zig'],'swings a second: side %.1f, front-back %.1f'%(fx,fy),'| head hangs forward %.1f deg'%dr,'| stress at 12 deg lean %.0f, at a 50 g knock %.0f N/mm2'%(math.radians(12)*s['Kx']/s['Zm'],50*hm['g']*9.81e-3*(s['b']/2)/s['Zm']))
