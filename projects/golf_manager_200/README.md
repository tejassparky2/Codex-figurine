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
