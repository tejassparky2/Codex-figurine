"""pack.py : Yours3D packaging prints: logo sticker, thank-you card, name seal.  (owner 2026-12-25: "good black box ... my logo to be sticked on box ... and a thankyou card all should be perosnalized and look premium")

  pack.py brand                                         the parts that are the same for everyone (print once, 50 or more): sticker 80 mm round + its gold-foil layer, card with a line for the name
  pack.py order "Arjun" PICTURE.png [--note "..."] [--out DIR]    one customer: card with the name and a picture of THEIR figurine + a name seal for the box flap

Pages are the cut size + 3 mm on every side.  *-foil.pdf: everything black there is gold foil.  Vector text and logo (brand/header-logo-gold.svg), website fonts (Lora, Plus Jakarta Sans, both OFL).
PICTURE = a render on plain white, or a PNG that is already cut out.  Customer names and pictures stay in projects/packaging/orders (never pushed)."""
import argparse, html, re, subprocess, sys, tempfile
from pathlib import Path
import pymupdf as fitz, numpy as np, segno
from PIL import Image, ImageFilter
D = Path(__file__).resolve().parent; SVG = Path("C:/Users/tejas/website/yourideas3d/public/brand/header-logo-gold.svg").read_text(encoding="utf8"); CHROME = "C:/Program Files/Google/Chrome/Application/chrome.exe"
INK, IVORY, GOLD, LIGHT, DARK = "#0f0f11", "#f8f4ec", "#C9A96E", "#E6CD98", "#7E6638"; B = 3.0
POLY = re.findall(r'<polygon fill="([^"]+)" points="([^"]+)"', SVG); WORD = re.search(r'<path[^>]* d="([^"]+)"', SVG).group(1); WB = (156.9, 26.6, 397.0, 73.8)
SITE, INSTA, WA = "yours3dindia.com", "@yours3dindia", "+91 91647 48401"


def mark(style, c=None):
    """the Y; c = one colour for all, or None = its three golds; 'foil' = what is foil (the two bright golds), the dark faces stay ink"""
    f = lambda q: ("#000" if q != DARK else "none") if c == "foil" else (c or q)
    return f'<svg style="{style}" viewBox="4 4 121.8 119">' + "".join(f'<polygon fill="{f(q)}" points="{p}"/>' for q, p in POLY) + "</svg>"


def word(style, c=GOLD): return f'<svg style="{style}" viewBox="{WB[0]} {WB[1]} {WB[2]} {WB[3]}"><path fill="{c}" d="{WORD}"/></svg>'


CSS = """@font-face{font-family:L;src:url(FONTS/Lora_wght.ttf);font-weight:400 700} @font-face{font-family:L;font-style:italic;src:url(FONTS/Lora-Italic_wght.ttf);font-weight:400 700}
@font-face{font-family:J;src:url(FONTS/PlusJakartaSans_wght.ttf);font-weight:200 800} *{box-sizing:border-box;margin:0;padding:0} html,body{-webkit-print-color-adjust:exact;print-color-adjust:exact}
.p{position:relative;overflow:hidden;page-break-after:always;font-family:J} .p:last-child{page-break-after:auto} .a{position:absolute} svg{position:absolute;display:block}"""


def pdf(name, w, h, pages, out):
    """w, h = cut size in mm; every page gets the bleed"""
    W, H = w + 2 * B, h + 2 * B; body = "".join(f'<div class="p" style="width:{W}mm;height:{H}mm;background:{bg}"><div class="a" style="left:{B}mm;top:{B}mm;width:{w}mm;height:{h}mm">{x}</div></div>' for bg, x in pages)
    t = Path(tempfile.mkdtemp()) / "p.html"; t.write_text(f'<!doctype html><meta charset="utf-8"><style>@page{{size:{W}mm {H}mm;margin:0}}{CSS.replace("FONTS", (D / "fonts").as_uri())}</style>{body}', encoding="utf8"); f = Path(out) / f"{name}.pdf"
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--allow-file-access-from-files", f"--user-data-dir={t.parent / 'c'}", f"--print-to-pdf={f}", t.as_uri()], check=True, capture_output=True, timeout=90)
    d = fitz.open(f); assert len(d) == len(pages), f"{name}: {len(d)} pages for {len(pages)}"; d.set_metadata({"title": name, "author": "Yours 3D India"}); d.saveIncr()
    for i, p in enumerate(d):
        r = p.rect; assert abs(r.width / 72 * 25.4 - W) < .4 and abs(r.height / 72 * 25.4 - H) < .4, (name, r); p.get_pixmap(dpi=300).save(str(D / "w" / f"{name}-{i + 1}.png"))
    print(f"{f}  {len(d)} page(s), cut {w} x {h} mm, with bleed {W} x {H} mm"); return f


