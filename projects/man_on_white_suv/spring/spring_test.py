"""spring_test.py : wobble test for the bobblehead (owner 2026-12-28 "Plastic spring won't work?" + his link to a printed zig-zag spring, 3D Printy, CC BY; own geometry here).
3 zig-zag springs printed LYING DOWN (lines run along the wire = strong, no support), 2 of each, 1 / 2 / 3 notches = soft / medium / stiff; a neck on a foot; a plain head of the real size.
Every part has the same socket 8.25 x 6.25 x 8.3 mm; later a metal spring gets a small adapter with the same 8 x 6 block.  All springs hold the head at the same height: 24 mm between the sockets."""
import numpy as np, manifold3d as mf, math, sys
D='projects/man_on_white_suv/spring/w/'; mf.set_circular_segments(96); CS=mf.CrossSection; M=mf.Manifold
T=6.0; BW,BL=8.0,8.0; CLR=.125; GAP=24.0
def stroke(P,a):
    c=CS.circle(a/2); return CS.batch_boolean([CS.batch_hull([c.translate(P[i]),c.translate(P[i+1])]) for i in range(len(P)-1)],mf.OpType.Add)
def spring(a,n,b,pitch,notch):
    """a = wire width (2 or 3 printed lines), n = arms, b = arm length, pitch = arm distance"""
    zig=(n-1)*pitch; y0=(GAP-zig)/2; P=[(0,y0-pitch/2 if y0>pitch/2 else 0),(0,y0)]; s=1; r=pitch/2
    for i in range(n):
        y=y0+i*pitch
        if i<n-1:
            xe=s*(b/2-r); P.append((xe,y)); t=np.linspace(-math.pi/2,math.pi/2,14)[1:]; P+=[(xe+s*r*math.cos(q),y+r+r*math.sin(q)) for q in t]; s=-s
        else: P+= [(0,y)]
    P.append((0,GAP-(y0-pitch/2) if y0>pitch/2 else GAP)); c=stroke(P,a)
    sh=max(1.2,y0-pitch/2+.01); wide=CS.square((10,sh)).translate((-5,0)); c+=wide+CS.square((10,sh)).translate((-5,GAP-sh))
    blk=CS.hull_points([(-BW/2+.8,-BL),(BW/2-.8,-BL),(BW/2,-BL+1.2),(BW/2,.01),(-BW/2,.01),(-BW/2,-BL+1.2)]); c+=blk+blk.mirror((0,1)).translate((0,GAP))
    for k in range(notch): c-=CS.circle(.55).translate((-5,.0)).translate((10.,0)) if False else CS.square((1.0,.7),True).translate((-BW/2+1.6+k*2.0,-BL))
    m=M.extrude(c,T); L=n*b+n*pitch*.57
    I=T*a**3/12; J=T*a**3/3*(1-.63*a/T); K1=3000*I/L; K2=1110*J/L; return m,(K1,K2,12*3000*I/(n*b**3)*2,T*a*a/6)
def rect_socket(z,down=True): # opening at z, going down
    h=8.3; s=M.cube((BW+2*CLR,T+2*CLR,h+.01),True).translate((0,0,z-h/2)); e=M.hull(M.cube((BW+2*CLR+1.0,T+2*CLR+1.0,.02),True).translate((0,0,z))+M.cube((BW+2*CLR,T+2*CLR,.02),True).translate((0,0,z-.5))); return s+e
