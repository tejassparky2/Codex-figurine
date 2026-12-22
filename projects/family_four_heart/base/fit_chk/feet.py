import sys; w=sys.argv[1]; sys.argv=['x',w]
src=open('projects/family_four_heart/base/fit_chk/girl_pose.py').read().split("print('design pose cost'")[0]; exec(src)
k={'girl':'10','mom':'2'}[w]
def C2(q,z=0):
    i=L([q[0],q[1],z,0,0,q[2]]); r=(i==ids[k])&roi[k]; return (r^M[k]).sum()/M[k].sum()
for z in (0,1,3):
    best=None
    for s in([0,0,0],[4,0,0],[3,-3,0],[5,2,0],[4,0,12],[4,0,-12]):
        r=minimize(C2,s,args=(z,),method='Nelder-Mead',options=dict(initial_simplex=np.array([s,[s[0]+1.5,s[1],s[2]],[s[0],s[1]+1.5,s[2]],[s[0],s[1],s[2]+6.]]),maxiter=90,xatol=.03,fatol=.001))
        if best is None or r.fun<best.fun: best=r
    print(w,'height',z,'design miss',round(C2([0,0,0]),3),'best miss',round(best.fun,3),'moved x,y mm, turned deg',best.x.round(2))
    if z==0:
        i=cv2.resize(L([best.x[0],best.x[1],0,0,0,best.x[2]]),(1500,2000),interpolation=cv2.INTER_NEAREST); o=np.clip(im.astype(float)*1.8,0,255).astype('uint8')
        for nm,cc in ids.items():
            if nm!='rest': g=cv2.morphologyEx((i==cc).astype('uint8'),cv2.MORPH_GRADIENT,np.ones((3,3))); o[g>0]=[0,255,0]
        Image.fromarray(o[600:1300]).save(f'projects/family_four_heart/base/fit_chk/feet_{w}.jpg')
