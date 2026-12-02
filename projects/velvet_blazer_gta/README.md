# velvet_blazer_gta — Pixar "GTA style" reference render (2026-11-27)

Customer photo: input/customer.jpg (man, burgundy velvet blazer, printed shirt, black trousers, hand in pocket).
Owner: "Customer need pixar gta style make a reference render".

Commands (figurines root):
- python scripts/remove_bg.py projects/velvet_blazer_gta/input -o projects/velvet_blazer_gta/nobg
- python projects/velvet_blazer_gta/render_studio.py 2
  (studio prompts copied verbatim from yourideas3d/lib/ai/render.ts: gpt-image-2 edit medium + customer note,
   then proportion fix at low)

Customer note added: GTA cover-art attitude (confident stance, half-smile, hand in pocket); blazer solid deep burgundy;
printed shirt -> plain off-white (owner rule: plain clothes); black trousers and shoes.

Outputs: renders_fixed/gta_v1.png, gta_v2.png (ship these), compare.png (photo | v1 | v2).
Print note: burgundy is not on the shelf (Purple / Red only) — pick or buy a wine/burgundy spool before printing.
Not approved yet. No Tripo run.

## ChatGPT route (owner: "Use chatgpt chrome for reference render", 2026-11-27)
ChatGPT in the owner's Chrome, chat https://chatgpt.com/c/6b098b37-d234-83ec-afc4-dcb20e80ac11
Attached input/customer.jpg + projects/style_reference/pixar_example_standing.jpg (style only).
Step 1 prompt = studio Pixar text (shortened) + GTA customer note -> chatgpt/velvet_gta_chatgpt_v1.png (head ~25%).
Step 2 = studio proportion fix verbatim -> chatgpt/velvet_gta_chatgpt_v1_fixed.png (head ~40%)  <- sent to owner.
Step 3 (owner: "Gta 6 type base gta 6 type look appears") -> chatgpt/velvet_gta6_base_v1.png: same figurine + aviators on the
shirt placket, Vice City style base (pink sides, purple top, orange band, yellow striped sunset, black palms). No GTA/Rockstar
logo or text (trademark). Base colours are all on the shelf: Pink, Purple, Orange, Yellow, Black.

## GTA 6 style base (2026-11-27): base/build_gta_base.py -> base/out/GTA-base-U1.3mf (+ Downloads/GTA6-base-U1.3mf)
Base 84 x 58 x 21.2 mm (pink, purple top platform) + front panel 62 x 13 mm printed flat (pink plate, orange band,
yellow striped sun, black palms), glued in the front pocket. U1 load T1 Black, T2 Yellow, T3 Pink, T4 Orange;
pause Z 10.0 mm: T2 Yellow -> Purple. No logo/text. No foot pocket yet (figure not modelled).
Step 4 (customer: "GTA shirt, not formals") -> chatgpt/velvet_gta6_casual_v1.png: solid aqua camp-collar short-sleeve shirt with
white trim, tan chinos, white sneakers, aviators on the placket, same face/pose/base. Print colours: Light blue (or aqua) shirt,
Tan chinos, Pure White trim/sneakers, Black hair/aviators, Apricot Skin. No burgundy needed any more.
Step 5 (owner sent a GTA 6 Jason Duval costume screenshot: "Do this outfit") -> chatgpt/velvet_gta6_jason_outfit_v1.png:
open solid teal short-sleeve shirt (rolled sleeves), white crew tee, khaki cargo pants, silver watch, white sneakers, no sunglasses,
no weapon. Shirt kept plain (palm print dropped, owner plain-clothes rule). Spools: teal (not on shelf; Royal blue / Light blue
closest), Pure White, Tan, Black, Apricot Skin; watch -> white or Simply Silver.
Step 6 (owner: "Add white trees as in dress not that much") -> chatgpt/velvet_gta6_palmshirt_v1.png: ~7 large simple white palm
silhouettes on the teal shirt (owner-approved exception to plain clothes). Colouring: palms are white decals on teal -> exact cuts
(apply_design / decal method), keep each palm >= 1 mm wide at print size.
Step 7 (customer: "face to match more"): attached input/customer_face_crop.png (3x crop of the face) + palmshirt render;
asked for long oval face, slim cheeks, almond smile-squint eyes, long straight nose, toothy smile, shorter hair ->
chatgpt/velvet_gta6_face_v1.png (strong likeness but photoreal + stubble) -> asked to re-render the head Pixar-smooth keeping
the face -> chatgpt/velvet_gta6_face_v2.png (SENT; best so far). Compare sheets: chatgpt/face_compare_v1.png, _v2.png.
Lesson: a real-face close-up as the reference gives the likeness; a second "re-render as Pixar, keep this face" step brings the style back.
