# Order 55: coder with six arms, solo, 150 mm (2026-12-23)
Order: ships by 30 Dec, needs it by 28 Dec; no base text in the order. Customer picture: `input/approved_render.jpg` (seated, laptop, console, code tablet, green app tile, crisps bag; round base "Code Play Learn Snack" with 4 books and a mug).
**State 13:45: front + back pictures made in ChatGPT, WAIT FOR THE OWNER'S OK + 70 Tripo credits (balance 2040; Studio > HD Model > second tab "multi-view": Front + Back, same price). Nothing generated.**
- `art/front_v2.png` (face closer to the customer than v1), `art/back_v2.png` (hands corrected: thumbs are in front), both upscaled `_4k.png`; outline of front and mirrored back overlap 0.87 (small shifts of the held things and shins).
- Simplified for print: white T-shirt without print (10 mm wide on the model), no stubble, solid hair, thicker neck, plain blocks in the hands, no yellow lines.
- Plan: logos + code lines + laptop sign as thin flat coloured plates (A1), glued on the FRONT of the plain blocks; books, mug and base as own pieces (A1). Book titles would be ~2 mm high = not readable at this size: ask / bigger letters.
- Watch in Tripo: 6 arms from shoulder to hand, 5 fingers per hand (front + back picture both show finger tips), neck, forearms ~6 mm, flat seat. Fill `model_check.json` first.
- Colours: skin, black, light blue, navy, white, dark grey, red, green, bright blue = 9 on one body: pause plan decides which held things are printed apart.

## 13:55 owner: "No he wants all logo and text just simplified", then "Keep shirt plain"
- **Look to follow: `art/full_v2.png`** (ChatGPT, all logos + texts in thick flat shapes, base, 4 books, mug; T-shirt plain). Waits for his yes + 70 credits.
- Tripo still gets the plain `front_v2_4k.png` + `back_v2_4k.png`; the four things, books, mug and base are our own flat pieces with the logos in them (glued: tell him).
- `stroke_check.py full_v1.png 15 1180` at 150 mm: logos and base text 0.6-2.0 mm lines = fine; book titles 0.47-0.52 mm, 3.5 mm high = the limit: use a bolder type, print the spines flat, face up.
- Replaces "white T-shirt ... no logos" above: only the shirt stays plain.

## 14:35 owner: "Remove black band from all hands"
All six wristbands removed. NEWEST: look `art/full_v3.png`; Tripo input `art/front_v3_4k.png` + `art/back_v3_4k.png` (v2 = with bands, old). No wristbands = black is gone from the arms: at arm height the man has skin, light blue, white (+ black hair). Still waits for his yes + 70 credits.

## 15:35 customer (through the owner): "Face shape is odd can you check once", "Match this photo for beard not below the lip"
- Head traced again from the customer photo (`art/head_v4.png`, own chat, "trace, change only the surface"), then put on our body by `head_swap.py` (no redraw of the body). Widths of the face at 4 heights: photo 935 / 949 / 949 / 878, new 932 / 949 / 949 / 876, old v3 922 / 949 / 949 / 848 with a flat square chin (my prompt said "square chin": wrong).
- Beard = one solid black band along the jaw and under the chin where the photo has stubble; no patch below the lip.
- NEWEST: look `art/full_v4.png`; Tripo input `art/front_v4_4k.png` + `art/back_v3_4k.png`.
- Skin: the owner asked the customer to choose between our two skin spools; answer open.
- LESSON: a face edit inside the whole picture drifts; send the head ALONE, large, "trace it", then paste it on the body.

## 16:05 MODEL MADE (customer approved the v4 picture)
Tripo multi-view front + back, 70 cr (2040 -> 1970), task in `models/tasks.json`; one FREE RETRY is still open on it. `models/order55_v1_tripo.glb` sha1 cee929b0: 1,999,324 faces, 125.3 x 75.0 x 150 mm, open 0, non-manifold 1 edge (repair), 1 body.
Checked from 8 sides + every hand (`model_check.json`, `intake/look8.jpg`, `hands1/2.jpg`, `below.jpg`, `lap.jpg`): six complete arms, thumb + 4 fingers on every hand, ears, back of hair and shirt clean. Two pictures (front + back) = the first model with a finished back: keep this way.
Numbers: neck 17.8 x 17.0 mm at z 88; forearms 7.6-9.8 mm; held blocks 4.8-7.5 mm thick (console y 9-15, tile 11-17, tablet 4-9, bag 3-10); laptop lid 3.3 mm; eyes 17.4 mm apart, openings 7.3 x 2.4 mm; soles 22 % on the floor = flat cut needed.
Odd but only from straight below: the raised hands are smooth underneath (finger tips in front, knuckles behind). Jeans have a fine leather grain (about 0.1 mm).
NEXT: skin spool (customer chooses), colour step, cut the four blocks out and make our own pieces with the logos, books, mug, base.
