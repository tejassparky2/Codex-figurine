# Golf manager, semi-realistic, 200 mm (order 62)

No names here: the base text, the name and the logo owner are only in the local pictures.
Owner 31 Dec 2026 13:16: "Make 3d model of this show me image before you go for tripo and see what we learned on previous 200mm semi realstic full body figure as we want to make head bigger but suite style this is also 200mm"; 13:22: "This 200mm need to be porterd on 6th".
Website: XL 20 cm, ship by 7 Jan 2027; same picture as sent (difference 0.0).

## What the earlier 200 mm figures taught
- Saree couple 200 mm: heads about 1/7.5 = 25 mm, eyes 7.7 mm apart = "so small face not much visible" (15 Dec). Football dad 180 mm kneeling: eyes 13.4 mm apart, liked. So the FACE size decides, not the height.
- Set the head in the picture, never by stretching the mesh (RULES 3.12).

## Pictures (all local, `art/`)
- `art/bigger_head.py`: head 1.00 / 1.15 / 1.28 x round the chin, face pixels unchanged. Customer picture = 5.3 heads tall, head 38 mm, eyes 10.5 mm apart; 1.15 = 4.7 heads, 42 mm, 12 mm (recommended); 1.28 = 4.3 heads, 46 mm.
- ChatGPT from the 1.15 crop (new chat, 1 round + 1 correction "crossed shoe flat"): `golf_man_front_2.png` (man + club only, hair one mass, flat colours, both soles on one level, 5 fingers), measured 4.55 heads = head 44 mm. Back views in new chats: `golf_man_back_1.png`, `golf_bag_front_1.png`, `golf_bag_back_1.png`.

