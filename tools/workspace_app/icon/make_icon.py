"""Build the Yours3D Work app icon from the Yours3D brand mark (website public/brand/mark.svg, the "3D Layer Y").

Adds, around the unchanged mark: a warm glow on the dark tile, a gold orbit ring that passes behind the Y and in
front of it, and a twinkle star. Writes the Android vector drawables and a preview PNG:

    python icon/make_icon.py MARK.svg [preview.png]

res/drawable/ic_bg.xml       background layer (dark tile + glow + faint stars)
res/drawable/ic_front.xml    foreground layer (back of the orbit, the Y, front of the orbit, sparkles)
res/drawable/ic_mono.xml     monochrome layer for Android 13+ themed icons (Y + sparkle)
res/drawable/y_mark.xml      the bare Y (64 x 64 viewport) for inside the app
"""
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE.parent / "res" / "drawable"

DARK, GOLD, HI, SHADOW = "#111214", "#C9A96E", "#E6CD98", "#7E6638"


def polys(svg_text):
    out = []
    for fill, pts in re.findall(r'<polygon fill="(#[0-9A-Fa-f]{6})" points="([^"]+)"', svg_text):
        xy = [tuple(float(v) for v in p.split(",")) for p in pts.split()]
        out.append((fill.upper(), xy))
    return out


def place(ps, scale, cx, cy):
    xs = [x for _, q in ps for x, _ in q]
    ys = [y for _, q in ps for _, y in q]
    mx, my = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    return [(f, [((x - mx) * scale + cx, (y - my) * scale + cy) for x, y in q]) for f, q in ps]


def d_poly(q):
    return "M" + " L".join(f"{x:.3f},{y:.3f}" for x, y in q) + " Z"


def ellipse_arc(cx, cy, rx, ry, rot, a0, a1, n=48):
    pts = []
    c, s = math.cos(rot), math.sin(rot)
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        x, y = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + x * c - y * s, cy + x * s + y * c))
    return pts


def d_line(q):
    return "M" + " L".join(f"{x:.3f},{y:.3f}" for x, y in q)


def star(cx, cy, r, k=0.28):
    """A four-point twinkle."""
    q = []
    for i in range(8):
        a = math.pi / 4 * i - math.pi / 2
        rr = r if i % 2 == 0 else r * k
        q.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return q


def vector(w, vp, body, aapt=False):
    ns = ' xmlns:aapt="http://schemas.android.com/aapt"' if aapt else ""
    return (f'<?xml version="1.0" encoding="utf-8"?>\n<!-- made by icon/make_icon.py from the Yours3D brand mark -->\n'
            f'<vector xmlns:android="http://schemas.android.com/apk/res/android"{ns}\n'
            f'    android:width="{w}dp" android:height="{w}dp" android:viewportWidth="{vp}" android:viewportHeight="{vp}">\n'
            f'{body}</vector>\n')


def path(d, fill=None, stroke=None, width=0, alpha=1.0):
    a = f'android:pathData="{d}"'
    if fill:
        a += f' android:fillColor="{fill}"'
    if stroke:
        a += f' android:strokeColor="{stroke}" android:strokeWidth="{width}" android:strokeLineCap="round"'
    if alpha < 1:
        a += f' android:{"fillAlpha" if fill else "strokeAlpha"}="{alpha:.2f}"'
    return f"    <path {a} />\n"