def rev(P): return M.revolve(CS([np.array(P)]),96)
post=22.0; foot=rev([(0,0),(25,0),(25,3.6),(24,4.6),(7,4.6),(7,post),(0,post)])-rect_socket(post)
# head upside down: crown on the plate, chin on top; real size with the head 60 % bigger: 54 mm high, 34 wide
H=54.0; zz=np.linspace(0,H,40); u=zz/H; R=11+6*np.sin(np.clip(u/.45,0,1)*math.pi/2); R=np.where(u>.55,17-3.2*((u-.55)/.45)**2,R); cav=27.0
head=rev([(0,0)]+[(float(r),float(z)) for r,z in zip(R,zz)]+[(0,H)]); sock=H-cav
head-=M.cylinder(cav+.1,10,10).translate((0,0,sock)); head-=rect_socket(sock)
S=[spring(.84,9,10.0,2.24,1),spring(.84,6,10.0,2.24,2),spring(1.26,8,10.6,2.66,3)]
g=9.81e-3; m=float(sys.argv[1]) if len(sys.argv)>1 else 12.
for i,(s,(k1,k2,ax,Zm)) in enumerate(S):
    h=GAP/2+H/2-3; W=m*g; Ii=m*1e-3*((h*1e-3)**2+.0165**2)
    f=[math.sqrt(max(0,(k-W*h)*1e-3/Ii))/2/math.pi for k in (k1,k2)]; print(f'spring {i+1}: volume {s.volume()/1000*1.24:.1f} g, K {k1:.1f}/{k2:.1f} Nmm/rad, needs > {W*h:.1f}; side {f[0]:.1f}, front-back {f[1]:.1f} wobbles/s; sag {W/ax:.2f} mm; 50 g knock {W*50*5/Zm:.0f} MPa; bodies {len(s.decompose())}')
swing=math.degrees(math.atan(3./((GAP)/2))); print('head can lean about %.0f deg before the neck stops it'%swing)
def out(n,m,x,y,z=0,rot=0):
    m=m.rotate((0,0,rot)).translate((x,y,z)); u=m.to_mesh(); np.savez(D+n+'.npz',v=np.asarray(u.vert_properties)[:,:3].astype(np.float64),f=np.asarray(u.tri_verts).astype(np.int64),l=np.zeros(len(u.tri_verts),int)); b=m.bounding_box(); print(n,'genus',m.genus(),'box',[round(q,1) for q in b])
out('p_head',head,-24,20); out('p_neck',foot,24,20)
for i,(s,_) in enumerate(S):
    for c in range(2): out(f'p_spring{i+1}{"ab"[c]}',s,-42+28*i+13*c+3,-52)
# assembled pictures: neck, spring standing, head the right way up
for i,(s,_) in enumerate(S):
    st=s.translate((0,0,-T/2)).rotate((90,0,0)).translate((0,0,0)); st=st.translate((0,0,post)); hd=head.rotate((180,0,0)).translate((0,0,post+GAP+sock)); b=st.bounding_box(); ov=(st^hd).volume()+(st^foot).volume(); print('assembled',i+1,'spring z',round(b[2],1),round(b[5],1),'overlap mm3 %.3f'%ov,'chin at',round(hd.bounding_box()[2],1),'neck top',post)
    for n,q in (('neck',foot),('spring',st),('head',hd)):
        u=q.to_mesh(); np.savez(D+f'as{i+1}_{n}.npz',v=np.asarray(u.vert_properties)[:,:3].astype(np.float64),f=np.asarray(u.tri_verts).astype(np.int64))
# picture: left = put together and cut open, right = the parts one above the other
v,f,l=[],[],[]; n0=0
def add(q,lab):
    global n0
    u=q.to_mesh(); a=np.asarray(u.vert_properties)[:,:3].astype(float); b=np.asarray(u.tri_verts).astype(int); v.append(a); f.append(b+n0); l.append(np.full(len(b),lab)); n0+=len(a)
st=S[1][0].translate((0,0,-T/2)).rotate((90,0,0)).translate((0,0,post)); hd=head.rotate((180,0,0)); half=M.cube((80,40,200),True).translate((0,-20,60)); keep=lambda q:q-half
add(keep(foot).translate((-34,0,0)),0); add(st.translate((-34,0,0)),1); add(keep(hd.translate((0,0,post+GAP+sock))).translate((-34,0,0)),2)
add(foot.translate((34,0,0)),0); add(st.translate((34,0,14)),1); add(hd.translate((34,0,post+GAP+sock+44)),2)
np.savez(D+'scene.npz',v=np.concatenate(v),f=np.concatenate(f),l=np.concatenate(l))
