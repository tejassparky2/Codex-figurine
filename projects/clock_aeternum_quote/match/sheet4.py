"""white/w_*.png -> separate pictures + one sheet on pure white"""
import sys; from PIL import Image
n={0:'front',90:'right',180:'back',270:'left',35:'angle'}; sz=int(sys.argv[1]); I={}; PX=sys.argv[3] if len(sys.argv)>3 else 'w'; SF='_stand' if PX=='s' else ''
for y,k in n.items():
    try: m=Image.open(f'white/{PX}_{y}.png')
    except FileNotFoundError: continue
    b=Image.new('RGB',m.size,'white'); b.paste(m,(0,0),m); I[k]=b; b.save(f'white/clock_{k}{SF}.jpg',quality=95)
s=Image.new('RGB',(2*sz,2*sz),'white')
for i,k in enumerate(sys.argv[2].split(',')): s.paste(I[k].resize((sz,sz),3),((i%2)*sz,(i//2)*sz))
s.save(f'white/clock_4_sides{SF}.jpg',quality=95)
