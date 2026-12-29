---
name: filament-stock
description: "Filament colours Tejas actually has on the shelf, photographed 2026-11-16 — pick print palettes from this list"
metadata:
  node_type: memory
  type: project
  originSessionId: 09f8783b-2c19-4dc1-befb-3e4947af5e67
  modified: 2026-11-18T15:12:26.770Z
---

Filament stock as photographed 2026-11-16 (mostly Numakers PLA+, 1.75 mm):

**Open spools:** Pure White, Apricot Skin (pale beige, the skin tone), Tan /
light milk-brown, Dark chocolate brown, Black, Simply Silver (mid grey),
Royal blue, Orange, Yellow/gold, Red, Pink, Purple, Light blue.

**Still sealed in boxes:** Pure White, Simply Silver, Apricot Skin, Grass Green.

**Loaded right now:** Snapmaker U1 slot 1 dark brown, slot 2 gold, slot 3 red,
slot 4 white. A Bambu A1 nearby holds dark brown and light blue.

**Why:** a print palette is only real if the filament is on the shelf. Choosing
hexes from client art alone produces a file that cannot be printed this week.

**How to apply:** pick the printing hexes for a job from this list, then say in
the handoff which spool each slot is. No cream — use Pure White where the art
asks for ivory, or Apricot Skin where it asks for warm cream. See
[[printer-snapmaker-u1]] for the 4-toolhead limit that caps a palette at 4
unless M600 changes are inserted.

**CORRECTION, later on 2026-11-17: use #DEA485 (Lab 72 / 17.5 / 24.5, hue ~53°, chroma ~30) for preview and render skin.**
- The user rejected #E2C4A6 as "too bright".
- Measured from 4 photos of the user's own Apricot prints (projects/couple_standing_v2/input/real_prints/). Lit forehead and cheeks read L 71-77, a 16-19, b 21-28, e.g. #E0A387, #DEA182.
- The notes below are superseded wherever they say #E2C4A6.

**Measured skin colour (2026-11-17, superseded):** the Apricot Skin spool prints as a PALE PEACH-BEIGE.
- Measured from the user's own printed figurines (TejasSparky, Prof Dr Beena): Lab a~5, b~17 (chroma ~18) under room light. In studio light that is about **#E2C4A6**.
- The `#E8A87C` used in palettes so far is far too orange and saturated (chroma ~39). The user rejected previews with it: "skin color different from real filament skin color".
- Use #E2C4A6 for skin in every preview and render. Keep #E8A87C only as the colour-group label if a slicer needs it, or replace it too.
- Real prints also show black hair (not dark brown) and silk-gold PLA for gold.

**Official Numakers swatch hexes** (measured from the numakers.com product page the user sent, 2026-11-17). Use these for ALL previews and render palettes:
- Apricot (SKIN) #E5BAA9
- Red #BB1D11
- Maroon #6E0B05
- Gold #FFCC33
- Yellow #FFF600
- Orange #F9A800
- Royal Blue #01387B
- Navy #031732
- Blue #007CB0
- Green #00B51B
- Dark Brown #4C2C21
- Tan #976E52
- Black #0E0E10
- White #FFFFFF
- Grey #8C979D
- Pink #F1B3C0
- Purple #854C83
User: "Numakers apricot is the skin". The swatch #E5BAA9 agrees with the colour measured off real prints (pale peach, low chroma).

**OFFICIAL Numakers names + hex (from numakers.com colour list, 2026-11-17)** -- these override the measured values above:
- Pure White #F1ECE1
- Cool White #EEF3F8
- Bone White #ACA79D
- Ivory White #E6D2B5
- Transparent #F5F5F5
- Light Beige #D7CAAB
- **Apricot #E6BAA8 (= skin)**
- Lemon Yellow #F9A800
- Fluorescent Yellow #FFF600
- **Bahama Yellow #FFCC33 (= the gold)**
- Fluorescent Orange #FF4D08
- Outrageous Orange #E25303
- Terracotta Orange #D67842
- Rust Copper #8D4931
- **Nuclear Red #BB1E10 (= red)**
- Imperial Red #6E0B05 (maroon)
- Cotton Candy Pink #F2B3C0
- Atomic Pink #D8A0A6

