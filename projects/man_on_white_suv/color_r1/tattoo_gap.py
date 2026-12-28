"""tattoo_gap.py A1 A2 OUT WIDEN : the two thin skin lines between the tattoo bands (0.27 mm in Tripo's clay) become printable: every strip face of A1 (skin with black close on both sides) + the read-off centre line at the top grow by WIDEN mm."""
import sys,numpy as np; from scipy.spatial import cKDTree
sys.path.insert(0,'scripts'); import npz_store
S='projects/man_on_white_suv/color_r1/'; a1,a2,out,w=sys.argv[1],sys.argv[2],sys.argv[3],float(sys.argv[4])
z1,z2=np.load(a1),np.load(a2); L1=z1['l'] if 'l' in z1 else z1['labels']; key='l' if 'l' in z2 else 'labels'; L=z2[key].copy(); v,f=z2['v'],z2['f']; c=v[f].mean(1)
box=(c[:,0]>4)&(c[:,0]<18)&(c[:,2]>50)&(c[:,2]<69)&(c[:,1]<6); I=np.where(box)[0]; q=c[I]; l1=L1[I]
blk=I[l1==1]; tb=cKDTree(c[blk]); sk=I[l1==0]; d,_=tb.query(c[sk]); near=d<.45; sk,d=sk[near],d[near]
ts=cKDTree(c[sk]); nb=ts.query_ball_point(c[sk],.2); mx=np.array([d[n].max() for n in nb]); G=sk[mx<.19]
P=np.load(S+'s6/points.npz',allow_pickle=True); names=list(P['names']) if 'names' in P else None
def pt(view,xy): A=P[view+'_p']; return A[int(xy[1]),int(xy[0])]
line=[]
for part in ([('tatEnd',[[268,78],[272,92],[277,115],[282,140],[288,170],[293,200],[299,230],[306,260],[315,295]])],[('tatEnd',[[505,4],[510,20],[518,40],[526,58]]),('tatTop',[[383,20],[392,40],[400,60],[409,80],[417,100],[425,120],[433,140],[448,180],[464,220],[482,260]])]):
    p=np.array([pt(v_,x) for v_,pl in part for x in pl],float); p=p[np.isfinite(p).all(1)]; line.append(np.concatenate([p[i]+(p[i+1]-p[i])*np.linspace(0,1,24)[:,None] for i in range(len(p)-1)]))
line=np.concatenate(line); d1,_=cKDTree(c[G]).query(q); d2,_=cKDTree(line).query(q); m=((d1<w)|(d2<w+.135))&(L[I]==1); L[I[m]]=0
# hair behind the ears: the black goes on to the sculpted fold (flood over smooth clay)
import trimesh
def flood(ctr,rad,col,deg,lim,name):
    J=np.where(np.linalg.norm(c-np.array(ctr),axis=1)<rad)[0]; g=trimesh.Trimesh(v,f[J],process=False); g.merge_vertices(); A=g.face_adjacency[np.degrees(g.face_adjacency_angles)<deg]; l=L[J].copy(); lab=l.copy()
    for _ in range(500):
        m1=(l[A[:,0]]==col)&(l[A[:,1]]==0); m2=(l[A[:,1]]==col)&(l[A[:,0]]==0)
        if not (m1.any() or m2.any()): break
        l[A[m1,1]]=col; l[A[m2,0]]=col
    t_=v[f[J]]; ar=np.linalg.norm(np.cross(t_[:,1]-t_[:,0],t_[:,2]-t_[:,0]),axis=1)/2; n=ar[(l==col)&(lab==0)].sum(); print(name,'+%.2f mm2'%n,'ok' if n<lim else 'TOO MUCH, left out')
    if n<lim: L[J]=l
for s in (-1,1):
    flood([s*13.6,11.5,98.],6.,1,11.,30.,'hair behind ear %d'%s); flood([s*14.6,9.96,103.3],2.2,4,9.,2.,'gold on the ear %d'%s)
print('strip faces',len(G),'line points',len(line),'changed',int(m.sum())); d={k:z2[k] for k in z2}; d[key]=L; np.savez(out,**d)