def main():
    mark = polys(Path(sys.argv[1]).read_text(encoding="utf8"))
    assert len(mark) >= 10, "no polygons found in the mark"
    preview = sys.argv[2] if len(sys.argv) > 2 else None

    # geometry in the 108 x 108 adaptive canvas; the safe circle is r = 33 around (54, 54)
    y = place(mark, 0.80, 54, 55)
    ocx, ocy, orx, ory, orot = 54, 57, 29, 8.5, math.radians(-16)
    back = ellipse_arc(ocx, ocy, orx, ory, orot, math.pi, 2 * math.pi)      # upper half: behind the Y
    front = ellipse_arc(ocx, ocy, orx, ory, orot, 0, math.pi)               # lower half: in front
    moon = ellipse_arc(ocx, ocy, orx, ory, orot, 0.42, 0.42, 1)[0]          # a little planet on the ring
    big, small = star(74.5, 31.5, 5.4), star(81, 40, 2.6)

    # background: dark tile, warm glow, three faint stars
    bg = (f'    <path android:pathData="M0,0 L108,0 L108,108 L0,108 Z" android:fillColor="{DARK}" />\n'
          '    <path android:pathData="M0,0 L108,0 L108,108 L0,108 Z">\n'
          '        <aapt:attr name="android:fillColor">\n'
          '            <gradient android:type="radial" android:centerX="54" android:centerY="52" android:gradientRadius="46">\n'
          '                <item android:offset="0" android:color="#66C9A96E" />\n'
          '                <item android:offset="0.55" android:color="#1FC9A96E" />\n'
          '                <item android:offset="1" android:color="#00C9A96E" />\n'
          '            </gradient>\n'
          '        </aapt:attr>\n'
          '    </path>\n')
    for cx, cy, r in ((34, 34, 0.9), (37, 75, 0.7), (72, 76, 0.8)):
        bg += path(d_poly(star(cx, cy, r * 2.2, 0.45)), fill=HI, alpha=0.55)
    RES.joinpath("ic_bg.xml").write_text(vector(108, 108, bg, aapt=True), encoding="utf8")

    fg = path(d_line(back), stroke=HI, width=1.7, alpha=0.55)
    for f, q in y:
        fg += path(d_poly(q), fill=f)
    fg += path(d_line(front), stroke=HI, width=2.1)
    fg += f'    <path android:pathData="M{moon[0] - 2.4:.3f},{moon[1]:.3f} a2.4,2.4 0 1,0 4.8,0 a2.4,2.4 0 1,0 -4.8,0 Z" android:fillColor="#FFF3DC" />\n'
    fg += path(d_poly(big), fill="#FFF3DC") + path(d_poly(small), fill=HI)
    RES.joinpath("ic_front.xml").write_text(vector(108, 108, fg), encoding="utf8")

    mono = "".join(path(d_poly(q), fill="#FFFFFFFF") for _, q in y) + path(d_poly(big), fill="#FFFFFFFF")
    RES.joinpath("ic_mono.xml").write_text(vector(108, 108, mono), encoding="utf8")

    ym = "".join(path(d_poly(q), fill=f) for f, q in mark)
    RES.joinpath("y_mark.xml").write_text(vector(64, 64, ym), encoding="utf8")

    if preview:
        from PIL import Image, ImageDraw, ImageFilter
        S = 8                     # supersample, then shrink
        n = 108 * S
        img = Image.new("RGBA", (n, n), DARK)
        glow = Image.new("RGBA", (n, n), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        for i in range(60, 0, -1):
            r = 46 * S * i / 60
            a = int(0x66 * (1 - i / 60) ** 1.2)
            gd.ellipse([54 * S - r, 52 * S - r, 54 * S + r, 52 * S + r], fill=(0xC9, 0xA9, 0x6E, a))
        img = Image.alpha_composite(img, glow.filter(ImageFilter.GaussianBlur(4 * S)))
        d = ImageDraw.Draw(img)
        sc = lambda q: [(x * S, yy * S) for x, yy in q]
        hexc = lambda h, a=255: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) + (a,)
        for cx, cy, r in ((34, 34, 0.9), (37, 75, 0.7), (72, 76, 0.8)):
            d.polygon(sc(star(cx, cy, r * 2.2, 0.45)), fill=hexc(HI, 140))
        d.line(sc(back), fill=hexc(HI, 140), width=int(1.7 * S), joint="curve")
        for f, q in y:
            d.polygon(sc(q), fill=hexc(f))
        d.line(sc(front), fill=hexc(HI), width=int(2.1 * S), joint="curve")
        d.ellipse([(moon[0] - 2.4) * S, (moon[1] - 2.4) * S, (moon[0] + 2.4) * S, (moon[1] + 2.4) * S], fill=hexc("#FFF3DC"))
        d.polygon(sc(big), fill=hexc("#FFF3DC"))
        d.polygon(sc(small), fill=hexc(HI))
        # show it the way a phone does: a rounded tile and a circle, at 432 px
        out = Image.new("RGB", (900, 470), (245, 243, 238))
        for k, shape in enumerate(("squircle", "circle")):
            m = Image.new("L", (n, n), 0)
            md = ImageDraw.Draw(m)
            lo, hi_ = 18 * S, 90 * S          # the visible 72 x 72 dp
            if shape == "circle":
                md.ellipse([lo, lo, hi_, hi_], fill=255)
            else:
                md.rounded_rectangle([lo, lo, hi_, hi_], radius=20 * S, fill=255)
            tile = Image.new("RGBA", (n, n), (0, 0, 0, 0))
            tile.paste(img, (0, 0), m)
            tile = tile.crop((lo, lo, hi_, hi_)).resize((400, 400), Image.LANCZOS)
            out.paste(tile, (35 + k * 450, 35), tile)
        out.save(preview)
        print("preview", preview)
    print("wrote", ", ".join(p.name for p in sorted(RES.glob("*.xml")) if p.stem in ("ic_bg", "ic_front", "ic_mono", "y_mark")))


if __name__ == "__main__":
    main()
