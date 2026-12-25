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

### Solo / couple / family, one box for 13 + 15 cm and one for 18 + 20 cm (owner ~22:17) = THE LIST, replaces the three sizes above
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