Print palette for figurines by default:
- Pure White #F1ECE1
- Apricot #E6BAA8
- Bahama Yellow #FFCC33
- Nuclear Red #BB1E10
- plus blues/browns as measured above (Royal Blue ~#01387B, Dark Brown ~#4C2C21, Black ~#0E0E10)

**UPDATE 2026-11-18:**
- Imperial Red #6E0B05 IS now on the shelf; the user bought it for the garland couple's groom.
- The gold actually loaded is a SILK gold PLA. The slicer colour is #EFC13A. It is not Bahama Yellow, and it sticks poorly to the bed, so supports and the wipe tower go in white.
- U1 heads were loaded 1 black, 2 silk gold, 3 red, 4 white before that print.

(Superseded) **Imperial Red (maroon) is NOT on the shelf.** On 2026-11-17 the user said "Maroon to red only use what filament colors we have". Maroon clothing (turban, shawl, sherwani) goes to Nuclear Red #BB1E10. The official list above is for naming hexes only; choose colours from the shelf list at the top. Pink and Grass Green are on the shelf.

**Hair and beard are BLACK by default** (user, 2026-11-17: "for hair and beard black not brown"). Use Numakers black (~#0E0E10) for hair, beard, eyebrows and lash lines unless the client's hair is clearly brown. The user's own printed figurines all use black hair.

**UPDATE 2026-12-04 (teal bust):** owner sent a spool photo: "We using this for skin because his photo is dark skin".
Dark-skinned clients print skin in the **Tan** spool, not Apricot. CORRECTION same day (owner "tab is pla mate beinge?"): the Tan spool on the shelf IS **PLA Matte Beige** (light milk-brown), NOT Numakers Tan #976E52 (too dark). SHELF "Tan" / "Matte Beige" = #C9AE8F, estimated from a shadowed photo, owner to confirm. Previews
use the Tan hex directly (SKIN_PREVIEW_HEX only replaces Apricot).

**OWNER HEXES 2026-12-08 (override the estimates above):** "Apricot Skin: #E6BAA8", "Matte beige: #B79A77".
Use these for customer skin-option renders and the 3MF swatch (pipeline/rules.py SHELF updated: Tan / Matte Beige
#B79A77). The old #C9AE8F estimate is retired.
**Matte Beige AS PRINTED (owner photo of his printed green-shirt bust, 2026-12-08, "This how pla matte beige looks
after print"):** median lit skin #C1A084 (Lab 68 / 7.5 / 18.6; highlights #E1C2AC, shadows #A28469). Use #C1A084 for
previews/renders (pipeline/rules.py PREVIEW_HEX), #B79A77 stays the slicer swatch.

**PHOTO-MEASURED PRINTED SKIN, 2026-12-08 (owner sent real prints: "1 and 2 is pla Apricot Skin 3 and 4 are matte
beige", + TejasSparky (Apricot) and Harshvardhan baby (assumed Matte Beige, unconfirmed)).** Face-skin median Lab per
photo (exposure varies, L unreliable; chroma is the stable part): Apricot a 3.5-8, b 13-20 (L 61-74); Matte Beige
a 5.5-10, b 19-20 (L 50-71). Both print LOW chroma (~14-21), far below the slicer swatches. Customer-preview recolour
used Apricot Lab 72/6/17 = #C7AB91 and Matte Beige Lab 60/8/20 = #AA8A6D (projects/seated_sweatshirt_mala/
art/bust_v2_skin_options.jpg, crops of the real prints under each). Owner has NOT yet confirmed these as the new
preview hexes; pipeline/rules.py PREVIEW_HEX still #DEA485 / #C1A084. Photos: projects/seated_sweatshirt_mala/skin_ref/.

**SKIN PREVIEWS THAT WORKED vs FAILED (2026-12-08, bust seated_sweatshirt_mala).** Owner rejected: flat local Lab
recolours (#C7AB91 / #AA8A6D with a/b deviations squashed x0.4: looked grey and flat, "Still not matching") and
ChatGPT's own Matte Beige (two tries: first pale grey, second orange, mid Lab 65/15/33: "Matte beige one still looks
wrong"). ChatGPT's APRICOT edit was not refused (mid Lab 68/12/27). Owner then sent close-ups of real Matte Beige faces
(mom + boy figure). Measured by hue mask, mid-tone Lab L 51-62, a 6-9, b 15-24: a MUTED TAN, less orange than
Apricot and darker. Method now: ChatGPT recolours to Apricot from real-print skin refs, then
projects/seated_sweatshirt_mala/tools/skin_shift.py shifts that skin to Matte Beige: dL -10, da -4, db -5.5
(mid Lab 55/8/22), full shading kept. Owner's verdict on this version: pending.
Owner then: "Apricot should be still more brighter" -> Apricot preview = ChatGPT Apricot shifted dL +11 da -3 db -7
(mid Lab 76/9/20, pale peach; art/bust_v2_apricot_v3.png). So in a bright studio render: Apricot ~Lab 76/9/20,
Matte Beige ~Lab 55/8/22.
**OWNER-APPROVED SKIN LOOK (2026-12-08, "This 3d model shows both well"): the couple_green_saree hero render
(hero_r1f/skin_options.py) = flat Apricot #E6BAA8 and Matte Beige #C1A084 under studio light.** On screen the skin
mid-tone is Lab 83.5/14/15.7 (Apricot) and 72.4/8.4/19.1 (Matte Beige). Use THESE for every skin preview: 3D renders
with #E6BAA8 / #C1A084; 2D art recolours with skin_shift.py --target <those Lab> --lscale 0.6 --cscale 0.5. The darker
photo-measured values above (L 51-62) read too dark to the owner; phone photos of prints are underexposed.

**GOLD = SILK GOLD, shown as GOLD (owner 2026-12-10, spool photo: "And turn yellow to gold").** Trims/crescents/
jewellery print in the SILK GOLD PLA spool: slicer swatch #EFC13A (pipeline/rules.py SHELF "Silk Gold"), renders
#D4AF37 (PREVIEW_HEX "Silk Gold"). Never render gold as flat yellow #FFCC33 (reads "yellow" to the owner).

**Current gold spool = Haiteng Silk PLA Gold 1 kg (Amazon, last bought 1 Jun 2026; owner 2026-12-13, almost empty).**
Shop-photo colour ~#CC9D3D (Lab-cv 172/136/181) — a warm deep gold. #EFC13A in the slicer is only a swatch, NOT measured.
Replacement: rebuy the same Haiteng listing (exact match). Of Numakers Silk: Antique Gold ~#BF9C3E is the near match;
Molten Gold ~#EFC304 is much brighter, lemon-yellow (would not match earlier prints).
**DECISION 2026-12-13: next gold = Numakers Silk Molten Gold** (owner: "brass gold looks too dull"; Haiteng out of stock).
Brighter/more lemon than Haiteng (~#DAB610 vs ~#D09A2E in the same screenshot). When it arrives, measure a print and
update rules.py SHELF/PREVIEW_HEX "Silk Gold" if renders no longer match the spool.

**FULL STOCK, owner photos 2026-12-17 (replaces every older shelf list above; data: docs/filament_seed.json, website stock page).**
Sealed 1 kg: Pure White x2, Pitch Black, Apricot, Simply Silver, Matte Beige, Light Beige (new), Beige Brown (new), Silk Molten Gold, Dream Polymers Traffic Red. Sealed 500 g Snapmaker SnapSpeed: black, white.
Open: Apricot x2, Matte Beige, dark brown (~1/3, no spare), black x2, Haiteng silk gold (~200 g), yellow, orange, red (Snapmaker SnapSpeed), maroon, pink, purple, WOL3D bright blue, WOL3D dark blue (= our "Royal Blue"; owner does not remember the maker's names), light blue, grass green (looks more lime than #00B51B), WOL3D dark bottle green, silver, rust copper, white on the U1 (low), Cool White on the A1.
Grams of open spools are eye estimates (+-150 g). Grams per print: scripts/grams_by_spool.py.

**2026-12-24:** Numakers Silk Molten Gold is open (about 920 g left after Krishna) and the owner likes the print: "Silk Molten gold came out good". Use it as THE gold for new files; the old Haiteng Silk Gold (about 200 g) only to finish. Never mix both golds on one order.

**Storing open spools (plan from a website-folder chat, 21 Dec 2026 ~00:50; owner pointed to it 27 Dec):** daily colours in Aristo Lock & Fresh 403 boxes (Rs 369, 2-3 spools each) with ~100 g silica gel, rare colours in vacuum bags. Later found: the 403's lid seal has many bad reviews, so buy ONE, test the lid and a spool, then the second. Before saying "I never said that", search the website sessions' chat logs too (`mcp__ccd_session_mgmt__search_session_transcripts`).
Picks 27 Dec 2026: silica gel = Spartan 100 x 5 g, Rs 159; vacuum bags = Amazon Basics MEDIUM 5-pack, 71 x 51 cm, Rs 619 (best of 12 compared: 896 good / 181 bad on quality, hardly any "air comes back"; 4 spools flat in each); cheaper: Roughhouse 5-pack Rs 379. NOT Serplex 30x34, FLYNGO medium, WTREE (reviews: air leaks back).
Amazon is a blocked site for Claude (browser tool says so, and not to read it another way): ask him for screenshots instead of fetching its pages.
Box, final (27 Dec 2026 ~19:10): best = IKEA 365+ 10.6 l with lid, Rs 899, 32 x 21 x 23 cm, silicone seal, 4.6 of 5 from 1,222 (ikea.com/in ... s79276779); many 3D-print dry box designs are made for it; holds 2 spools of 20 cm (+ 1 of 18 cm). Cheapest = Aristo 403, Rs 369, weak seal: test it. Silica: Spartan packets (also bigbasket).
Owner photo 27 Dec 2026 evening: he HAS one Aristo 403; 3 full 1 kg spools stand in it side by side with the lid on, a few cm free at the end for silica. Seal not tested yet.
Flipkart (I may open it) compared 27 Dec 2026: silica best there = CILICANT 200 x 5 g Rs 674 (4.5 of 77, 4 Jan), so Spartan Rs 159 for 500 g stays the pick; no 10-11 l clip-lock box there beats the Aristo 403.
Owner 27 Dec 2026 ~20:42: he wants LOOSE colour-changing silica beads (open, in the printed tube) that he can reheat, NOT paper packets. So the pick is orange beads, not Spartan (white, no colour change). Flipkart: Elysian orange 1 kg Rs 392, beads 2-4 mm, orange -> green, oven 93-121 C for 0.5-2 h or microwave defrost 7-12 min (4.5 of only 4 ratings, 5 Jan). About 50 g per tube.
ORDERED by the owner on Flipkart, 27 Dec 2026 evening: the orange silica gel (Elysian 1 kg was the pick; page said 5 Jan). Do not offer silica again.
DECIDED by the owner 27 Dec 2026 evening: buys 2 more Aristo 403 (3 boxes = 9 spools), rarely used colours go in zip bags with gel, the big blue box is NOT used. Suggested for bags: Purple, Imperial Red, Light Blue, Bright Blue, Grass Green, Simply Silver, Rust Copper. One tube per spool, bags too: about 16 tubes, 800 g gel.
Owner 27 Dec 2026 21:36: "I want seperate bag for each spool" -> one bag per rare spool, NOT 4 spools in one vacuum bag. Offered: plain zip lock bags 30 x 40 cm, 15 for Rs 226 (Flipkart, Shree Balaji, 4.6 of only 5, 1 Jan), two bags per spool + gel tube; with pump: Hasthip kit 10 bags 30 x 34 cm Rs 811 (no ratings, 30 Dec).
GOT 27 Dec 2026 ~23:05: 3 Aristo 403 now + 45 zip bags 31 x 35 cm. Told him: box 1 skin and hair = Apricot, Matte Beige, Dark Brown; box 2 = Red, Royal Blue, Yellow; box 3 = Orange, Simply Silver, Silk Molten Gold; Black + Pure White stay on the printers; bags = Pink, Dark Green, Purple, Imperial Red, Traffic Red, Light Blue, Bright Blue, Grass Green, Rust Copper, second Apricot, Cool White.

**PINK, real spool (2026-12-29):** the open pink spool is a coral pink, about **#E08391** (measured on the owner's shelf photo of 17 Dec, white balanced; printed pink shoes agree). The shop swatch #F1B3C0 is far too pale: never use it in a picture. **Numakers red = Nuclear Red #BB1E10** (owner asked for the code 2026-12-29); his open reds are Snapmaker SnapSpeed (~300 g) and Dream Polymers Traffic Red (~950 g), no Numakers red on the list.
