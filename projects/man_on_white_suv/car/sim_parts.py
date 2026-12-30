"""sim_parts.py : every glued part of the white SUV as ONE closed body in car coordinates (mm, road = z 0), taken from the PRINT FILES' own geometry -> car/sim/*.npz, and proof that the 3MF files hold exactly these shapes (volume + size of every body)."""
import os,numpy as np,manifold3d as mf,glob,json,re,zipfile,trimesh,sys; sys.path.insert(0,'scripts'); import npz_store
M=mf.Manifold; J='projects/man_on_white_suv/'; W=J+'car/w/'; S=J+'car/sim/'; TRIM=dict(rear=1.25,front=.42)
mk=lambda v,f:M(mf.Mesh(v.astype(np.float32),f.astype(np.uint32)))
def ld(n): z=np.load(W+n); return mk(z['v'],z['f'])
def sv(n,m): u=m.to_mesh(); np.savez(S+n+'.npz',v=np.asarray(u.vert_properties)[:,:3].astype(float),f=np.asarray(u.tri_verts).astype(np.int64)); print('%-12s %8.2f cm3  bodies %d  %s'%(n,m.volume()/1000,len(m.decompose()),m.status()))
U=lambda L:M.batch_boolean(L,mf.OpType.Add); P={}
lo={}
for k in ('front','rear'):
    L=[ld(os.path.basename(f)) for f in sorted(glob.glob(W+f'h_{k}_*.npz'))]; m=U(L); z=min(q.bounding_box()[2] for q in L); P[k]=m.trim_by_plane((0,0,1),z+TRIM[k]); lo[k]=z+TRIM[k]
side=lambda m,s:M.compose([q for q in m.decompose() if (q.bounding_box()[0]+q.bounding_box()[3])*s>0])
P['floor']=ld('u_floor.npz'); P['bumper']=ld('u_apron.npz'); P['rearglass']=ld('i_glass_rear.npz'); P['bar']=ld('i_bar.npz'); P['emblem']=ld('i_emblem.npz')
for n,m in (('rail',ld('u_rail.npz')),('window',ld('i_glass_side.npz')),('lamp',ld('i_lamps.npz')),('mirror',U([ld(f'm_{c}.npz') for c in (0,1,2)]))):
    for t,s in (('L',-1),('R',1)): P[n+t]=side(m,s)
wh=U([ld('w_1.npz'),ld('w_2.npz')])
for q in wh.decompose():
    b=q.bounding_box(); n='wheel'+('F' if (b[1]+b[4])/2<130 else 'B')+('L' if b[0]+b[3]<0 else 'R'); P[n]=P[n]+q if n in P else q
z=np.load(J+'ready/man/a0.npz'); Q=json.load(open(J+'seat_man9.json')); P['man']=mk(z['v']+[0,Q['ty'],Q['tz']],z['f'])
b=np.load(J+'base/pill156/assembled.npz'); B=mk(b['bv']-b['fig_off'],b['bf']); P['base']=max(B.decompose(),key=lambda q:q.volume())
for n,m in P.items(): sv(n,m)
np.savez(S+'lo.npz',**lo)
# the files themselves
def bodies(p):
    z=zipfile.ZipFile(p); t=z.read([n for n in z.namelist() if n.startswith('3D/Objects/')][0]).decode(); out=[]
    for o in re.findall(r'<object id="\d+"[^>]*>.*?</object>',t,re.S):
        v=np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"',o),float); f=np.array(re.findall(r'v1="(\d+)" v2="(\d+)" v3="(\d+)"',o),int); m=mk(v,f); out.append((round(m.volume()/1000,3),np.ptp(v,0).round(2).tolist()))
    return out
for f in sys.argv[1:]: print(f.split('/')[-1]); [print('   ',*q) for q in bodies(f)]
for n in ('k_rear_0','k_rear_4','k_front_0','k_front_1','k_front_2','k_front_3','e_0','e_1','e_2','b_black','b_silver','r_red'): z=np.load(W+n+'.npz'); print('source',n,round(mk(z['v'],z['f']).volume()/1000,3),np.ptp(z['v'],0).round(2).tolist())
