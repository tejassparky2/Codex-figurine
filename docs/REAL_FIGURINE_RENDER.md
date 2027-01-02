# Reference render that looks like OUR printed figurine (owner 2026-12-27 ~23:00)
Owner: "Make reference render of this as real printed figurine white background"; "Make it like real figurine not as real photo see real figurine deeply first see all it's property same should be"; "No stubble beard no lips paints and many more see real figurine".
First try (a photo-real couple standing on a base) = wrong. Look at the photo of the real print first; ChatGPT gets 3 pictures: the print, a sheet of close-ups of the print, the people.

**What the real print looks like (saree couple, zoomed):**
1. Only filament colours: every part ONE flat colour with a hard border; no gradient, no airbrush.
2. Skin = one light beige, slightly satin; no blush, no pores.
3. LIPS HAVE THE SKIN COLOUR: only sculpted.
4. Eyes: white, solid black iris (no brown, no sparkle), thick black upper lash line; brows thick solid black.
5. Hair: black chunky carved locks, jagged hairline, plastic shine.
6. Beard and moustache: one solid black shape with a clean edge; no stubble, no fade.
7. Glasses: thick solid frame fused to the face, no glass, no reflections.
8. Nose, ears, fingers softened; nails nearly invisible.
9. Clothes: smooth plastic, deep carved folds, long satin highlights, fine horizontal layer lines; no weave, no knit. Gold = silk metallic.
10. Borders not perfectly sharp, faint layer lines on shoulders and shoes.
11. Base: black box, bevelled edges, inset panel in front.
Teeth: single teeth softly drawn, never a black mouth.

**Recipe that worked (5 rounds in ChatGPT, next time 2):** new chat, 3 pictures (whole print, close-up sheet of the print, the people), the 11 points above written as rules, then ONE edit: heads smaller (ChatGPT makes 5.2-5.8 heads, ours are 6.5), adult faces with small eyes, beard one solid piece with a hard edge, lips = cheek colour, glasses thick, no light dots. The last 0.7 heads: `projects/school_couple/finish.py` stretches the body rows below the chins by 1.15, paints the eye dots out, makes the background white.
ChatGPT download: only the FIRST save by script per browser tab works; open the chat in a new tab for the next one.

**2027-01-02, seated man in an armchair (`projects/man_armchair_suit/prompt_v1.txt`): 3 rounds, 4 minutes.** Customer picture + a 6x close-up of the FACE + the print close-ups, the 11 points in the prompt; then edits that name ONLY what changes. Ask for the calm expression in the first prompt ("brows straight, no frown"): a "leaner, firmer jaw" edit alone made him angry. `clean_white.py` in that folder whitens the background without a cut edge.
