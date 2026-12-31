---
name: small-parts-lie-down
description: small glued parts (arms, rims) print lying on their hidden side; check with first_layer.py that a brim is really drawn before sending
metadata:
  type: feedback
---

Owner 2026-12-22 "Arms getting failed and not sticking": the boy's push-on arm stood on its hollow end, 1 mm2 of the part touched the plate, the brim was set but the slicer drew none, and the A1 moves the bed.

**Why:** a set brim is not a drawn brim, and supports alone do not hold a tall small part.
**How to apply:** lay the part on its hidden (glue) side, slow walls, brim 8 mm; run `scripts/qa/first_layer.py plate_1.gcode` before sending (part + brim >= 20 mm2); add glue room where the supports touch ([[glue-is-super-glue]], [[glue-fit-before-ready]]).

**2026-12-24 (clock stand v3 failed 3 times on the A1):** long thin parts need a flat plate side (chamfer 0.25 mm at most), a drawn 6 mm brim, 30 mm from the plate rim, slow first layer, fan off for 4 layers. `scripts/qa/first_layer.py` now warns for "edge hangs" and "no brim": run it on every A1 plate before sending. Lesson X46.

**Letters too (owner 2026-12-26, photo of the printed MUFFIN harness, ragged):** "letters not printing good ... make letters print correctly and stand out", "See that's why I print base plaque seperate". Small letters are printed lying flat on their own plaque / part and stand about 0.6 mm proud; strokes >= 0.7 mm in an even-stroke font (Bahnschrift bold), look at them with `scripts/qa/wall_print.py` before sending. Standing letters only with strokes >= 0.9 mm. An extra glue joint for this is fine. **Only for a figure or base that HAS text (owner 2026-12-26: "only apply this fix settings for figurine or base with text"); everything without text stays exactly as before: same settings, same split, no new plaque.** See [[base-text-from-website]], [[bases-on-a1]].

**2026-12-31 owner: "Well no need brim for big parts make brim only small parts":** parts longer than 100 mm on the plate (bases, plaques) get no brim; small ones do. Tested by `owner_rules.py` row `brim-small-only`.