## Plan (waits for the owner: pictures + 2 x 55 Tripo credits)
- Tripo: man (front + back), golf bag (front + back). Our own shapes, no credits: base, name plate, flags with letters printed flat, poles, trophy, red flag, basket, balls; golf club printed lying and glued into the hand.
- Base must be narrower than in the picture (272 mm at this scale; A1 plate 256): props closer together, about 240 mm.
- Hours, estimated from the 180 mm kick girl (25 h): man about 25, bag about 10 on the U1; base and small parts about 15 on the A1.
## Head C and the shirt badge (31 Dec 13:36-13:45)
- Owner: "Go for C"; customer (chat 13:36) OK with the bigger head, "check the logo on the shirt"; owner sent a close-up: "Correct the ... logo".
- `art/head_c.py`: head x 1.07 on the clean front AND back picture (face pixels unchanged): 4.29 heads, head 46.6 mm, eyes 12.2 mm apart.
- Badge: ChatGPT and the customer picture had it wrong (one bar right through). Drawn from the company's own SVG, 9.1 mm wide (6.3 before): thinnest line 0.57 mm = printable lying flat. Script and pictures are local only (`art/badge_local.py`).
- Tripo gets the shirt PLAIN (`golf_man_front_C_plain.png`), otherwise it sculpts a blurred badge; the exact badge is printed flat and set into a shallow pocket on the chest.
- LESSON: a logo in a customer picture made by AI is often wrong: compare it with the real one BEFORE the picture goes out.
## Tripo models (31 Dec 13:50-13:54), 2 x 55 credits, balance 1640
- Owner 13:47: "Yes for tripo 110 credits? 70 right?" -> price read on the button: 55 each (H3.5, HD, Ultra Mesh, 2 M, 2K, Remove Lighting, private, front + back). 70 was seen earlier with other settings (T3).
- Man `e1ca3fb9-78df-40bd-94d2-67d49127942c`: ready in about 2 minutes, 1 999 572 faces, closed, one body, 200 mm = 77 x 45 x 200; eyes 12.4 mm apart, eye openings 4.6 x 1.3 mm, mouth 13.6 mm; `model_check.json` all ok.
- Bag `1d5b46cb-12c1-43be-813a-69050076d9bc`: 1 999 556 faces, 112 mm high with clubs, foot flat 100 %. Tripo made 7 clubs instead of 5 (two doubled behind each other); the gold ring is orange in the texture.
- NEXT: skin spool (Apricot or Matte Beige, `renders/Golf-skin-choice.jpg`), colouring, club off the man as its own part, holes for the flag poles in the bag, base.
## Colours, split, flags, base, bag (31 Dec 14:00-15:15)
- MAN `color_r1/work/c3.npz` (spool colours in `color_r1/pal.txt`; skin Matte Beige unless the owner says Apricot, pictures sent 14:42, no answer yet). `parts/split_man.py`: club, belt buckle, watch and badge are own flat parts (silver off the man = 3 stops instead of 4). Test slice upright 12 h 47, 1243 layers, 79/37/33/21 g, stops 1 h 20 / 5 h 33 / 10 h 03 after the start -> NOT for an evening when the owner is out. Open: sole arch hollow 1.5 mm (fill), one patch starts in the air, face rows, rest of the zoom sheets.
- BAG `parts/split_bag.py`: black foot disc off (5th colour, glued flat 1012 mm2), doubled clubs cut away, five pole holes -> 4 colours, no stop: `ready/upright/Golf-Bag-U1-upright-READY-v1.3mf` 6 h 42, Royal Blue 50 / Rust Copper 33 / Simply Silver 8.5 / Molten Gold 1.1 g, check_ready PASS 20 of 20. Waits for the owner's word.
- FLAGS + NAME PLATE `parts/flags.py` (words in input/words_local.json, never pushed): `ready/Golf-1-Flags-NamePlate-A1-v1.3mf`, 97 min, Molten Gold 28 / Dark Brown 4 g, rules 15 of 15, SENT 15:04. Letters 6.4 mm high, thinnest line 1.0 mm, 0.6 mm raised, printed flat.
- POLES: a round pole lying on the plate hangs over its own edge (first_layer WARN 43-46 % on layers 2-5); a round pole with a flat hull did not fit the round hole (5 mm3 overlap, found by `parts/fit_flags.py`). Now D-shaped: flat back on the plate, round front, and the hole has the same shape + 0.15 mm: prints without any hang and goes in one way only. Pushed down 70 mm one after the other: 0 overlap; 201 mm2 glue each, end sits on the floor.
- BASE `parts/base.py`: 236 x 90 x 27.6 mm, two steps, pockets 0.6 mm deep for soles, bag, trophy, basket and balls, D hole for the red flag, one flat face for the name plate, gold line = open frame that drops on the lower step (gold spool is in the U1 that night). `ready/Golf-2-Base-A1-v1.3mf` 4 h 43, Dark Brown 110 / Grass Green 28 / Light Beige 4.5 g, 8 colour changes, rules 17 of 17. Waits for the owner's word.
- Scene of all parts: `parts/scene.py front all`. STILL TO MODEL: trophy cup + its small plate, red flag, basket, balls; to print: gold line, foot disc, club, badge, buckle, watch.
- 31 Dec 15:58 FLAGS + NAME PLATE STARTED on the A1 on the owner's word ("start a1 print 2 gold , 3 brown"): `Golf-1-Flags-NamePlate-A1-v2.3mf` = v1 + small prime tower back left (x 15 y 215, +1 min; v1 had none because the template file is a one-colour one). End 17:33. Bambu Studio had put the brown letters on the skin spool (A1) by itself: set to A3 by hand. Base rebuilt the same way: `Golf-2-Base-A1-v2.3mf`, 4 h 53, rules 17 of 17.
- 31 Dec ~16:05 owner: "Yes, both" (bag + base like the picture). Bag v1 and base v3 on the website. BASE v3 (use only this one): round pocket on the trophy foot for the cup, ball pockets 3.6 instead of 3.2 mm (balls would have jammed), basket 3 mm further right (it would have cut into the bag). Found by `parts/fit_all.py`: 15 loose parts pushed in one after the other from 60 mm away, now 0 overlap everywhere.
- PROPS `parts/props.py`: trophy cup (no support: handles grow out of the cup at 45 degrees), small plate, red flag (open sleeve, drops over the pole from the front), basket with 12 x 3 windows + separate flat handle (legs 8.8 mm down two posts) + balls and core as one white piece, 3 loose balls, club lying on a flat back.
- PLATE 3 `ready/Golf-3-Trophy-Line-Badge-Flag-A1-v1.3mf` (A1, by object: red flag first, then all gold + blue badge, 62 min, 8 colour changes, Molten Gold 10 / Royal Blue 3 / Traffic Red 1 g), no slicer warning, 0 patches in the air. Not sent yet: gold and blue are in the U1 until the bag is done.
- STILL OPEN: plate 4 (white, rust, silver, black: balls, basket, handle, club, bag foot, buckle, watch); club grip cuts 13.5 mm3 into the hand -> the hand needs its hole (same shape + 0.15 mm, club goes in from below) in the man's file.