# ---- logo sticker, round 80 mm ------------------------------------------------------------------------------------------------
def sticker(foil=False):
    g = "#000" if foil else GOLD; ring = f'<svg style="left:0;top:0;width:80mm;height:80mm" viewBox="0 0 80 80"><circle cx="40" cy="40" r="36.6" fill="none" stroke="{g}" stroke-width=".4"/></svg>'
    return ring + mark("left:25.2mm;top:13.4mm;width:29.6mm;height:28.9mm", "foil" if foil else None) + word("left:20.5mm;top:47mm;width:39mm;height:8.35mm", g) + \
        f'<div class="a" style="left:0;width:80mm;top:59.4mm;text-align:center;font-size:5.6pt;letter-spacing:.2em;text-indent:.2em;font-weight:600;color:{g}">3D PRINTING STUDIO</div>'


# ---- card, 139 x 107 mm -------------------------------------------------------------------------------------------------------
def front(foil=False):
    g = "#000" if foil else GOLD
    big = "" if foil else mark("left:62mm;top:-9mm;width:112mm;height:109.4mm", "#1b1a1a")          # tone on tone, runs off the edge
    return big + mark("left:11mm;top:11mm;width:12mm;height:11.7mm", "foil" if foil else None) + word("left:27mm;top:13.1mm;width:34mm;height:7.3mm", g) + \
        f'<div class="a" style="left:10.4mm;top:55mm;font:italic 400 41pt/1 L;letter-spacing:-.012em;color:{g}">Thank you</div>' \
        f'<div class="a" style="left:11.4mm;top:76mm;font-size:9.6pt;font-weight:400;color:{g}">for letting us make something that is only yours.</div>'


