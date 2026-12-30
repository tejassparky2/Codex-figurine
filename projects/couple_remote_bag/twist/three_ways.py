"""three_ways.py : owner 30 Dec, two YouTube videos (b_FrrllTHqs hand craft, G5bZE9tIKXM a factory bobblehead opened) -> renders/Three-ways.jpg: spring on the neck there and here (stills local only)"""
import sys; OUT=sys.argv[1]; import runpy; from PIL import Image,ImageDraw
sys.argv=['x',OUT]; O=runpy.run_path('projects/couple_remote_bag/twist/expand_steps.py',run_name='x'); card,tag,arr,f,G,RED=[O[k] for k in('card','tag','arr','f','G','RED')]; W=1200; D='projects/couple_remote_bag/renders/'
def pic(n,src,box,t,h=700): o,d=card(170+h,n,t); o.paste(src.crop(box).resize((W,h),Image.LANCZOS),(0,170)); d=ImageDraw.Draw(o); d.rectangle((0,0,W-1,169+h),outline='#D0D4D8',width=3); return o,d
fa=Image.open(D+'video_factory_local.png').convert('RGB'); cr=Image.open(D+'video_craft_local.png').convert('RGB'); ou=Image.open(D+'Head-stays-on.jpg').convert('RGB')
A,d=pic('1',fa,(60,120,420,330),'Factory head, opened: tight rings\non a stud, no glue to be seen'); arr(d,(300,790),(500,690),14); tag(d,190,810,'4 tight rings\non the neck stud',G,38); arr(d,(980,800),(790,520),14); tag(d,1000,795,'wide soft rings\ninside the head',G,38)
B,d=pic('2',cr,(440,40,800,250),'Hand made: spring over the neck, glue\non the bottom ring only, wait 24 hours'); arr(d,(330,760),(205,480),14); tag(d,400,800,'glue here only',G,38)
s=ou.crop((0,990+168,1200,990+968)); C,d=pic('3',s,(100,0,1100,800),'Ours: tight rings on a pin, plus lip,\nwire hole and gel against pulling off',800)
Z=Image.new('RGB',(W,A.height+B.height+C.height+40),'white'); y=0
for q in(A,B,C): Z.paste(q,(0,y)); y+=q.height+20
Z.save(D+'Three-ways.jpg',quality=90); Z.resize((780,int(Z.height*.65))).save(OUT)
