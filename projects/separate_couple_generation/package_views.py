from pathlib import Path
import json, shutil, hashlib
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parent
selection = {
    'bride': {'front':'bride_front_v2.png','left':'bride_left_v1.png','back':'bride_back_v1.png','right':'bride_right_v1.png'},
    'groom': {'front':'groom_front_v1.png','left':'groom_left_v1.png','back':'groom_back_v2.png','right':'groom_right_v1.png'},
}
manifest = {'status':'review inputs; no Tripo submission or credit spending', 'assembled_target_height_mm':150, 'view_convention':'front, anatomical left (nose image-left), back, anatomical right (nose image-right)', 'files':{}}
font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 25)
for person, views in selection.items():
    dest = root/'input'/person
    dest.mkdir(parents=True,exist_ok=True)
    sheet = Image.new('RGB',(1440,600),'white')
    draw = ImageDraw.Draw(sheet)
    for i,(view,filename) in enumerate(views.items()):
        src = root/'images'/filename
        dst = dest/(view+'.png')
        shutil.copy2(src,dst)
        with Image.open(dst) as im:
            assert im.size==(1024,1536), (dst,im.size)
            manifest['files'][f'{person}/{view}']={'path':str(dst.relative_to(root)), 'source':filename, 'size':list(im.size), 'sha256':hashlib.sha256(dst.read_bytes()).hexdigest()}
            thumb=im.convert('RGB')
            thumb.thumbnail((350,525))
            sheet.paste(thumb,(i*360+(360-thumb.width)//2,55))
        draw.text((i*360+15,15),f'{person.title()} - {view}',font=font,fill='#222222')
    sheet.save(root/(person+'_four_view_review.jpg'),quality=95)
(root/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print('Packaged 8 full resolution PNGs; created two four-view review sheets.')
