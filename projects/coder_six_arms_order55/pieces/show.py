import sys, numpy as np; sys.path.insert(0,'scripts'); import npz_store, quick_render as Q; from PIL import Image
J='projects/coder_six_arms_order55/pieces/'; HEX=['#DEA485','#0E0E10','#FFFFFF','#7FB2E5','#01387B','#8C979D','#D0201A','#0F7A4A','#1E8FD8','#FFCC33','#F1B3C0']; o=[]
for k in sys.argv[2:]:
    z=np.load(J+k+'.npz'); v=z['v']@np.array([[1,0,0],[0,0,1],[0,-1,0]],np.float32); v=v[z['f']].reshape(-1,3); S=Q.Studio(v.astype(np.float32),np.arange(len(v)).reshape(-1,3).astype(np.int64),z['l'].astype(int),HEX,-1)      # piece front (z) looks at the camera (-y)
    for y,e in ((0,0),(-35,25)): o.append(S.shot(y,None,620,620,elev=e))
n=4; W=Image.new('RGB',(620*n,620*-(-len(o)//n)),'white'); [W.paste(i,((j%n)*620,(j//n)*620)) for j,i in enumerate(o)]; W.save(sys.argv[1]); print(W.size)
