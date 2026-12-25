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
