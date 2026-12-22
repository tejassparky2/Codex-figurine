import sys; sys.path.insert(0,'projects/family_four_heart/base/fit_chk'); from cam import *
D=parts(['base','plaque','mom','girl']); print({k:(v[0].min(0).round(1).tolist(),v[0].max(0).round(1).tolist()) for k,v in D.items()}); V=View(D,1500,2000); ims=[]
for eye,to,roll in (((-40,-110,190),(28,-10,35),-25),((-10,-120,190),(28,-10,35),-30)):
    im,b=V.draw(*lookat(eye,to,roll)); ims.append(im)
c=Image.new('RGB',(2250,1000)); [c.paste(i.resize((750,1000)),(k*750,0)) for k,i in enumerate(ims)]; c.paste(Image.open('docs/owner_photos_local_family4_feet_a_2026-12-23.jpg').resize((750,1000)),(1500,0)); c.save('projects/family_four_heart/base/fit_chk/t1.jpg')
