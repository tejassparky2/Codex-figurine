"""q7_temple.py IN OUT : owner circle 2026-12-18 "Didn't catched this?" (her right temple): hair line moved from the outer lip of the hair to the groove at its foot, traced from the front (hz.py views wallA, wallB)."""
import sys; sys.path[:0]=["scripts","scripts/auto",".",__file__.rsplit("q7_",1)[0]]; import numpy as np, quick_render as Q, hz; from trace_line import lift,cut_to_line
z=np.load(sys.argv[1]); V=z["v"].astype(float); F=z["f"].astype(np.int64); L=z["l"].astype(np.int16); S=Q.Studio(V,F,L,["#808080"]*8); c=S.c.astype(float); k=1.035
A=[(775,82),(755,106),(730,143),(708,185),(684,240),(657,305),(643,355),(630,405),(608,470),(588,512),(560,560),(534,603),(508,650),(484,703),(465,750),(445,792),(422,842),(402,888)]; B=[(700,165),(680,215),(656,265),(630,315),(606,362),(580,398),(535,437),(497,480),(470,530),(453,570),(430,680),(405,774),(385,862),(372,904),(361,954)]
C=np.vstack([lift(V,F,c,hz.cam(S,v)[1],[(x*k,y*k) for x,y in p]) for v,p in (("wallA",A),("wallB",B))]); V,F,L,(cap,bg),_=cut_to_line(V,F,L,[z["cap"],z["brush_gold"]],C,1,0)
import edge_cut as EC                                             # the two ends of the new line run into the old one: smooth the joins
G=V[F].mean(1); free=np.isin(L,(0,1))&(np.linalg.norm(G-C[0],axis=1)<2)|np.isin(L,(0,1))&(np.linalg.norm(G-C[-1],axis=1)<2.5); V,F,L,par=EC.cut_region(V,F,L,free,sigma=.4,drift=.45,pairs=[(0,1)],crease_deg=181,valley_k0=0); cap=cap[par]; bg=bg[par]
e=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); n=np.unique(e[:,0]*(len(V)+1)+e[:,1],return_counts=True)[1]; print("edges not shared by 2:",(n!=2).sum(),"faces",len(F))
np.savez(sys.argv[2],v=V.astype(z["v"].dtype),f=F.astype(z["f"].dtype),l=L.astype(z["l"].dtype),cap=cap,brush_gold=bg)