def cut(path):
    """picture of the figurine without its white background, on ivory with a soft shadow under it"""
    im = Image.open(path)
    if im.mode == "RGBA" and np.asarray(im)[..., 3].min() < 250: a = np.asarray(im)[..., 3]
    else:
        import cv2
        q = np.asarray(im.convert("RGB"))[..., ::-1].copy(); m = np.zeros((q.shape[0] + 2, q.shape[1] + 2), np.uint8); h, w = q.shape[:2]
        if min(q[0].min(), q[:, 0].min(), q[:, -1].min()) < 225: sys.exit("the picture's background is not plain white: give a render on white or a cut-out PNG")
        for s in [(x, 0) for x in range(0, w, 40)] + [(0, y) for y in range(0, h, 40)] + [(w - 1, y) for y in range(0, h, 40)]:
            if not m[s[1] + 1, s[0] + 1]: cv2.floodFill(q, m, s, 0, (3,) * 3, (3,) * 3, 4 | cv2.FLOODFILL_MASK_ONLY | (255 << 8))
        a = np.asarray(Image.fromarray(255 - m[1:-1, 1:-1]).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(.8)))
    im = im.convert("RGBA"); im.putalpha(Image.fromarray(a)); im = im.crop(Image.fromarray(a).point(lambda v: 255 * (v > 40)).getbbox()); k = 1500 / max(im.size); im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    pad = 110; W, H = im.width + 2 * pad, im.height + 2 * pad; al = np.asarray(im)[..., 3]; low = al[-max(8, im.height // 9):].max(0) > 40; x = np.flatnonzero(low); sh = Image.new("L", (W, H), 0)
    from PIL import ImageDraw
    y = pad + im.height; r = (x.max() - x.min()) / 2; ImageDraw.Draw(sh).ellipse([pad + x.min() - r * .03, y - r * .30, pad + x.max() + r * .03, y + r * .07], fill=150); sh = sh.filter(ImageFilter.GaussianBlur(26))
    o = Image.new("RGB", (W, H), IVORY); o.paste(Image.new("RGB", (W, H), "#6b5a3c"), (0, 0), sh.point(lambda v: v * .55)); o.paste(im, (pad, pad), im); return o


def back(name=None, pic=None, note=None):
    q = segno.make(f"https://{SITE}", error="m"); n = q.symbol_size(border=0)[0]; qr = f'<svg style="left:11mm;top:83.2mm;width:13.6mm;height:13.6mm" viewBox="0 0 {n} {n}">' + "".join(f'<rect x="{x}" y="{y}" width="1.02" height="1.02" fill="#1c1a17"/>' for y, r in enumerate(q.matrix) for x, v in enumerate(r) if v) + "</svg>"
    if name: size = 25 if len(name) <= 9 else 21 if len(name) <= 14 else 17; hi = f'<div class="a" style="left:10.6mm;top:10.2mm;width:76mm;font:italic 500 {size}pt/1.1 L;color:#1c1a17">Dear {html.escape(name)},</div>'
    else: hi = '<div class="a" style="left:10.6mm;top:10.2mm;font:italic 500 25pt/1.1 L;color:#1c1a17">Dear</div><div class="a" style="left:33mm;top:20.4mm;width:62mm;border-bottom:.25mm solid #a58a55"></div>'
    wide = 70 if pic else 112
    body = html.escape(note) if note else "Thank you for trusting us with this. It began as your photo. We modelled it, printed it layer by layer in coloured filament, and finished it by hand before it was packed for you."
    T = f'<div class="a" style="left:11mm;top:27mm;width:{wide}mm;font-size:9.3pt;line-height:1.62;color:#2c2923"><p>{body}</p><p style="margin-top:2.6mm">We hope it makes you smile every time you walk past it.</p></div>' \
        f'<div class="a" style="left:11mm;top:67.4mm;font:italic 500 12.5pt/1 L;color:#7E6638">Team Yours3D</div>'
    F = f'<div class="a" style="left:28mm;top:83mm;width:{60 if pic else 100}mm;font-size:7.4pt;line-height:1.62;color:#4b463c"><b style="font-weight:700;color:#1c1a17">Share your unboxing: {INSTA}</b><br>Anything not right? WhatsApp {WA}<br>Care: no direct sun or heat, dust with a soft brush.</div>'
    I = ""
    if pic:
        o = cut(pic); f = D / "w" / f"_pic_{abs(hash(str(pic))) % 9999}.jpg"; o.save(f, quality=95, dpi=(600, 600)); bw, bh = 58., 90.; k = min(bw / o.width, bh / o.height); w, h = o.width * k, o.height * k
        I = f'<img class="a" src="{f.as_uri()}" style="left:{109.5 - w / 2:.2f}mm;top:{51 - h / 2:.2f}mm;width:{w:.2f}mm;height:{h:.2f}mm">'
    return I + hi + T + qr + F


# ---- name seal for the box, 90 x 34 mm --------------------------------------------------------------------------------------
def seal(name):
    size = 27 if len(name) <= 9 else 22 if len(name) <= 14 else 17
    return mark("left:8mm;top:8.6mm;width:17.2mm;height:16.8mm") + f'<div class="a" style="left:31mm;top:8.2mm;font-size:7pt;letter-spacing:.02em;font-weight:500;color:{LIGHT}">Made just for</div>' \
        f'<div class="a" style="left:30.6mm;top:12.4mm;white-space:nowrap;font:italic 500 {size}pt/1.15 L;color:{GOLD}">{html.escape(name)}</div>'


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = a.add_subparsers(dest="c", required=True); s.add_parser("brand"); o = s.add_parser("order"); o.add_argument("name"); o.add_argument("picture"); o.add_argument("--note"); o.add_argument("--out"); a = a.parse_args(); (D / "w").mkdir(exist_ok=True)
    if a.c == "brand":
        out = D / "print"; out.mkdir(exist_ok=True); pdf("Yours3D-sticker-round-80mm", 80, 80, [(INK, sticker())], out); pdf("Yours3D-sticker-round-80mm-foil", 80, 80, [("#fff", sticker(True))], out)
        S = lambda x: f'<div class="a" style="left:0;top:0;width:80mm;height:80mm;transform:scale({76.2 / 80});transform-origin:0 0">{x}</div>'          # 3 inch = the size the online shops sell
        pdf("Yours3D-sticker-round-3inch", 76.2, 76.2, [(INK, S(sticker()))], out); pdf("Yours3D-sticker-round-3inch-foil", 76.2, 76.2, [("#fff", S(sticker(True)))], out)
        pdf("Yours3D-thank-you-card-blank-name", 139, 107, [(INK, front()), (IVORY, back())], out); pdf("Yours3D-thank-you-card-front-foil", 139, 107, [("#fff", front(True))], out)
    else:
        n = re.sub(r"[^A-Za-z0-9]+", "-", a.name).strip("-") or "order"; out = Path(a.out) if a.out else D / "orders"; out.mkdir(parents=True, exist_ok=True)
        pdf(f"Card-{n}", 139, 107, [(INK, front()), (IVORY, back(a.name, a.picture, a.note))], out); pdf(f"Seal-{n}", 90, 34, [(INK, seal(a.name))], out)


if __name__ == "__main__": main()
