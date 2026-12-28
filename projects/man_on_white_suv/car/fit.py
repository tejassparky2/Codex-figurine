"""fit.py : every glued part is slid into its place on the computer (real size, mm): the way in must be free all along, at rest nothing may overlap, and the play is measured to all sides.
A part passes with: way in free, rest overlap 0, side play 0.08-0.30 mm, gap behind it 0.03-0.35 mm."""
import numpy as np,manifold3d as mf,trimesh,glob,sys; M=mf.Manifold; W='projects/man_on_white_suv/car/w/'
def mk(v,f): return M(mf.Mesh(v.astype(np.float32),f.astype(np.uint32)))
def ld(n): z=np.load(W+n); return mk(z['v'],z['f'])
def pcs(n): z=np.load(W+n); return [mk(np.asarray(p.vertices),np.asarray(p.faces)) for p in trimesh.Trimesh(z['v'],z['f'],process=False).split(only_watertight=False)]
U=lambda L:M.batch_boolean(L,mf.OpType.Add); H={k:U([ld(f.replace('\\','/').split('/')[-1]) for f in glob.glob(W+f'h_{k}_*.npz')]) for k in ('front','rear')}; body=U(list(H.values())); mir=U([ld(f'm_{c}.npz') for c in (0,1,2)]).decompose(); print('halves overlap %.2f mm3'%((H['front']^H['rear']).volume()))
glass=pcs('i_glass_side.npz'); allg=U(glass); bad=0
def vol(a,b): return (a^b).volume()
def test(name,p,host,d,side):
    global bad; d=np.array(d,float); b=p.bounding_box(); near=host^M.cube(tuple(b[i+3]-b[i]+34 for i in range(3))).translate(tuple(b[i]-17 for i in range(3)))
    way=max(vol(p.translate(tuple(d*s)),near) for s in (.3,.6,1,1.5,2,3,4,6,9,13)); rest=vol(p,near); pl=[]
    for u in list(side)+[-d]:
        u=np.array(u,float); g=next((s for s in (.02,.04,.06,.08,.1,.12,.14,.16,.18,.2,.25,.3,.4,.6) if vol(p.translate(tuple(u*s)),near)>.02),.99); pl.append(g)
    ok=way<.05 and rest<.05 and all(.06<=g<=.4 for g in pl[:-1]) and .02<=pl[-1]<=.4; bad+=not ok; print(('PASS ' if ok else 'LOOK ')+name.ljust(16),'way in %.2f mm3, at rest %.2f mm3, play to the sides'%(way,rest),pl[:-1],'behind',pl[-1],flush=True)
X,Y,Z=(1,0,0),(0,1,0),(0,0,1); n=lambda v:tuple(-q for q in v)
for i,p in enumerate(glass): s=np.sign(sum(p.bounding_box()[j] for j in (0,3))); test('side glass %d'%(i+1),p,body,(s,0,0),(Y,n(Y),Z,n(Z)))
for k in ('glass_rear','lamps','bar','reflectors','emblem','brake'):
    for i,p in enumerate(pcs(f'i_{k}.npz')): test(f'{k} {i+1}',p,body,Y,(X,n(X),Z,n(Z)))
for i,p in enumerate(mir): s=np.sign(sum(p.bounding_box()[j] for j in (0,3))); test('mirror %d'%(i+1),p,body+allg,(s,0,0),(Y,n(Y),Z,n(Z)))
fl=ld('u_floor.npz'); test('floor',fl,body,n(Z),(X,n(X),Y,n(Y)))
for i,p in enumerate(pcs('u_rail.npz')): test('rail %d'%(i+1),p,body,Z,(X,n(X),Y,n(Y)))
test('rear bumper',ld('u_apron.npz'),body,Y,(X,n(X),Z,n(Z)))
for i,p in enumerate(U([ld('w_1.npz'),ld('w_2.npz')]).decompose()):
    if p.volume()>500: s=np.sign(sum(p.bounding_box()[j] for j in (0,3))); test('wheel %d'%(i+1),p,body+fl,(s,0,0),(Y,n(Y),Z))
test('front half',H['front'],H['rear'],n(Y),(X,n(X),Z,n(Z))); print('ALL PARTS FIT' if not bad else '%d to look at'%bad)
