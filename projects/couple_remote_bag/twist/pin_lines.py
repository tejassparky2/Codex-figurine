"""pin_lines.py : the pins from the print lines: width at every height (the spring is about 6.6 mm inside)"""
src=open('projects/couple_remote_bag/twist/fit_lines.py',encoding='utf-8').read(); exec(src[:src.index("S={'neck tight'")]); import pins as p
for i,(x,y) in enumerate(((-26.4,-23.5),(-26.4,-11),(-26.4,2),(18.5,31),(31,31),(18.5,42.6))):
    w=[]
    for a,b,m in grid(x,y):
        if b>1.6: ys,xs=np.nonzero(m); w.append((round(b,2),round((np.ptp(xs)+np.ptp(ys))/2/R,2)))
    print(['neck','head'][i//3],i%3+1,'dots, drawn',p.WID[i%3+1],'printed',w)
