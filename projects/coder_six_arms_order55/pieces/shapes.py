"""flat shapes and the rounded slab the pieces are made of"""
import numpy as np, manifold3d as M
LAY=.16; CS=M.CrossSection
COL=['skin','black','white','shirt','jeans','grey','red','green','blue','yellow','pink']
def rr(x0,y0,x1,y1,r): return CS.square((x1-x0-2*r,y1-y0-2*r)).translate((x0+r,y0+r)).offset(r,M.JoinType.Round,2,64)
def cap(x0,x1,y,h): return rr(x0,y-h/2,x1,y+h/2,h/2-1e-3)
def circ(x,y,r): return CS.circle(r,64).translate((x,y))
def stroke(p,w):
    o=CS()
    for a,b in zip(p[:-1],p[1:]): o=o+M.CrossSection.batch_hull([circ(*a,w/2),circ(*b,w/2)])
    return o
def slab(cs,t,top=.7,bot=.3):
    """extrusion with a rounded upper edge and a small lower bevel, in steps of one layer"""
    zs=[(i*LAY,bot-i*LAY) for i in range(int(bot/LAY)+1)]; b=[M.Manifold.extrude(cs.offset(-max(d,0),M.JoinType.Round,2,48),t-top-z).translate((0,0,z)) for z,d in zs]; n=int(round(top/LAY))
    for i in range(n): z=t-top+i*top/n; d=top-np.sqrt(max(top**2-((i+1)*top/n)**2,0)); b.append(M.Manifold.extrude(cs.offset(-d*.8,M.JoinType.Round,2,48),top/n+1e-3 if i<n-1 else top/n).translate((0,0,z)))
    return M.Manifold.batch_boolean(b,M.OpType.Add)
