import sys; from PIL import Image
v=sys.argv[1]; a=Image.open(f'projects/school_couple/renders/{v}.png').convert('RGB'); print(a.size)
S=Image.new('RGB',(1900,1120),'white'); b=a.copy(); b.thumbnail((746,1120)); S.paste(b,(0,0)); W,H=a.size
def c(box,xy,w): i=a.crop(tuple(int(q*(W if k%2==0 else H)) for k,q in enumerate(box))); i=i.resize((w,int(w*i.height/i.width)),3); S.paste(i.crop((0,0,w,660)),xy)
B=eval(sys.argv[2]) if len(sys.argv)>2 else [(.27,.02,.55,.22),(.5,.09,.76,.27),(.15,.47,.55,.63),(.12,.82,.85,1)]
for bx,xy in zip(B,((756,0),(1326,0),(756,670),(1326,670))): c(bx,xy,560)
S.save('C:/Users/tejas/AppData/Local/Temp/claude/s/807956082965/scratchpad/sc1.jpg',quality=92)
