"""plates2.py : A1 test plates.  1 = both real necks + 6 springs (2 of each strength) + HIS head; 2 = HER head.  Heads in one colour, upside down on a flat cut of the crown (test only), solid region as a modifier box."""
import sys; sys.path[:0]=['projects/couple_remote_bag/wob2']; import numpy as np,manifold3d as mf,json,wob2 as q
M=mf.Manifold; ld=lambda f:(lambda z:M(mf.Mesh(z['v'].astype(np.float32),z['f'].astype(np.uint32))))(np.load(f))
def save(n,m): u=m.to_mesh(); f=np.asarray(u.tri_verts).astype(np.int64); np.savez(q.O+n+'.npz',v=np.asarray(u.vert_properties)[:,:3].astype(float),f=f,l=np.zeros(len(f),int))
OFF={}
for k,x,y,cut in(('m',-26.,6.,4.2),('w',0.,0.,4.2)):
    h=ld(q.O+k+'_head.npz').simplify(.015); top=h.bounding_box()[5]-cut; j=json.load(open(q.O+k+'_mass.json')); b=j['box']; box=M.cube((b[3]-b[0],b[4]-b[1],b[5]-b[2])).translate((b[0],b[1],b[2])); z7=top-4.0; h=h.trim_by_plane((0,0,-1),-top)+M.extrude(h.slice(z7).simplify(.05),top-z7).translate((0,0,z7)); fl=lambda m:m.rotate((180,0,0)); g=fl(h).bounding_box(); t=(x-(g[0]+g[3])/2,y-(g[1]+g[4])/2,-g[2]); save('p_'+k+'head',fl(h).translate(t)); save('p_'+k+'solid',fl(box.trim_by_plane((0,0,-1),-top)).translate(t)); OFF[k]=dict(t=t,top=top); print(k,'foot on the plate mm2',round(fl(h).translate(t).slice(.1).area()),'size',[round(g[i+3]-g[i]) for i in range(3)])
json.dump(OFF,open(q.O+'plate_shift.json','w')); nk=[]
for k,x in(('w',10.),('m',32.)): n=ld(q.O+k+'_neck.npz'); b=n.bounding_box(); nk.append(n.translate((x-(b[0]+b[3])/2,14-(b[1]+b[4])/2,-b[2])))
save('p_necks',M.compose(nk)); sp=[]; pad=M.cylinder(.2,4.,4.)
for i,n in enumerate(('1','2','3')*2):
    m,_=q.spring(*q.SPR[n],notch=int(n)); b=m.bounding_box(); sp.append((m+pad.translate((0,b[1]-1.5,0))+pad.translate((0,b[4]+1.5,0))).translate((-1+12.5*i-(b[0]+b[3])/2,-36-b[1],0)))
save('p_springs',M.compose(sp)); a=[M.compose(nk),M.compose(sp),ld(q.O+'p_mhead.npz')]; print('gaps',[round(a[i].min_gap(a[j],20),1) for i in range(3) for j in range(i)])
