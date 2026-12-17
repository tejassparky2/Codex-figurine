# Owner circle log (owner 2026-12-18: "Always log all circles and fix i say so we can automate it")

Every circle or named fault, the same turn it arrives: picture saved locally as `projects/<job>/<round>/renders/owner_circles_<round>_<what>.jpg`
(never pushed), one row here, and after the fix the circle goes into the circle-recall harness (`scripts/qa/circle_recall/`) so every
automatic checker is scored on it. Columns: when (IST) | job / round | place + fault type | his words | fix | caught by our checks first?

Earlier circles (144, up to 2026-12-16): `scripts/qa/circle_recall/` (zones.json, results.json) and `docs/perfect_colour/`.

| When (IST) | Job / round | Place + fault type | His words | Fix | Our checks first? | Picture |
|---|---|---|---|---|---|---|
| 12-17 | three men / r1 | bare hair tip, brow edges, skin patch, ragged black on the glasses (bare edge, leak, jagged) | "Please always check for uncolored edges and color leak before giving print file" | leak_sheet.py made, fixed before resend | no | not saved (transcript has none) |
| 12-17 | family of 4 / r1 | hair edges bare, colour leaks (bare edge, leak) | "There are uncolored hair edges and colors leaks" | edge pass | no | not saved |
| 12-17 ~22:30 | family of 4 / lashes round | girl brow: skin patch on the brow, spiky lash clay (bare edge, off-clay paint) | "Do same men simple eye lashesh for both girls and fix that skin patch on brows and cut that extra sculpted clay of lashesh" | smooth lash both girls, spike clay removed, brows painted to the clay edge | no | family_four_heart/color_r1/renders/owner_circles_1217_girl_brow.jpg |
| 12-17 ~22:50 | family of 4 / eyes round | boy right eye white + lump inside the lens; both of mom's eye whites (eye shape) | (picture only) | clean pointed whites, round irises, lump removed | no | family_four_heart/color_r1/renders/owner_circles_1217_eyes.jpg |
| 12-17 ~23:00 | family of 4 / eyes round | under the boy's eyebrow (bare edge) | "Not checking uncolored edges correctly you and tool also?" | new scripts/qa/bare_edge.py, all four faces repaired | no (both tools missed it) | family_four_heart/color_r1/renders/owner_circles_1217_boy_underbrow.jpg |
| 12-18 early | family of 4 | boy iris not round; mom brows not the same both sides (eye shape, symmetry) | "Boy iris not looks round and mother eyebrows should be uniform and same on both eyes" | true-circle irises, mirrored brow shape | no | not saved |
| 12-18 ~00:45 | couple bust / r3p | both bride brows past the sculpt (off-clay paint) | "Why her eyebrows goes out of sclup if that for matching art you should smooth and clean those clay" | round r3q | no | not saved |
| 12-18 ~01:15 | couple bust / r3q | past the bride's brow tail (off-clay paint) | "Good job just little left this is rules from now if any painted to match art our of clay then clay must be smoothed" | clay_smooth.py | no | not saved |
| 12-18 ~01:40 | couple bust / r3q | hairline notches (jagged) | "Clean the hairline notches first well" | hairline redrawn | no | not saved |
| 12-18 ~02:25 | couple bust / jhumka | block behind the earring; thin link; earring leaning on the neck (strength, looks) | "Won't that extra piece looks odd?" / "Make this part more joint from behind and should not show from front" | hangs straight, strength only behind (a6_keel.py) | no | not saved |
| 12-18 ~04:20 | three men / print | copper shoes: pause could have come right after the shoes (pause plan) | "And copper swap would have came earlier after shoes only" | rule pause-in-wake-hours (pause layer chosen for his awake hours) | n/a | not saved |

Pictures marked "not saved" were not in the saved chat history; from now on every picture is saved the turn it arrives.
