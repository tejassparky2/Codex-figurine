"""badge2.py : car badge v2 (owner photo 2 Jan 01:22 "Logo for car not printed well"): the old one was bent like the tail gate and printed on its bent back in one colour with 0.35 mm lines = smeared.
New: flat oval 8.9 x 6.1 (hollow 9.26 x 6.5), black plate 0.8 mm + silver rings 0.48 mm, every line 0.55-0.8 mm wide, lying, face up.  6 copies: the best one is used.  -> car/w/badge2_black.npz, badge2_silver.npz (plate coordinates)"""
import sys,numpy as np,manifold3d as mf
CS=mf.CrossSection; M=mf.Manifold; W='projects/man_on_white_suv/car/w/'; u=4.45/67; mf.set_circular_segments(96)
el=lambda a,b,y=0:CS.circle(1).scale((a*u,b*u)).translate((0,y*u)); ring=lambda a,b,w,y=0:el(a,b,y)-el(a,b,y).offset(-w,mf.JoinType.Round)
o=el(67,46); sign=(ring(67,46,.8)+(ring(19,40,.55)+ring(45,21,.55,18)))^o
def save(n,m): t=m.to_mesh(); f=np.asarray(t.tri_verts).astype(np.int64); np.savez(W+n+'.npz',v=np.asarray(t.vert_properties)[:,:3].astype(float),f=f,l=np.zeros(len(f),int))
B=M.extrude(o,.8); S=M.extrude(sign,.48).translate((0,0,.8)); at=[(-30+14*i,32) for i in range(6)]
save('badge2_black',M.compose([B.translate((x,y,0)) for x,y in at])); save('badge2_silver',M.compose([S.translate((x,y,0)) for x,y in at])); print('sign mm2 %.1f'%sign.area(),'gaps inside', [round(c.area(),2) for c in (o-sign).decompose()])
