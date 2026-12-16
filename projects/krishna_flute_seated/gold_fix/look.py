import sys; src,out=sys.argv[1:3]; sys.argv=[sys.argv[0]]; exec(open("gold_fix/g1.py",encoding="utf8").read().split('if __name__')[0]); V,F,L=load(src)
rv.GREY=7; lk=rv.Look(V,F,L,["#E6BAA8","#141416","#F4F4F2","#8A5A00","#FFE24A","#00B51B","#FF00FF","#B9B9B9"])
S=[((0,-44,30),16,0),((0,-44,46),16,0),((22,-40,25),16,0),((-14,-44,12),14,0),((-26,-30,60),20,0),((40,-10,25),28,-90),((-40,-10,25),28,90),((0,40,25),34,180),((0,30,50),30,180)]
rv.grid([rv.label(lk.shot(np.array(p,float),h,y,0,620,mode="lit")[0],f"{p} yaw {y}") for p,h,y in S],3).save(out,quality=90)
