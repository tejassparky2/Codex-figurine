# Packaging: black box, logo sticker, thank-you card (owner 2026-12-25 ~21:40: "good black box for my products to deliver and need my logo to br sticked on box ... and a thankyou card all should be perosnalized and look premium", then "How i print this cards?")
- `pack.py brand` -> `print/`: round logo sticker 80 mm, thank-you card with a line for the name, and a gold-foil layer (black = foil) for both. `pack.py order "NAME" PICTURE.png` -> `orders/`: card with the name and a picture of THEIR figurine, and a name seal 90 x 34 mm for the box. `a4.py CARD.pdf CARD.pdf -o X.pdf` -> two cards to an A4 sheet, both sides, with cut marks, for any digital print shop.
- Card 139 x 107 mm (= Vistaprint's flat thank-you card), bleed 3 mm. QR = yours3dindia.com, read back from the finished page. Colours and logo from the website (`brand/header-logo-gold.svg`, #C9A96E on #0f0f11), fonts Lora + Plus Jakarta Sans (OFL, github.com/google/fonts, kept in `fonts/`, not pushed).
- `mock.py` (Blender) = the box with everything on it; `sheet.py` = all parts on one picture. The sample shows a customer's figurine with a made-up name: not for posting.
- Customer names and pictures stay in `orders/` (never pushed).

## Where to buy (looked up 2026-12-25)
| What | Where | Price |
|---|---|---|
| Black corrugated box 9 x 9 x 9 inch, 22.5 cm inside, deep black outside, brown inside, 2.1 mm wall | upack.in/9x9x9-black-shipping-box.html | Rs 2,356.99 for 25, GST and shipping in it; their biggest black one |
| Gold-foil stickers | printo.in (stores in Bengaluru) | Rs 19 each for 50 |
| Thank-you cards | vistaprint.in, 13.9 x 10.7 cm, own design | Rs 9.50 each for 20 |
| Thank-you cards | printo.in | Rs 34 each for 10; gold foil Rs 139 each for 2 |
- Fit: figurines up to 150 mm with their base (165 mm) leave 30 mm of foam above and below; bases up to 142 mm leave 41 mm each side. 180 / 200 mm figures and long bases (185 mm) do not fit: ask Upack for a custom black size.
- The wall is thin (3 ply): by courier the black box goes INSIDE a plain brown 5-ply box; by Porter it can go alone. Amazon.in could not be opened from here.

## No shop visit per order (owner 2026-12-25 ~21:58: "This way I need to go to card printing shop on every order any work around or anything affordable which prints?")
- Cards once in bulk with an empty name line (Vistaprint), the name by hand, and a 3D-PRINTED NAME TAG from the A1 in place of the paper label (owner: "Show me how option 2 comes").
- **NAME TAGS ON HOLD (owner 2026-12-26 03:30 "Name tag not now i will say once I implement them"): do not offer or list one until he brings it up.**
- `tag.py "NAME"` -> `orders/NameTag-NAME-A1.3mf`: 90 x 34 x 2.2 mm, black plate, gold 0.6 mm on top = one colour change by height; slots 1 Black, 3 gold (as the wall sign). "Arjun": 23 min, 6.1 g black + 1.3 g gold, Bambu warning empty, first layer ok, drawn from its own print lines (`w/_pv.py` = `scripts/qa/printed_view.py` with these colours): the j dot was lost at 4.7 mm letters, prints at 5.4. The three faces of the Y stand apart (0.4 mm black between), so one gold still reads as the 3D logo.
- `mock_tag.py` (Blender) = the tag close up / on the box. Not printed yet; stick it on with double-sided tape.
- Home printers looked up: Canon SELPHY CP1500 Rs 11,995, Rs 1,645 for 108 cards (Canon India); Epson L3250 Rs 14,708 (Flipkart), thick card not confirmed.

## Affordable box (owner 2026-12-25 ~22:04: "i want affordable box"), upack.in, 9 x 9 x 9 inch, GST in the price
| Box | Pack | Each | Note |
|---|---|---|---|
| Brown 3 ply | 10 for Rs 601.34 | Rs 60 | least money now; shipping not named as free |
| Brown 5 ply "EconoFlex" | 75 for Rs 5,243.18, free shipping | Rs 70 | strong enough to go by courier on its own |
| Black 3 ply (2.1 mm) | 25 for Rs 2,356.99, free shipping | Rs 94 | by courier it needs a brown box round it (10 inch 5 ply Rs 85): about Rs 180 an order |
Pick told to him: brown box + our black and gold sticker + name tag (`Brown-box-with-sticker-and-tag.jpg`).

### Black paper on a brown box (owner ~22:15: "any block paper or self stick paper to wrap and make it black box?")
A 9 inch cube needs a piece 97 x 47 cm. Black paper roll 24 inch x 20 m, 100 gsm, Rs 495 (Flipkart, Malani Stores) = 20 boxes, Rs 25 each. Self-adhesive film 60 x 400 cm at Rs 881 = 4 boxes, Rs 220 each: no.
Best: a BAND 12 cm wide round the box from the same roll = 100 bands, Rs 5 each (`Brown-box-black-band.jpg`); sticker and tag sit on it, courier label on the brown side. Not tried on a real box yet.

### Box by figurine size, not one box for all (owner ~22:14: "big boxes increases courier cost drastically")
`box_size.py` (or `box_size.py W D H` with the base, mm) picks the smallest brown box sold with 25 mm+ foam on every side and gives the courier weight (L x B x H cm / 5000, 0.5 kg steps; some couriers use 4000-4750). Replaces the 9 x 9 x 9 pick above.
Three sizes cover our orders (upack.in, 3 ply, GST in): 9x7x6 = 25 for Rs 972 (singles, couples, family of 4: 1.5 kg) | 8x8x9 = 10 for Rs 531 (busts, wide bases: 2.5 kg) | 10x10x10 = 10 for Rs 765 (180 mm, long bases: 4 kg). A 9x9x9 for everything is charged as 3 kg.

### Solo / couple / family, one box for 13 + 15 cm and one for 18 + 20 cm (owner ~22:17) = THE LIST, replaces the three sizes above (13 + 15 cm: replaced by TIGHT BOXES below)
Base as small as the body (docs/RULES.md 5.8c), 24 mm+ foam, brown 3 ply, upack.in, GST in:
| | 13 + 15 cm | 18 + 20 cm |
|---|---|---|
| Solo | 9x5x5, 25 for Rs 740, 1 kg | 12x5x5, 25 for Rs 888, 1.5 kg (18 cm alone: 10x5x5, 1 kg) |
| Couple | 9x7x6, 25 for Rs 972, 1.5 kg | 12x8x7, 10 for Rs 587, 2.5 kg (18 cm alone: 10x8x6, 2 kg) |
| Family of 3-4 | 9x7x6 (same box) | 11x9x6, 10 for Rs 587, 2.5 kg (18 cm alone: 10x8x6, 2 kg) |
Body sizes are measured on our print files standing upright (`box_size.py` BODY). Wide poses (kick girl, lady with dog, big round bases): run the script with the real size.

## Who sells boxes cheapest in small numbers (owner 2026-12-26 00:10: "See who gives boxes in most affordable rate good quality and minimum moq" / "Also look for mailer boxes"), looked up on their own pages that night
| Shop | Least | Price | Good / bad |
|---|---|---|---|
| **pethiyan.com** (UP) | 25 a size | 10x5x5 Rs 10.99, 8.5x7x6 Rs 13.99, 11x8x7 Rs 16.99, + 5 % GST (seen in the cart) | cheapest; free shipping from Rs 999 on the policy page but from Rs 4,999 in the banner, else Rs 49; cash on delivery + Rs 50; 5-7 working days; NO reviews found outside their own site, board grade not given |
| Flipkart, Grow Packing Solution | 25 | 9x6x4.5 Rs 489, 8x6x6 Rs 489 (Rs 19.6 each) | 4.5 of 4 ratings / 3.9 of 13; 7-day return, cash on delivery; seller 3.9 |
| packaging.shiprocket.in | 100 (10x8x6), 500 (10x6x6, 8x6x6, 12x8x8) | 10x8x6 Rs 24.46, tax in, free over Rs 499 | 4.1 of 890 ratings on their site; code SALE20 shown, not tried |
| upack.in | 10-25 | Rs 29-59 for our sizes | many sizes, black; shipping Rs 149 under Rs 1,500; complaints from 2020 and 2023 on consumercomplaints.in |
- **The three sizes from Pethiyan replace the Upack list:** solo 13-20 cm 10x5x5 (20 mm+ foam, 1 kg) | couple and family 13/15 cm 8.5x7x6 (26 mm+, 1.5 kg) | couple and family 18/20 cm 11x8x7 (22 mm+, 2.5 kg). 25 of each = Rs 1,049 + GST = Rs 1,102 for 75. Advice: first order cash on delivery.
- **Mailer boxes (self-locking):** most are 1-4 inch deep; a couple needs 5 inch. Kraftix (kraftixdigital.in) plain kraft 10x8x5: 100 for Rs 3,746 GST in (Rs 37 each) = solo 13-20 cm, couple and family 13/15 cm (20 mm+ foam, 1.5 kg); with one-colour logo 50 for Rs 3,409, OUT OF STOCK that night. Upack black 10x4x4: 50 at Rs 78.51, solo 13/15 cm only; their 8x8x6 all black Rs 175.
- Prices of the smallest order, not of bulk. Nothing ordered. Listed sizes may be outside sizes: ask before ordering.

## TIGHT BOXES = THE LIST for 13 and 15 cm (owner 2026-12-26 00:25: "Why we need so much big boxes for 13 amd 15 cm please boxes should be almost fit with figurine with only 3-5cm space fod bubble rap")
Rule: the box = figurine with base + 3 to 5 cm in all per direction (15-25 mm a side) for bubble wrap. `box_size.py` now works with it (`--foam 15`).
| | Box | Room (in all) | Courier | Where |
|---|---|---|---|---|
| Solo 13 + 15 cm | 8x4x4 | 15 cm: 39-44 mm; 13 cm: 50-59 mm | 0.5 kg (0.495 at /5000, parcel under 500 g) | Flipkart "Unique Packaging Solutions" 25 for Rs 339; Upack Rs 18.84 |
| Couple, family of 3-4, wide solo, 13 + 15 cm | 9x6x4.5 | couple 31-65 mm, family 32-65 mm | 1 kg (0.91) | **secureship.in 10 for Rs 169 + 5 % GST**, 25 for Rs 399, free delivery, 5-7 days, cash on delivery to Rs 2,000 |
| 18 + 20 cm | solo 10x5x5, couple and family 10x8x6 | 40 mm+ | 1 / 2 kg | Pethiyan / Shiprocket (100) or Upack |
- SecureShip (AA Thread Company, Karnal): 10 pieces least, delivery in the price, 4.8 of 195 Google reviews by their own page, 5.0 of 2 on this box; mailers only up to 3 inch deep; bubble wrap 1 m wide, 5 m from Rs 160. = the best shop found, better than Pethiyan (no reviews).
- 8x6x5 would fit couples best (39-46 mm) but is not sold in small packs (nextinpack.com: 1,000).
- Our own orders: hugging couple on its base 105 x 81 x 164 -> 9x6x4.5 ok; saint 58 x 92 x 130, no base -> 9x6x4.5; coder man: round base 142 mm -> 8x8x8 (secureship.in 25 for Rs 599).
- With 15-20 mm a side the wrap must be tight: two layers of bubble wrap, extra round ankles and head, nothing may move when the box is shaken. Not drop-tested.

### "Need space upto 4-5 bubble rap on all side" (owner 2026-12-26 ~00:40): two readings, asked him which
- 4-5 CM on every side: solo 13 + 15 = 10x6x6 (4.5-5.5 cm, 1.5 kg), couple + family = 10x8x6 (3.5-5.5 cm, 2 kg). Upack, 25 least, about Rs 36 / Rs 46 each GST in, delivery free from Rs 1,500 (10x8x7 = 4.2-5.6 cm but 2.5 kg).
- 0.5 kg cheaper a parcel with 3-4.5 cm (13 cm: up to 5.5) a side: solo 10x5x5 (1 kg, Pethiyan 25 for Rs 275 + GST), couple + family 9x7x6 (1.5 kg, Upack 25 for Rs 972).
- 4-5 LAYERS of small-bubble wrap (about 4 mm each) = about 2 cm: the TIGHT list above stays (8x4x4, 9x6x4.5).

### DECIDED (owner 2026-12-26 ~00:45): "4-5 layers of bubble rap also give me best one to order link and how we make it black anything to wrap?" / "I want most affordable one"
- 4-5 layers of thin bubble wrap (about 4 mm each) = about 2 cm a side = the TIGHT list. ONE box to start: **9x6x4.5, secureship.in, 10 for Rs 177, 25 for Rs 419, GST and delivery in**; takes couples, families AND solos of 13 + 15 cm (1.6-4.7 cm a side at 15 cm, 1 kg). Checked against Flipkart: POWERLON 10 for Rs 241, 25 for Rs 408; Grow 25 for Rs 489; CorruCraft 20 for Rs 376. The 8x4x4 (Rs 339 for 25) saves solos 0.5 kg of courier weight.
- Black: Malani black paper 24 inch x 20 m, 100 gsm, Rs 495 (flipkart itm98eb675bb53fa, 4.0 of 6). Whole box like a gift = a 40 cm piece of the roll (56 x 38 cm needed) = 50 boxes = Rs 10 each; only a 10 cm band round it = about 200 = Rs 2.50 each. Ready-made black 9x6x4 at Upack Rs 43 each (25 least). Paper scuffs by courier: a 12 x 16 inch courier bag over it (Flipkart eCare, 100 for Rs 500), the label goes on the bag. Box + paper + bag = about Rs 32 an order. Not tried on a real box.

## Where to print the logo sticker and the card (owner 2026-12-26 ~01:00: "Where to print logo and thankyou card?"; before: "I want most affordable one")
| Shop | Sticker 3 inch round | Card 139 x 107 mm |
|---|---|---|
| **tagsen.in** (Palanpur, Gujarat), GST in | paper 50 for Rs 197, plastic 50 for Rs 337 | 350 gsm, matt lamination, envelope: 20 for Rs 100, **50 for Rs 225**, 100 for Rs 400 |
| kraftixdigital.in | real gold foil, 100 for Rs 865 | 3.5 x 5 inch, 50 for Rs 594 |
| printo.in (Bengaluru) | gold foil Rs 19 each for 50 | Rs 34 each for 10 |
| vistaprint.in | - | Rs 9.50 each for 20 |
- Pick: Tagsen, plastic stickers + 50 cards = Rs 562 (product page: delivery Rs 50, free over Rs 499; banner: over Rs 999), 3-6 working days after dispatch, free proof. Reviews outside their own site: only 4.5 of 6 found. Open: the price for BOTH sides of the card is asked in their second step, not seen.
- Files: `print/Yours3D-sticker-round-3inch.pdf` (new, `pack.py brand`; 76.2 mm + 3 mm bleed, everything 3 mm inside the cut) and `print/Yours3D-thank-you-card-blank-name.pdf` (their exact size, 2 pages). Printed gold = flat gold colour, not shiny. The laminated card needs a fine permanent marker for the name.

## Printed logo tape (owner 2026-12-27 ~15:10: "Look for custom printed tape so we can print our logo on it ... affordable and low mqu fast deliv")
Pages read 2026-12-27; nothing ordered, no seller called. One box needs about 1 m of tape.
| Shop | Least | Price | When | Print |
|---|---|---|---|---|
| **tagsen.in strip STICKER 3 x 8 inch, plastic** (not tape: goes over plain tape) | 50 | 50 = Rs 792, 100 = Rs 1,560 GST in (2 x 6 inch: Rs 396 / 780; paper 3 x 8: Rs 420 / 815) | 1 working day + 3-6 working days | full colour, black + gold ok |
| stickermule.com paper tape 71 mm, wet to stick | 1 roll | 30 m US$19, 90 m US$29 (~Rs 2,700, "over 100 packages") + maybe Indian customs | its own estimate for India: 17 days, no tracking, free | full colour |
| kraftixdigital.in clear 60 m | 48 rolls (text says 36) | Rs 7,935.50 GST in | 7-10 business days after proof + courier | black, blue, green or red only |
| printmytape.com 2 inch 65 m | 72 rolls | from Rs 7,000 + GST + courier | dispatch 14-15 days | one colour on clear, white, brown |
| printo.in 3 inch 65 m | 24 rolls | Rs 558 each = Rs 13,395 | not shown | one or two colours |
| snapstick.in (Bengaluru) | 10 boxes | not shown | 10 business days first time | - |
| aviakaprints.store | 36 rolls | on request | - | - |
Listings only, may not hold when called: Spark Adhesives Hyderabad Rs 30 a roll from 5, Parag Traders Mumbai Rs 25 from 10. No Indian page shows black tape with gold print.
48 rolls of 60 m = ~2,900 boxes. Pick told to him: the strip sticker (same shop as the round sticker).
**BLACK tape with the logo (owner 2026-12-27 ~15:55: "I need black tape with my logo on"):** pages read, nobody called, nothing ordered.
- Printmytape = Rajshree Packaging, Daman (IndiaMART 23261881755, and the same text by Kabsons Marketing, Daman, 23218763548): BASE black, logo white / yellow (fixed colours, no gold), 12-96 mm. Listed Rs 50 a roll from 36 rolls (Kabsons) or Rs 2,000 a box (Rajshree), GST + courier extra; their own web shop shows only clear / white / brown, from Rs 7,000 a box (72 rolls of 2 inch), sent 14-15 days after the proof. So the price for black has to be asked.
- Sticker Mule paper tape: the only page where 1 roll in black with a gold-coloured logo is sure (full colour): 90 m US$29, ~17 days, no tracking, customs possible, wet it to stick.
- Indu Enterprises, Ahmedabad: black base, Rs 2,014 a box, from 30 boxes. Parcelry: black from 72 rolls, US prices, 3-4 weeks. Kraftix, Printo: no black base.
- Today's way: plain black tape + round logo sticker over the seam.

### Honeycomb packing paper (owner 2026-12-27 22:08: "Search for honeycomb on best price") and the band ("Band? Give link")
- Brown, 15 inch x 100 m: **Nirdura Protexxa, Flipkart, Rs 595** (itmf0e4d19f82639, no ratings, 5 Jan) = Rs 6 a metre; Pack8 with dispenser Rs 845; FoxGold Rs 839; SecureShip Rs 1,099 + GST. Try-out: Dev Craft 15 inch x 10 m Rs 157 (4.4 of 90, itm37c0dffc1be6c).
- Black, 15 inch: Vibhu Packaging (Karnal) 20 m Rs 276, 100 m Rs 943 on their page, tax and delivery not shown; Flipkart JPPL / PackSmith 100 m with dispenser Rs 1,185; JPPL 10 m Rs 568 (no).
- About 1 m a parcel (guess, not tried). It cushions less than bubble wrap round thin parts: bubble wrap first, honeycomb as the outer layers.
- BAND = a strip cut from the Malani black roll: 10 cm wide, 61 cm long (the roll's width); goes the short way round the 9x6x4.5 box (53 cm) with 7 cm overlap: 200 bands a roll. Nothing extra to buy.

## Order list, boxes + tape (owner 2026-12-28 ~13:00: "I need to buy courier box and tape they went out of stock few left and currently have no order so it's time to book better ones"), pages read that day, nothing ordered by me
- **Boxes: 9x6x4.5 inch, secureship.in, 25 for Rs 418.95** (10 = Rs 177.45, 50 = Rs 817.95), GST and delivery in, in stock, 5-7 days, cash on delivery. Not for 18/20 cm or a wide round base (8x8x8 there: 25 for Rs 599 + GST).
- **Tape: plain black, BlackDreams 48 mm x 40 m, 6 rolls Rs 355** (Flipkart itmef9d2bf4452c9, 4.2 of 13, Flipkart Assured, 31 Dec without a pin code set) = Rs 1.50 a metre, about 1 m a box. Next: RollWell 2 x 50 m Rs 178 (4.3 of 16). NOT the cheap "Set of 6, Black" by JPPL / PackSmith: those are Nykaa / Myntra printed tapes.
- Black paper (Malani) still Rs 495, 3 left, 4 Jan. Kraftix 10x8x5 mailer with logo: still OUT OF STOCK (50 = Rs 3,408.82).
- SecureShip has no 5 ply in this size; its only small 5 ply is 4x4x12 (5 for Rs 149 + GST; solo only, would have to be cut shorter).
- **What the 9x6x4.5 holds** (owner 2026-12-28 14:13, "which figurine it holds?"; room a side from `box_size.py`, 15 mm or more = ok): solo 13 / 15 / 18 cm (18: 17 mm at head and foot), couple 13 / 15, family of 3-4 13 / 15. NOT: solo 20, couple or family 18 / 20, round bases (coder 142 mm), couple bust (base 120 x 107 mm).

## THE FOUR BOXES (owner 2026-12-25 "I want seperate for solo 13,15 and solo 18,20 / Same for couples family all"; 2026-12-28 ~14:14 "Why please read all i said about boxes on our previous conversation") = the list to give, ALWAYS all four
My fault on 28 Dec: offered one 9x6x4.5 for everything. Prices read on the shops' pages 2026-12-28, 25 pieces each, GST in, nothing ordered by me.
| For | Box | Where, 25 pieces | Courier (outside L x B x H / 5000) |
|---|---|---|---|
| Solo 13 + 15 | 8x4x4 **BLACK** (inside 19.9 x 9.8 x 9.8 cm) | upack.in/8x4x4-black-cardboard-box.html Rs 750 (+ Rs 149 delivery under Rs 1,500) | 0.44 -> **0.5 kg** |
| Solo 18 + 20 | 10x5x5 brown | pethiyan.com Rs 274.75 + 5 % | 0.97 -> 1 kg |
| Couple, family of 3-4, 13 + 15 | 9x6x4.5 brown | secureship.in Rs 419, delivery in | 0.95 -> 1 kg |
| Couple, family of 3-4, 18 + 20 | 11x8x7 brown | pethiyan.com Rs 424.75 + 5 % | 2.28 -> 2.5 kg; cut 1 inch lower 1.98 -> 2 kg |
- Brown 8x4x4 (Flipkart Rs 339): outside 21.0 x 10.8 x 11.4 cm = 0.52, just OVER 0.5 kg, so it can be billed as 1 kg. The black one has a 2.1 mm board instead of 3.2.
- Upack 10x8x6: brown Rs 1,157, black Rs 2,085. Black 10x5x5 only as a mailer, Rs 125 each. EconoFlex is cheaper a piece but packs of 250-500.
- `box_size.py` now counts the folded outside (2 walls in length and width, 4 in height).

## Links given again (owner 2026-12-30 ~14:04: "give me box link to buy again all box are out of stock"), all IN STOCK on the shop pages that day, 25 pieces, + 5 % GST
| For | Box (inch) | Link | 25 pieces |
|---|---|---|---|
| Solo 13 + 15 | 8.5 x 4 x 4.5 | pethiyan.com/products/85-x-4-x-45-inch-corrugated-packaging-box | Rs 325 |
| Solo 18 + 20 | 10 x 5 x 5 | pethiyan.com/products/10-x-5-x-5-inch-corrugated-packaging-box | Rs 275 |
| Couple, family 13 + 15 | 9 x 6 x 4.5 | secureship.in/product/secureship-3-ply-corrugated-carton-box-brown-kraft-packaging-9x6x4-5-in/ | Rs 399, delivery in |
| Couple, family 18 + 20 | 11 x 8 x 7 | pethiyan.com/products/11-x-8-x-7-inch-corrugated-packaging-box | Rs 425 |
- 8.5 x 4 x 4.5 is new here: 0.61 = 1 kg courier step, like the brown 8x4x4 (0.52). Upack could not be opened that day (403).
- Car order (292 x 130 x 180 mm): 14 x 9 x 12 inch 5 ply, SecureShip, 5 for Rs 399, but 5-7 days = too late for it; a local shop: about 13 x 7 x 9 inch.
- Custom printed box offered to him (6 x 4 x 7 inch, about Rs 150 each, 100 least = Rs 15,000): 8-10 times a plain box; holds 13 cm figurines, too tight for 15 cm with base (7 inch = 178 mm, figurine 164), 15 cm couples too wide (105 against 102 mm). Fine as a gift box later, in 8.5 x 5 x 5 inch, after a sample.
- 30 Dec 2026 ~21:50 owner: "How much courier would cost and where to buy box" (car, 3 to 3.5 kg by size). Read that day: India Post Speed Post Parcel retail, other states: 2-3 kg Rs 450, 3-4 kg Rs 560, + GST; 1-4 days between state capitals, 4-5 days rest of the country (indiapost.gov.in). Blue Dart Merry Express: from Rs 625 for 2 kg until 15 Jan (bluedart.com/press352); no 3 kg price published; third party air Rs 150-260 a kg (courierprice.com) -> my estimate Rs 700-1,100 with GST. One single box: Packbox.in, Begur 560068, retail shop, "We sell single boxes as per availability", opens 9:00 (sulekha.com listing, not phoned); Chickpet dealers open 10:00.
- 30 Dec 2026 ~22:00 SHIPROCKET COVER (owner: "With Shiprockrt i get insurance ? What users say review"), pages read that day: "Secured" = paid cover for shipments of Rs 2,500 to 25 lakh, pays up to the declared value for lost or damaged parcels, paid as credit notes (shiprocket.in/insurance) or to the bank account (support page of 2023); needs Certificate of Fact, proof of delivery, photos, label, invoice. NOT covered: "work of art", "prototypes and one of a kind", losses from weak packing (support list of 2022). Without cover: Rs 2,500 at most; merchant agreement 8.3 also says no liability for fragile items. Shopify rating 3.8 of 646 (68 % five stars, 22 % one star); a Trustpilot review: guitar claim refused because no remark on the delivery record. So: ask Shiprocket in writing whether a custom 3D printed figurine is covered. App prices for 3.23 kg to the north: Delhivery Air Rs 740 (2 days), Xpressbees Air 658, Blue Dart Air 950, surface 362-384 (5 days).
