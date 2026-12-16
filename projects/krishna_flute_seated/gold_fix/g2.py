"""g2.py : where are the yellow parts of the necklaces?  pieces between sculpted grooves, numbered"""
import sys; sys.argv=[sys.argv[0]]; exec(open("gold_fix/g1.py",encoding="utf8").read().split('if __name__')[0])
sys.path[:0]=["../../scripts/qa","../.."]
import clay_lines as CL; from qa_az.core import Part
V,F,L=load(); cen=V[F].mean(1); box=(cen[:,0]>-16)&(cen[:,0]<20)&(cen[:,1]<3)&(cen[:,1]>-12)&(cen[:,2]>16)&(cen[:,2]<52)&np.isin(L,(3,4))
P=Part(V,F,L); kf,ke,E=CL.curvature(P,0.12); a,b=E["fa"],E["fb"]; m=box[a]&box[b]&(ke>-0.9); n,c=connected_components(coo_matrix((np.ones(m.sum()),(a[m],b[m])),shape=(len(F),)*2),directed=False)
ar=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2; A=np.bincount(c,ar*box); big=np.flatnonzero(A>0.8); print(len(big)); rng=np.random.default_rng(1); L2=np.where(box,7,L); cols=["#E6BAA8","#141416","#F4F4F2","#8A5A00","#FFE24A","#00B51B","#FF00FF","#B9B9B9"]+["#%02X%02X%02X"%tuple(rng.integers(60,255,3)) for _ in range(22)]
for j,k in enumerate(big): L2[(c==k)&box]=8+j%22
rv.GREY=7; lk=rv.Look(V,F,L2,cols); im,cam=lk.shot(np.array((2,-30,32.)),18,0,0,1500,mode="lit"); im.save("gold_fix/seg.jpg"); np.save("gold_fix/seg.npy",np.where(box,c,-1))
for k in big:
    i=(c==k)&box; g=(ar[i]*(L[i]==3)).sum()/A[k]; print(k,round(A[k],1),"gold %d%%"%(100*g),np.average(cen[i],axis=0,weights=ar[i]).round(1),np.ptp(cen[i],axis=0).round(1))
