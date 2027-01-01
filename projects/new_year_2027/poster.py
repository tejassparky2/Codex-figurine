"""poster.py : puts the words and the Yours3D logo on w/full.png (scene.py) -> Yours3D-New-Year-2027-post.png (1080 x 1350, Instagram / Facebook post) and -story.png (1080 x 1920, story / WhatsApp status)"""
import subprocess, sys, tempfile; from pathlib import Path; from PIL import Image
D = Path(__file__).resolve().parent; sys.path.insert(0, str(D.parent / "packaging")); import pack as P
BG = D / "w" / (sys.argv[1] if len(sys.argv) > 1 else "full.png"); f = (D.parent / "packaging" / "fonts").as_uri()
CSS = P.CSS.replace("FONTS", f)
def page(W, H, top, head, size, lead, tag, foot, gap):
    return f"""<!doctype html><meta charset=utf-8><style>{CSS} body{{width:{W}px;height:{H}px;overflow:hidden;background:#0c0b0c;position:relative}} .g{{position:absolute;left:0;width:100%}}</style>
<img class=a style="left:0;top:{-top}px;width:{W}px" src="{BG.as_uri()}">
<div class=g style="top:0;height:{head + 420}px;background:linear-gradient(#0b0a0bb0,#0b0a0b60 55%,#0b0a0b00)"></div>
<div class=g style="bottom:0;height:{H - tag + 190}px;background:linear-gradient(#0b0a0b00,#0b0a0bcc 38%,#0b0a0be0)"></div>
<div class=a style="left:72px;top:{head}px;font:italic 500 {size}px/{lead} L;letter-spacing:-.018em;color:#F0DDB4;white-space:nowrap">Happy<br>New Year</div>
<div class=a style="left:0;width:{W}px;top:{tag}px;text-align:center;font:italic 400 47px/1.2 L;color:#F0DDB4">A new year, layer by layer.</div>
{P.mark(f"left:72px;top:{foot}px;width:66px;height:64.5px")}{P.word(f"left:156px;top:{foot + 13}px;width:216px;height:40.2px")}
<div class=a style="right:72px;top:{foot + 2}px;text-align:right;font:600 27px/1.3 J;color:#E6CD98">@yours3dindia<br><span style="font-weight:400;font-size:23px;color:#C9A96E">yours3dindia.com</span></div>"""
for n, W, H, a in (("post", 1080, 1350, (330, 66, 150, 1.06, 1136, 1238, 0)), ("story", 1080, 1920, (0, 250, 168, 1.06, 1476, 1584, 0))):
    t = Path(tempfile.mkdtemp()) / "p.html"; t.write_text(page(W, H, *a), encoding="utf8"); o = D / f"Yours3D-New-Year-2027-{n}.png"
    subprocess.run([P.CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files", "--force-device-scale-factor=2", f"--window-size={W},{H}", f"--screenshot={o}", t.as_uri()], capture_output=True, timeout=60); im = Image.open(o).convert("RGB").resize((W, H), 3); im.save(o); print(o.name, im.size)
