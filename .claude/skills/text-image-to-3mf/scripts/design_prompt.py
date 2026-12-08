#!/usr/bin/env python3
"""design_prompt: write the image prompt a person pastes into ChatGPT (or any image model) to get a design that this
skill can turn into a multi-colour 3D print. No browser automation needed: they paste the prompt, download the
picture, and send it back.

    python design_prompt.py --object keychain --text "ALEX" --theme "peacock feathers" \
        --colors "black,royal blue,grass green,golden yellow" [--style cute] [--size 70]

The prompt always carries the PRINT RULES (they are why the picture comes back printable): exactly the given solid
colours, no gradients or shading, thick shapes only, one closed die-cut outline with a border in the first colour,
a plain white background, nothing else written. The first colour is the base plate / border.
Objects: keychain, name_board, door_sign, coaster, logo_plaque, magnet, bookmark, pen_stand_panel, base_front."""
import argparse

HEX = {  # common PLA colours -> a hex to name in the prompt (keeps ChatGPT on printable colours)
    "black": "#0E0E10", "white": "#F5F5F5", "pure white": "#F1ECE1", "red": "#BB1E10", "maroon": "#6E0B05",
    "golden yellow": "#FFCC33", "gold": "#FFCC33", "yellow": "#FFF600", "orange": "#F9A800", "royal blue": "#01387B",
    "navy": "#031732", "sky blue": "#007CB0", "light blue": "#7EC8E3", "grass green": "#00B51B", "green": "#00B51B",
    "dark green": "#0B5D1E", "pink": "#F1B3C0", "purple": "#854C83", "brown": "#4C2C21", "tan": "#976E52",
    "grey": "#8C979D", "silver": "#B9B9B9", "skin": "#E6BAA8", "beige": "#D7CAAB",
}

OBJECTS = {
    "keychain": ("a NAME KEYCHAIN", "wide, about 3:1", "a round keyring hole (an empty circle showing the background) inside the border "
                 "at the left end, with a solid ring of border colour round it"),
    "name_board": ("a decorative NAME BOARD to stand on a desk or shelf", "wide, about 3:1", "no holes"),
    "door_sign": ("a DOOR / WALL NAME SIGN", "wide, about 2.5:1", "two small round screw holes (empty circles showing the background) "
                  "near the left and right ends, each with a solid ring of border colour round it"),
    "coaster": ("a ROUND DRINK COASTER", "square image, the coaster a circle filling it", "no holes"),
    "logo_plaque": ("a LOGO PLAQUE", "match the logo's shape", "no holes"),
    "magnet": ("a FRIDGE MAGNET", "compact, about 1.5:1", "no holes"),
    "bookmark": ("a BOOKMARK", "tall and narrow, about 1:3.5", "a round hole (empty circle showing the background) near the top for a "
                 "tassel, with a solid ring of border colour round it"),
    "pen_stand_panel": ("the FRONT PANEL of a pen stand (a flat rectangle)", "about 1:1.2, a rounded rectangle",
                        "no holes"),
    "base_front": ("the FRONT FACE of a display base for a figurine (a wide flat strip)", "very wide, about 5:1",
                   "no holes"),
}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--object", choices=sorted(OBJECTS), default="keychain")
    ap.add_argument("--text", default="", help="the name / words, exactly as they must appear (empty = no text)")
    ap.add_argument("--theme", required=True, help='what it should look like, e.g. "peacock feathers", "cricket bat and ball"')
    ap.add_argument("--colors", default="black,white,red,golden yellow",
                    help="the filament colours the person wants (any number, 2-16), comma separated; the FIRST is the base and border")
    ap.add_argument("--style", default="elegant", help="cute / elegant / bold / playful / minimal ...")
    ap.add_argument("--size", type=float, default=70, help="finished width in mm (sets how thin a line may be)")
    g = ap.parse_args()

    cols = [c.strip() for c in g.colors.split(",") if c.strip()]
    if not 2 <= len(cols) <= 16:
        ap.error("give 2 to 16 colours (16 is the most a painted 3MF holds)")
    if len(cols) > 8:
        print("# note: image AIs often blend or drop colours past ~8; check every colour is in the picture")
    named = [f"{c} {HEX.get(c.lower(), c if c.startswith('#') else '')}".strip() for c in cols]
    what, shape, holes = OBJECTS[g.object]
    min_line = max(1.0, 100 * 1.2 / g.size)   # 1.2 mm at the finished size, as % of the width
    # background: a colour far from every filament colour, so the builder never mistakes a white PART for empty space
    rgb = lambda h: [int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    known = [rgb(HEX[c.lower()]) if c.lower() in HEX else (rgb(c) if c.startswith("#") else None) for c in cols]
    bgs = [("plain pure white", "#FFFFFF"), ("plain bright magenta", "#FF00FF"), ("plain bright cyan", "#00FFFF")]
    far = lambda b: min([sum((x - y) ** 2 for x, y in zip(rgb(b[1]), k)) for k in known if k] or [1e9]) ** 0.5
    bg_name, bg_hex = next((b for b in bgs if far(b) > 150), max(bgs, key=far))   # white unless a colour is near it
    art = "an" if g.style[:1].lower() in "aeiou" else "a"
    where = "round the text" if g.text else "to fill the shape"
    text = (f'The text is "{g.text}" in big, bold, chunky, very readable letters, spelled exactly like that. '
            if g.text else "No text at all. ")
    p = (f"Create an image: a flat vector design for {what}, to be 3D printed in {len(cols)} filament colours. "
         f"Top-down, straight-on view, on a {bg_name} background ({bg_hex}), used ONLY for the background and holes. {text}"
         f"Theme and decoration: {g.theme}, in {art} {g.style} style, arranged {where} so the whole thing reads as "
         f"one object. Shape: {shape}; one closed outer silhouette like a die-cut sticker, with a thick "
         f"{cols[0]} border all round; {holes}.\n\n"
         f"STRICT RULES, because this becomes a multi-colour 3D print:\n"
         f"- Use EXACTLY these {len(cols)} solid flat colours and no others: {', '.join(named)}. "
         f"{cols[0]} is the base and the border.\n"
         f"- No gradients, no shading, no shadows, no highlights, no glow, no texture, no outlines in extra colours.\n"
         f"- Every shape and line at least {min_line:.1f}% of the image width thick; no tiny dots, sparkles or "
         f"hair-thin details; crisp hard edges between colours.\n"
         f"- {'No other words, letters or numbers anywhere.' if g.text else 'No words, letters or numbers anywhere.'}\n"
         f"- The design fills the image with a small background margin; nothing touches the edge.")
    print(p)


if __name__ == "__main__":
    main()
