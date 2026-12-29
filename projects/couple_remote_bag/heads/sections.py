"""sections.py MESH OUT axis=value ... : cuts through a mesh drawn in mm with the paint colour on the outline (to place necks, springs, gaps)."""
import sys, numpy as np, trimesh, cv2
PAL=[(168,186,230),(30,30,30),(200,200,200),(123,56,1),(17,29,187)]
def draw(files,spec,lo,hi,S=14):
    ax,val=spec.split('='); val=float(val); a='xyz'.index(ax); u,w=[i for i in range(3) if i!=a]; im=np.full((int((hi[w]-lo[w])*S),int((hi[u]-lo[u])*S),3),255,np.uint8)
    for t in range(int(np.ceil(lo[u]/5)*5),int(hi[u])+1,5): X=int((t-lo[u])*S); cv2.line(im,(X,0),(X,im.shape[0]),(225,225,225) if t%10 else (200,200,200),1); cv2.putText(im,str(t),(X+2,12),0,.4,(120,0,120),1)
    for t in range(int(np.ceil(lo[w]/5)*5),int(hi[w])+1,5): Y=int((hi[w]-t)*S); cv2.line(im,(0,Y),(im.shape[1],Y),(225,225,225) if t%10 else (200,200,200),1); cv2.putText(im,str(t),(2,Y-2),0,.4,(120,0,120),1)
    for k,p in enumerate(files):
        z=np.load(p); m=trimesh.Trimesh(z['v'],z['f'],process=False); n=np.eye(3)[a]; o=n*val; seg,fi=trimesh.intersections.mesh_plane(m,n,o,return_faces=True)
        for s,q in zip(seg,z['l'][fi]): cv2.line(im,(int((s[0][u]-lo[u])*S),int((hi[w]-s[0][w])*S)),(int((s[1][u]-lo[u])*S),int((hi[w]-s[1][w])*S)),PAL[int(q)],3,cv2.LINE_AA)
    cv2.putText(im,spec,(im.shape[1]-90,im.shape[0]-10),0,.6,(0,0,200),2); return im
if __name__=='__main__':
    files=sys.argv[1].split(','); out=sys.argv[2]; specs=[a for a in sys.argv[3:] if '=' in a and not a.startswith('box')]; b=[a for a in sys.argv[3:] if a.startswith('box=')]
    v=np.concatenate([np.load(p)['v'] for p in files]); lo,hi=v.min(0)-2,v.max(0)+2
    if b: q=[float(x) for x in b[0][4:].split(',')]; lo,hi=np.array(q[0::2]),np.array(q[1::2])
    I=[draw(files,s,lo,hi) for s in specs]; H=max(i.shape[0] for i in I); I=[cv2.copyMakeBorder(i,0,H-i.shape[0],0,12,cv2.BORDER_CONSTANT,value=(255,255,255)) for i in I]; cv2.imwrite(out,np.hstack(I)); print(np.hstack(I).shape)
